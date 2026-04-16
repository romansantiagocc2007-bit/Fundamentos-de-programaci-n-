#CANSAT - PRUEBA DESDE LAPTOP


import cv2
import numpy as np
import os
from datetime import datetime


# CONFI

# Ruta imagenes de prueba
IMG_LEFT_PATH = r"C:\Users\roman\OneDrive\Escritorio\code\ASTERIUM\Img.izq.jpeg"
IMG_RIGHT_PATH = r"C:\Users\roman\OneDrive\Escritorio\code\ASTERIUM\Imgder.jpeg"

# Carpeta de salida
OUTPUT_DIR = "resultado_anaglifo"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# FUNCIÓN: GENERAR NOMBRE

def img_estereoscopica():
    return datetime.now().strftime("%Y%m%d_%H%M%S")

# FUNCIÓN: CARGAR IMÁGENES

def cargar_imagenes():
    img_left = cv2.imread(IMG_LEFT_PATH)
    img_right = cv2.imread(IMG_RIGHT_PATH)

    if img_left is None or img_right is None:
        print("Error: No se pudieron cargar las imágenes")
        print("Verifica las rutas o nombres de archivo")
        return None, None

    return img_left, img_right

# simetria de imagenes

def ajustar_tamano(img_left, img_right):
    alto = min(img_left.shape[0], img_right.shape[0])
    ancho = min(img_left.shape[1], img_right.shape[1])

    img_left = cv2.resize(img_left, (ancho, alto))
    img_right = cv2.resize(img_right, (ancho, alto))

    return img_left, img_right

# FUNCIÓN: GENERAR ANAGLIFO

def generar_anaglifo(img_left, img_right):
    # Separar canales (BGR en OpenCV)
    bL, gL, rL = cv2.split(img_left)
    bR, gR, rR = cv2.split(img_right)

    # Crear anaglifo:
    # Rojo (izquierda) + Verde/Azul (derecha)
    anaglifo = cv2.merge((bR, gR, rL))

    return anaglifo

# FUNCIÓN: GUARDAR RESULTADO


def guardar_resultado(anaglifo, nombre):
    path = os.path.join(OUTPUT_DIR, f"{nombre}_ANAGLIFO.jpg")
    cv2.imwrite(path, anaglifo)
    return path

# PROGRAMA PRINCIPAL

def main():

    print("Cargando imágenes...")

    img_left, img_right = cargar_imagenes()
    if img_left is None:
        return

    print("Ajustando tamaño...")
    img_left, img_right = ajustar_tamano(img_left, img_right)

    print("Generando anaglifo...")
    anaglifo = generar_anaglifo(img_left, img_right)

    nombre = img_estereoscopica()

    print("Guardando resultado...")
    path = guardar_resultado(anaglifo, nombre)

    print("Anaglifo generado en:", path)

    # Mostrar resultado
    cv2.imshow("Anaglifo 3D", anaglifo)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

    print("Proceso terminado correctamente")

# EJECUCIÓN

if __name__ == "__main__":
    main()