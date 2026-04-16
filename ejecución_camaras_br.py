import cv2
import numpy as np
import os
from datetime import datetime

# CONFIG.

BASE_DIR = "mision_estereo"
LEFT_DIR = os.path.join(BASE_DIR, "original_izquierda")
RIGHT_DIR = os.path.join(BASE_DIR, "original_derecha")
ANAGLYPH_DIR = os.path.join(BASE_DIR, "resultado_anaglifo")

os.makedirs(LEFT_DIR, exist_ok=True)
os.makedirs(RIGHT_DIR, exist_ok=True)
os.makedirs(ANAGLYPH_DIR, exist_ok=True)

# Resolución 
WIDTH = 720
HEIGHT = 480

# FUNCIÓN: NOMBRE ÚNICO

def generar_nombre():
    return datetime.now().strftime("%Y%m%d_%H%M%S")

# FUNCIÓN: INICIALIZAR CÁMARAS

def inicializar_camaras():
    cam_left = cv2.VideoCapture(0)
    cam_right = cv2.VideoCapture(1)

    # Ajustar resolución
    cam_left.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cam_left.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

    cam_right.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cam_right.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

    if not cam_left.isOpened() or not cam_right.isOpened():
        print("Error: No se pudieron abrir ambas cámaras")
        return None, None

    return cam_left, cam_right

# FUNCIÓN: CAPTURA SIMULTÁNEA

def capturar(cam_left, cam_right):
    # Leer varios frames para estabilizar exposición
    for _ in range(5):
        cam_left.read()
        cam_right.read()

    ret1, frame_left = cam_left.read()
    ret2, frame_right = cam_right.read()

    if not ret1 or not ret2:
        print("Error en captura")
        return None, None

    return frame_left, frame_right

# FUNCIÓN: GUARDAR ORIGINALES

def guardar_originales(img_left, img_right, nombre):
    path_left = os.path.join(LEFT_DIR, f"{nombre}_L.jpg")
    path_right = os.path.join(RIGHT_DIR, f"{nombre}_R.jpg")

    cv2.imwrite(path_left, img_left)
    cv2.imwrite(path_right, img_right)

    return path_left, path_right

# FUNCIÓN: GENERAR ANAGLIFO

def generar_anaglifo(img_left, img_right):
    # Separar canales
    bL, gL, rL = cv2.split(img_left)
    bR, gR, rR = cv2.split(img_right)

    # Anaglifo
    anaglifo = cv2.merge((bR, gR, rL))

    return anaglifo

# FUNCIÓN: GUARDAR ANAGLIFO

def guardar_anaglifo(img, nombre):
    path = os.path.join(ANAGLYPH_DIR, f"{nombre}_ANAGLIFO.jpg")
    cv2.imwrite(path, img)
    return path

# PROGRAMA PRINCIPAL

def main():

    print("Inicializando sistema estereoscópico...")

    cam_left, cam_right = inicializar_camaras()
    if cam_left is None:
        return

    print("Capturando imagen única...")

    img_left, img_right = capturar(cam_left, cam_right)

    # Liberar cámaras inmediatamente
    cam_left.release()
    cam_right.release()

    if img_left is None:
        return

    nombre = generar_nombre()

    # Guardar imágenes originales 
    path_L, path_R = guardar_originales(img_left, img_right, nombre)

    print("Original izquierda:", path_L)
    print("Original derecha:", path_R)

    # Procesamiento: generar anaglifo
    anaglifo = generar_anaglifo(img_left, img_right)

    # Guardar resultado
    path_A = guardar_anaglifo(anaglifo, nombre)

    print("IMAGEN ESTEREOSCOPICA GENERADO:", path_A)

    # Visualización 
   cv2.imshow("Anaglifo 3D", anaglifo)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    print("COMPLETE =)")

if __name__ == "__main__":
    main()