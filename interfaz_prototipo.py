import sys
import random
import time
from datetime import datetime
from collections import deque

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QGridLayout, QLabel, QGroupBox, 
                             QPushButton, QTextEdit, QSplitter)
from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPalette

import pyqtgraph as pg
import numpy as np


class DataSimulator(QThread):
    """
    Simula la recepción de datos desde el CanSat.
    Emite una señal con los datos simulados.
    """
    data_received = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self.running = True
        self.time_counter = 0
        
    def run(self):
        """Genera datos simulados en bucle"""
        while self.running:
            # Datos simulados con tendencias realistas
            # Temperatura: entre 15 y 35 grados, con variación
            temp = 25 + 5 * np.sin(self.time_counter / 50) + random.uniform(-0.5, 0.5)
            
            # Presión: entre 950 y 1050 hPa, con caída al "subir"
            pressure = 1013 - 2 * np.sin(self.time_counter / 30) + random.uniform(-2, 2)
            
            # Aceleración: valores entre -2 y 3 g's
            accel = random.uniform(-1, 2) + 0.5 * np.sin(self.time_counter / 10)
            
            # Altura: simula ascenso hasta ~800m y luego descenso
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
            time.sleep(0.2)  # 5 Hz de frecuencia de datos
    
    def stop(self):
        self.running = False


