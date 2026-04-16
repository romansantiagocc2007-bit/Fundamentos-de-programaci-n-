import sys
import random
import time
from datetime import datetime
from collections import deque

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QLabel, QGroupBox, 
                             QPushButton, QTextEdit, QSplitter)
from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QPixmap

import pyqtgraph as pg
import numpy as np
import cv2


class DataSimulator(QThread):
    data_received = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.running = True
        self.time_counter = 0

    def run(self):
        while self.running:
            temp = 25 + 5 * np.sin(self.time_counter / 50) + random.uniform(-0.5, 0.5)
            pressure = 1013 - 2 * np.sin(self.time_counter / 30) + random.uniform(-2, 2)
            accel = random.uniform(-1, 2) + 0.5 * np.sin(self.time_counter / 10)

            if self.time_counter < 300:
                height = (self.time_counter / 300) * 800 + random.uniform(-10, 10)
            else:
                height = 800 - ((self.time_counter - 300) / 300) * 800 + random.uniform(-10, 10)

            data = {
                'timestamp': datetime.now(),
                'temperature': round(temp, 2),
                'pressure': round(pressure, 2),
                'acceleration': round(accel, 3),
                'height': round(max(0, height), 1)
            }

            self.data_received.emit(data)
            self.time_counter += 1
            time.sleep(0.2)
    def stop(self):
        self.running = False


class TelemetryDisplay(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Estación Terrena CanSat")
        self.setGeometry(100, 100, 1400, 900)

        self.max_points = 200
        self.temperature_data = deque(maxlen=self.max_points)
        self.pressure_data = deque(maxlen=self.max_points)
        self.acceleration_data = deque(maxlen=self.max_points)
        self.height_data = deque(maxlen=self.max_points)
        self.time_data = deque(maxlen=self.max_points)
        self.time_counter = 0

        self.setup_ui()

        self.simulator = DataSimulator()
        self.simulator.data_received.connect(self.update_telemetry)

        self.plot_timer = QTimer()
        self.plot_timer.timeout.connect(self.update_plots)
        self.plot_timer.start(100)

        self.simulator.start()
        self.paused = False

    def setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # Indicadores
        indicators_layout = QGridLayout()
        self.temp_label = QLabel("-- °C")
        self.pressure_label = QLabel("-- hPa")
        self.accel_label = QLabel("-- g")
        self.height_label = QLabel("-- m")

        indicators_layout.addWidget(self.temp_label, 0, 0)
        indicators_layout.addWidget(self.pressure_label, 0, 1)
        indicators_layout.addWidget(self.accel_label, 0, 2)
        indicators_layout.addWidget(self.height_label, 0, 3)

        main_layout.addLayout(indicators_layout)

        # GRÁFICAS COMPLETAS
        graphs_splitter = QSplitter(Qt.Vertical)

        top = QWidget()
        top_layout = QHBoxLayout(top)

        self.temp_plot = pg.PlotWidget()
        self.temp_curve = self.temp_plot.plot(pen='r')

        self.pressure_plot = pg.PlotWidget()
        self.pressure_curve = self.pressure_plot.plot(pen='b')

        top_layout.addWidget(self.temp_plot)
        top_layout.addWidget(self.pressure_plot)

        bottom = QWidget()
        bottom_layout = QHBoxLayout(bottom)

        self.accel_plot = pg.PlotWidget()
        self.accel_curve = self.accel_plot.plot(pen='g')

        self.height_plot = pg.PlotWidget()
        self.height_curve = self.height_plot.plot(pen='y')

        bottom_layout.addWidget(self.accel_plot)
        bottom_layout.addWidget(self.height_plot)

        graphs_splitter.addWidget(top)
        graphs_splitter.addWidget(bottom)

        main_layout.addWidget(graphs_splitter)

        # DASHBOARD DE IMÁGENES
        image_group = QGroupBox("🖼️ VISUALIZACIÓN ESTEREOSCÓPICA")
        image_layout = QHBoxLayout(image_group)

        self.label_left = QLabel("Izquierda")
        self.label_right = QLabel("Derecha")
        self.label_anaglyph = QLabel("Anaglifo")

        for lbl in [self.label_left, self.label_right, self.label_anaglyph]:
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet("background:#111; border:1px solid #333;")
            image_layout.addWidget(lbl)

        main_layout.addWidget(image_group)

        # CONTROLES
        controls_layout = QHBoxLayout()

        btn = QPushButton("Generar Anaglifo")
        btn.clicked.connect(self.generar_anaglifo)
        controls_layout.addWidget(btn)

        main_layout.addLayout(controls_layout)

    def generar_anaglifo(self):
        left_path = r"C:\Users\roman\OneDrive\Escritorio\code\ASTERIUM\Img.izq.jpeg"
        right_path = r"C:\Users\roman\OneDrive\Escritorio\code\ASTERIUM\Imgder.jpeg"

        img_left = cv2.imread(left_path)
        img_right = cv2.imread(right_path)

        if img_left is None or img_right is None:
            print("Error imágenes")
            return

        img_left = cv2.resize(img_left, (640, 480))
        img_right = cv2.resize(img_right, (640, 480))

        bL, gL, rL = cv2.split(img_left)
        bR, gR, rR = cv2.split(img_right)

        anaglifo = cv2.merge((bR, gR, rL))
        cv2.imwrite("anaglifo.jpg", anaglifo)

        self.mostrar_imagenes(left_path, right_path, "anaglifo.jpg")

    def mostrar_imagenes(self, l, r, a):
        for path, label in [(l, self.label_left), (r, self.label_right), (a, self.label_anaglyph)]:
            pix = QPixmap(path)
            pix = pix.scaled(300, 220, Qt.KeepAspectRatio)
            label.setPixmap(pix)

    def update_telemetry(self, data):
        if self.paused:
            return

        self.temp_label.setText(f"{data['temperature']} °C")
        self.pressure_label.setText(f"{data['pressure']} hPa")
        self.accel_label.setText(f"{data['acceleration']} g")
        self.height_label.setText(f"{data['height']} m")

        self.time_counter += 1
        self.time_data.append(self.time_counter)
        self.temperature_data.append(data['temperature'])
        self.pressure_data.append(data['pressure'])
        self.acceleration_data.append(data['acceleration'])
        self.height_data.append(data['height'])

    def update_plots(self):
        if len(self.time_data) > 1:
            t = list(self.time_data)
            self.temp_curve.setData(t, list(self.temperature_data))
            self.pressure_curve.setData(t, list(self.pressure_data))
            self.accel_curve.setData(t, list(self.acceleration_data))
            self.height_curve.setData(t, list(self.height_data))

    def closeEvent(self, event):
        self.simulator.stop()
        self.simulator.wait()
        event.accept()


def main():
    app = QApplication(sys.argv)
    pg.setConfigOptions(background='#11111b', foreground='#cdd6f4')
    window = TelemetryDisplay()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()