class TelemetryDisplay(QMainWindow):
    """Ventana principal de la estación terrena"""
    
    def __init__(self):
        super().__init__()
        
        # Configuración de la ventana
        self.setWindowTitle("Interfaz de Telemetría - Estación Terrena")
        self.setGeometry(100, 100, 1400, 900)
        
        # Configuración de colores oscuros
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1e1e2e;
            }
            QGroupBox {
                color: #cdd6f4;
                border: 1px solid #313244;
                border-radius: 8px;
                margin-top: 10px;
                font-weight: bold;
                background-color: #181825;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #89b4fa;
            }
            QLabel {
                color: #cdd6f4;
            }
            QPushButton {
                background-color: #89b4fa;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                color: #1e1e2e;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #b4befe;
            }
            QPushButton:checked {
                background-color: #f38ba8;
            }
            QTextEdit {
                background-color: #11111b;
                color: #a6e3a1;
                border: 1px solid #313244;
                border-radius: 6px;
                font-family: monospace;
            }
        """)
        
        # Almacenamiento de datos para gráficas (últimos 200 puntos)
        self.max_points = 200
        self.temperature_data = deque(maxlen=self.max_points)
        self.pressure_data = deque(maxlen=self.max_points)
        self.acceleration_data = deque(maxlen=self.max_points)
        self.height_data = deque(maxlen=self.max_points)
        self.time_data = deque(maxlen=self.max_points)
        
        self.time_counter = 0
        
        # Inicializar UI
        self.setup_ui()
        
        # Configurar el simulador de datos
        self.simulator = DataSimulator()
        self.simulator.data_received.connect(self.update_telemetry)
        
        # Timer para actualizar gráficas (más eficiente que actualizar en cada dato)
        self.plot_timer = QTimer()
        self.plot_timer.timeout.connect(self.update_plots)
        self.plot_timer.start(100)  # Actualizar gráficas cada 100ms
        
        # Iniciar simulación automáticamente
        self.simulator.start()
        
        # Flag para pausa
        self.paused = False
        
    def setup_ui(self):
        """Configura todos los elementos de la interfaz"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout principal vertical
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        
        # === Fila de indicadores principales (cuadros con valores actuales) ===
        indicators_layout = QGridLayout()
        indicators_layout.setSpacing(15)
        
        # Estilo para los cuadros de indicadores
        indicator_style = """
            QLabel {
                background-color: #11111b;
                border: 1px solid #313244;
                border-radius: 12px;
                padding: 15px;
                font-size: 14px;
                font-weight: bold;
            }
        """
        
        # Temperatura
        self.temp_label = QLabel("-- °C")
        self.temp_label.setAlignment(Qt.AlignCenter)
        self.temp_label.setStyleSheet(indicator_style + "color: #f38ba8; font-size: 28px;")
        indicators_layout.addWidget(QLabel("🌡️ TEMPERATURA"), 0, 0)
        indicators_layout.addWidget(self.temp_label, 1, 0)
        
        # Presión
        self.pressure_label = QLabel("-- hPa")
        self.pressure_label.setAlignment(Qt.AlignCenter)
        self.pressure_label.setStyleSheet(indicator_style + "color: #89b4fa; font-size: 28px;")
        indicators_layout.addWidget(QLabel("📊 PRESIÓN"), 0, 1)
        indicators_layout.addWidget(self.pressure_label, 1, 1)
        
        # Aceleración
        self.accel_label = QLabel("-- g")
        self.accel_label.setAlignment(Qt.AlignCenter)
        self.accel_label.setStyleSheet(indicator_style + "color: #a6e3a1; font-size: 28px;")
        indicators_layout.addWidget(QLabel("⚡ ACELERACIÓN"), 0, 2)
        indicators_layout.addWidget(self.accel_label, 1, 2)
        
        # Altura
        self.height_label = QLabel("-- m")
        self.height_label.setAlignment(Qt.AlignCenter)
        self.height_label.setStyleSheet(indicator_style + "color: #f9e2af; font-size: 28px;")
        indicators_layout.addWidget(QLabel("📈 ALTURA"), 0, 3)
        indicators_layout.addWidget(self.height_label, 1, 3)
        
        main_layout.addLayout(indicators_layout)
        
        # === Área de gráficas (splitter vertical para 2 filas de gráficas) ===
        graphs_splitter = QSplitter(Qt.Vertical)
        
        # Primera fila: Temperatura y Presión
        top_graphs = QWidget()
        top_layout = QHBoxLayout(top_graphs)
        top_layout.setContentsMargins(0, 0, 0, 0)
        
        # Gráfica de Temperatura
        temp_group = QGroupBox("TEMPERATURA vs TIEMPO")
        temp_layout = QVBoxLayout(temp_group)
        self.temp_plot = pg.PlotWidget()
        self.temp_plot.setBackground("#11111b")
        self.temp_plot.setLabel('left', 'Temperatura (°C)')
        self.temp_plot.setLabel('bottom', 'Muestras')
        self.temp_plot.showGrid(x=True, y=True, alpha=0.3)
        self.temp_curve = self.temp_plot.plot(pen=pg.mkPen(color='#f38ba8', width=2))
        temp_layout.addWidget(self.temp_plot)
        
        # Gráfica de Presión
        pressure_group = QGroupBox("PRESIÓN vs TIEMPO")
        pressure_layout = QVBoxLayout(pressure_group)
        self.pressure_plot = pg.PlotWidget()
        self.pressure_plot.setBackground("#11111b")
        self.pressure_plot.setLabel('left', 'Presión (hPa)')
        self.pressure_plot.setLabel('bottom', 'Muestras')
        self.pressure_plot.showGrid(x=True, y=True, alpha=0.3)
        self.pressure_curve = self.pressure_plot.plot(pen=pg.mkPen(color='#89b4fa', width=2))
        pressure_layout.addWidget(self.pressure_plot)
        
        top_layout.addWidget(temp_group)
        top_layout.addWidget(pressure_group)
        
        # Segunda fila: Aceleración y Altura
        bottom_graphs = QWidget()
        bottom_layout = QHBoxLayout(bottom_graphs)
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        
        # Gráfica de Aceleración
        accel_group = QGroupBox("ACELERACIÓN vs TIEMPO")
        accel_layout = QVBoxLayout(accel_group)
        self.accel_plot = pg.PlotWidget()
        self.accel_plot.setBackground("#11111b")
        self.accel_plot.setLabel('left', 'Aceleración (g)')
        self.accel_plot.setLabel('bottom', 'Muestras')
        self.accel_plot.showGrid(x=True, y=True, alpha=0.3)
        self.accel_curve = self.accel_plot.plot(pen=pg.mkPen(color='#a6e3a1', width=2))
        accel_layout.addWidget(self.accel_plot)
        
        # Gráfica de Altura
        height_group = QGroupBox("ALTURA vs TIEMPO")
        height_layout = QVBoxLayout(height_group)
        self.height_plot = pg.PlotWidget()
        self.height_plot.setBackground("#11111b")
        self.height_plot.setLabel('left', 'Altura (m)')
        self.height_plot.setLabel('bottom', 'Muestras')
        self.height_plot.showGrid(x=True, y=True, alpha=0.3)
        self.height_curve = self.height_plot.plot(pen=pg.mkPen(color='#f9e2af', width=2))
        height_layout.addWidget(self.height_plot)
        
        bottom_layout.addWidget(accel_group)
        bottom_layout.addWidget(height_group)
        
        graphs_splitter.addWidget(top_graphs)
        graphs_splitter.addWidget(bottom_graphs)
        graphs_splitter.setSizes([450, 450])
        
        main_layout.addWidget(graphs_splitter)
        
        # === Panel inferior: Log de eventos y controles ===
        bottom_panel = QWidget()
        bottom_panel_layout = QHBoxLayout(bottom_panel)
        
        # Log de eventos
        log_group = QGroupBox("📋 LOG DE EVENTOS")
        log_layout = QVBoxLayout(log_group)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        log_layout.addWidget(self.log_text)
        
        # Panel de controles
        controls_group = QGroupBox("🎮 CONTROLES")
        controls_layout = QVBoxLayout(controls_group)
        
        self.pause_button = QPushButton("⏸️ PAUSAR")
        self.pause_button.clicked.connect(self.toggle_pause)
        controls_layout.addWidget(self.pause_button)
        
        self.clear_button = QPushButton("🗑️ LIMPIAR GRÁFICAS")
        self.clear_button.clicked.connect(self.clear_graphs)
        controls_layout.addWidget(self.clear_button)
        
        self.reset_button = QPushButton("🔄 REINICIAR SIMULACIÓN")
        self.reset_button.clicked.connect(self.reset_simulation)
        controls_layout.addWidget(self.reset_button)
        
        # Status LED simulado
        self.status_label = QLabel("🟢 CONECTADO")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #a6e3a1; font-weight: bold;")
        controls_layout.addWidget(self.status_label)
        
        bottom_panel_layout.addWidget(log_group, 3)
        bottom_panel_layout.addWidget(controls_group, 1)
        
        main_layout.addWidget(bottom_panel)
        
        # Mensaje de inicio
        self.add_log("🚀 Estación Terrena Iniciada")
        self.add_log("📡 Simulador de telemetría activo - 5 Hz")
        
    def update_telemetry(self, data):
        """Actualiza los valores mostrados cuando llegan nuevos datos"""
        if self.paused:
            return
            
        # Actualizar etiquetas
        self.temp_label.setText(f"{data['temperature']} °C")
        self.pressure_label.setText(f"{data['pressure']} hPa")
        self.accel_label.setText(f"{data['acceleration']} g")
        self.height_label.setText(f"{data['height']} m")
        
        # Almacenar datos para gráficas
        self.time_counter += 1
        self.time_data.append(self.time_counter)
        self.temperature_data.append(data['temperature'])
        self.pressure_data.append(data['pressure'])
        self.acceleration_data.append(data['acceleration'])
        self.height_data.append(data['height'])
        
        # Log cada cierto tiempo para no saturar
        if self.time_counter % 20 == 0:
            self.add_log(f"📊 Datos: T={data['temperature']}°C | P={data['pressure']}hPa | "
                        f"A={data['acceleration']}g | H={data['height']}m")
    
    def update_plots(self):
        """Actualiza todas las gráficas"""
        if self.paused:
            return
            
        if len(self.time_data) > 1:
            # Convertir a listas para pyqtgraph
            times = list(self.time_data)
            
            self.temp_curve.setData(times, list(self.temperature_data))
            self.pressure_curve.setData(times, list(self.pressure_data))
            self.accel_curve.setData(times, list(self.acceleration_data))
            self.height_curve.setData(times, list(self.height_data))
            
            # Auto-rango para mantener la visualización actualizada
            if len(times) > 50:
                self.temp_plot.setXRange(max(0, times[-1] - 100), times[-1] + 10)
                self.pressure_plot.setXRange(max(0, times[-1] - 100), times[-1] + 10)
                self.accel_plot.setXRange(max(0, times[-1] - 100), times[-1] + 10)
                self.height_plot.setXRange(max(0, times[-1] - 100), times[-1] + 10)
    
    def toggle_pause(self):
        """Pausa o reanuda la actualización de la interfaz"""
        self.paused = not self.paused
        if self.paused:
            self.pause_button.setText("▶️ REANUDAR")
            self.pause_button.setStyleSheet("background-color: #f38ba8; color: #1e1e2e;")
            self.add_log("⏸️ Actualización de interfaz pausada")
            self.status_label.setText("🟡 PAUSADO")
            self.status_label.setStyleSheet("color: #f9e2af; font-weight: bold;")
        else:
            self.pause_button.setText("⏸️ PAUSAR")
            self.pause_button.setStyleSheet("background-color: #89b4fa; color: #1e1e2e;")
            self.add_log("▶️ Actualización reanudada")
            self.status_label.setText("🟢 CONECTADO")
            self.status_label.setStyleSheet("color: #a6e3a1; font-weight: bold;")
    
    def clear_graphs(self):
        """Limpia los datos de las gráficas"""
        self.temperature_data.clear()
        self.pressure_data.clear()
        self.acceleration_data.clear()
        self.height_data.clear()
        self.time_data.clear()
        self.time_counter = 0
        
        # Reiniciar el contador del simulador
        self.simulator.time_counter = 0
        
        # Limpiar visualmente las gráficas
        self.temp_curve.setData([], [])
        self.pressure_curve.setData([], [])
        self.accel_curve.setData([], [])
        self.height_curve.setData([], [])
        
        self.add_log("🗑️ Gráficas limpiadas")
    
    def reset_simulation(self):
        """Reinicia completamente la simulación"""
        self.clear_graphs()
        
        # Reiniciar etiquetas
        self.temp_label.setText("-- °C")
        self.pressure_label.setText("-- hPa")
        self.accel_label.setText("-- g")
        self.height_label.setText("-- m")
        
        self.add_log("🔄 Simulación reiniciada")
    
    def add_log(self, message):
        """Añade un mensaje al log con timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
        # Auto-scroll al final
        cursor = self.log_text.textCursor()
        cursor.movePosition(cursor.End)
        self.log_text.setTextCursor(cursor)
    
    def closeEvent(self, event):
        """Maneja el cierre de la aplicación"""
        self.simulator.stop()
        self.simulator.wait()
        event.accept()


def main():
    app = QApplication(sys.argv)
    
    # Configuración global de estilo oscuro para pyqtgraph
    pg.setConfigOptions(background='#11111b', foreground='#cdd6f4')
    
    window = TelemetryDisplay()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()