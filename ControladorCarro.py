import cv2
import urllib.request
import numpy as np
import serial
import time
import tkinter as tk
from PIL import Image, ImageTk
from threading import Thread

# ==============================================
# CONFIGURACIÓN
# ==============================================

# URL del ESP32-CAM
ESP32_URL = 'http://192.168.1.44/capture'

# Puerto COM del HC-05 (ajusta según tu sistema)
BLUETOOTH_PORT = 'COM11'  # Windows: COM3, COM4, etc. | Linux/Mac: /dev/ttyUSB0
BLUETOOTH_BAUD = 9600

# Archivos del modelo de detección
CLASS_FILE = 'coco.names'
CONFIG_PATH = 'ssd_mobilenet_v3_large_coco_2020_01_14.pbtxt'
WEIGHTS_PATH = 'frozen_inference_graph.pb'


# ==============================================
# CLASE PRINCIPAL
# ==============================================

class CarroControlador:
    def __init__(self):
        self.conectado = False
        self.deteccion_activa = True
        self.auto_evitar = False  # Modo automático de evasión

        # Inicializar Bluetooth
        try:
            self.bluetooth = serial.Serial(BLUETOOTH_PORT, BLUETOOTH_BAUD, timeout=1)
            time.sleep(2)  # Esperar conexión
            self.conectado = True
            print(f"✓ Conectado a HC-05 en {BLUETOOTH_PORT}")
        except Exception as e:
            print(f"✗ Error conectando Bluetooth: {e}")
            self.bluetooth = None

        # Cargar clases del modelo
        self.class_names = []
        with open(CLASS_FILE, 'rt') as f:
            self.class_names = f.read().rstrip('\n').split('\n')

        # Cargar modelo de detección
        self.net = cv2.dnn_DetectionModel(WEIGHTS_PATH, CONFIG_PATH)
        self.net.setInputSize(320, 320)
        self.net.setInputScale(1.0 / 127.5)
        self.net.setInputMean((127.5, 127.5, 127.5))
        self.net.setInputSwapRB(True)

        # Crear interfaz gráfica
        self.crear_interfaz()

        # Iniciar captura de video en thread separado
        self.ejecutando = True
        self.video_thread = Thread(target=self.actualizar_video, daemon=True)
        self.video_thread.start()

    def crear_interfaz(self):
        """Crear ventana con controles y video"""
        self.root = tk.Tk()
        self.root.title("Control de Carro - ESP32-CAM")
        self.root.geometry("1000x700")
        self.root.configure(bg='#2c3e50')

        # Frame superior: Video
        frame_video = tk.Frame(self.root, bg='#2c3e50')
        frame_video.pack(pady=5)

        self.label_video = tk.Label(frame_video, bg='black', width=300, height=300)
        self.label_video.pack()

        # Frame de información
        frame_info = tk.Frame(self.root, bg='#34495e')
        frame_info.pack(fill='x', padx=10, pady=5)

        self.label_estado = tk.Label(
            frame_info,
            text="Estado: Detenido | Detección: Activa",
            font=('Arial', 12, 'bold'),
            bg='#34495e',
            fg='white'
        )
        self.label_estado.pack(pady=5)

        self.label_obstaculos = tk.Label(
            frame_info,
            text="Obstáculos: Ninguno",
            font=('Arial', 10),
            bg='#34495e',
            fg='#ecf0f1'
        )
        self.label_obstaculos.pack()

        # Frame de controles
        frame_controles = tk.Frame(self.root, bg='#2c3e50')
        frame_controles.pack(pady=10)

        # Botones de dirección
        btn_style = {
            'font': ('Arial', 14, 'bold'),
            'width': 8,
            'height': 2,
            'bg': '#3498db',
            'fg': 'white',
            'activebackground': '#2980b9',
            'relief': 'raised',
            'bd': 3
        }

        # Adelante
        btn_adelante = tk.Button(
            frame_controles,
            text="↑\nAdelante",
            command=lambda: self.enviar_comando('F'),
            **btn_style
        )
        btn_adelante.grid(row=0, column=1, padx=5, pady=5)

        # Izquierda
        btn_izquierda = tk.Button(
            frame_controles,
            text="←\nIzquierda",
            command=lambda: self.enviar_comando('L'),
            **btn_style
        )
        btn_izquierda.grid(row=1, column=0, padx=5, pady=5)

        # Stop
        btn_stop = tk.Button(
            frame_controles,
            text="■\nSTOP",
            command=lambda: self.enviar_comando('S'),
            font=('Arial', 14, 'bold'),
            width=8,
            height=2,
            bg='#e74c3c',
            fg='white',
            activebackground='#c0392b',
            relief='raised',
            bd=3
        )
        btn_stop.grid(row=1, column=1, padx=5, pady=5)

        # Derecha
        btn_derecha = tk.Button(
            frame_controles,
            text="→\nDerecha",
            command=lambda: self.enviar_comando('R'),
            **btn_style
        )
        btn_derecha.grid(row=1, column=2, padx=5, pady=5)

        # Atrás
        btn_atras = tk.Button(
            frame_controles,
            text="↓\nAtrás",
            command=lambda: self.enviar_comando('B'),
            **btn_style
        )
        btn_atras.grid(row=2, column=1, padx=5, pady=5)

        # Frame de opciones
        frame_opciones = tk.Frame(self.root, bg='#2c3e50')
        frame_opciones.pack(pady=10)

        # Toggle detección
        self.btn_deteccion = tk.Button(
            frame_opciones,
            text="Detección: ON",
            command=self.toggle_deteccion,
            font=('Arial', 10),
            width=15,
            bg='#27ae60',
            fg='white',
            relief='raised'
        )
        self.btn_deteccion.pack(side='left', padx=5)

        # Toggle auto-evasión
        self.btn_auto = tk.Button(
            frame_opciones,
            text="Auto-Evasión: OFF",
            command=self.toggle_auto,
            font=('Arial', 10),
            width=15,
            bg='#95a5a6',
            fg='white',
            relief='raised'
        )
        self.btn_auto.pack(side='left', padx=5)

        # Velocidad
        tk.Label(
            frame_opciones,
            text="Velocidad:",
            font=('Arial', 10),
            bg='#2c3e50',
            fg='white'
        ).pack(side='left', padx=5)

        self.scale_velocidad = tk.Scale(
            frame_opciones,
            from_=0,
            to=9,
            orient='horizontal',
            command=self.cambiar_velocidad,
            bg='#34495e',
            fg='white',
            length=200
        )
        self.scale_velocidad.set(7)
        self.scale_velocidad.pack(side='left', padx=5)

        # Vincular teclas
        self.root.bind('<KeyPress-w>', lambda e: self.enviar_comando('F'))
        self.root.bind('<KeyPress-s>', lambda e: self.enviar_comando('B'))
        self.root.bind('<KeyPress-a>', lambda e: self.enviar_comando('L'))
        self.root.bind('<KeyPress-d>', lambda e: self.enviar_comando('R'))
        self.root.bind('<KeyPress-space>', lambda e: self.enviar_comando('S'))

        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)

    def enviar_comando(self, comando):
        """Enviar comando por Bluetooth"""
        if self.bluetooth and self.conectado:
            try:
                self.bluetooth.write(comando.encode())
                estados = {
                    'F': 'Adelante',
                    'B': 'Atrás',
                    'L': 'Izquierda',
                    'R': 'Derecha',
                    'S': 'Detenido'
                }
                estado = estados.get(comando, 'Desconocido')
                self.label_estado.config(
                    text=f"Estado: {estado} | Detección: {'Activa' if self.deteccion_activa else 'Inactiva'}")
            except Exception as e:
                print(f"Error enviando comando: {e}")

    def cambiar_velocidad(self, valor):
        """Cambiar velocidad del carro"""
        self.enviar_comando(str(valor))

    def toggle_deteccion(self):
        """Activar/desactivar detección de objetos"""
        self.deteccion_activa = not self.deteccion_activa
        color = '#27ae60' if self.deteccion_activa else '#e74c3c'
        texto = 'ON' if self.deteccion_activa else 'OFF'
        self.btn_deteccion.config(text=f"Detección: {texto}", bg=color)

    def toggle_auto(self):
        """Activar/desactivar evasión automática"""
        self.auto_evitar = not self.auto_evitar
        color = '#27ae60' if self.auto_evitar else '#95a5a6'
        texto = 'ON' if self.auto_evitar else 'OFF'
        self.btn_auto.config(text=f"Auto-Evasión: {texto}", bg=color)

    def detectar_obstaculos(self, img):
        """Detectar objetos en la imagen"""
        obstaculos = []

        if not self.deteccion_activa:
            return img, obstaculos

        try:
            classIds, confs, bbox = self.net.detect(img, confThreshold=0.5)

            if len(classIds) != 0:
                for classId, confidence, box in zip(classIds.flatten(), confs.flatten(), bbox):
                    nombre_objeto = self.class_names[classId - 1]
                    obstaculos.append(nombre_objeto)

                    # Dibujar rectángulo y etiqueta
                    cv2.rectangle(img, box, color=(0, 255, 0), thickness=3)
                    cv2.putText(
                        img,
                        f"{nombre_objeto} {int(confidence * 100)}%",
                        (box[0] + 10, box[1] + 30),
                        cv2.FONT_HERSHEY_COMPLEX,
                        0.7,
                        (0, 255, 0),
                        2
                    )

                    # Si hay auto-evasión activada
                    if self.auto_evitar and self.es_obstaculo_critico(nombre_objeto, box, img.shape):
                        self.evitar_obstaculo()

        except Exception as e:
            print(f"Error en detección: {e}")

        return img, obstaculos

    def es_obstaculo_critico(self, nombre, box, img_shape):
        """Determinar si un objeto es un obstáculo crítico"""
        # Lista de objetos que se consideran obstáculos
        obstaculos_criticos = ['person', 'car', 'truck', 'chair', 'bottle', 'cup', 'dog', 'cat']

        # Verificar si está en el centro de la imagen
        img_h, img_w = img_shape[:2]
        box_center_x = box[0] + box[2] // 2
        centro_img = img_w // 2

        # Está en el tercio central y es un obstáculo
        return (nombre in obstaculos_criticos and
                abs(box_center_x - centro_img) < img_w // 3)

    def evitar_obstaculo(self):
        """Lógica simple de evasión automática"""
        self.enviar_comando('S')  # Detener
        time.sleep(0.3)
        self.enviar_comando('B')  # Retroceder
        time.sleep(0.5)
        self.enviar_comando('R')  # Girar derecha
        time.sleep(0.4)
        self.enviar_comando('S')  # Detener

    def actualizar_video(self):
        """Thread para actualizar video continuamente"""
        while self.ejecutando:
            try:
                # Capturar imagen del ESP32
                img_response = urllib.request.urlopen(ESP32_URL, timeout=5)
                img_np = np.array(bytearray(img_response.read()), dtype=np.uint8)
                img = cv2.imdecode(img_np, -1)

                # Rotar imagen
                #img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)

                # Detectar obstáculos
                img, obstaculos = self.detectar_obstaculos(img)

                # Actualizar etiqueta de obstáculos
                if obstaculos:
                    texto_obstaculos = f"Obstáculos: {', '.join(set(obstaculos))}"
                else:
                    texto_obstaculos = "Obstáculos: Ninguno"

                self.label_obstaculos.config(text=texto_obstaculos)

                # Convertir para Tkinter
                img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                img_pil = Image.fromarray(img_rgb)
                img_pil = img_pil.resize((640, 480), Image.Resampling.LANCZOS)
                img_tk = ImageTk.PhotoImage(img_pil)

                # Actualizar label
                self.label_video.config(image=img_tk)
                self.label_video.image = img_tk

            except Exception as e:
                print(f"Error capturando video: {e}")
                time.sleep(1)

    def cerrar(self):
        """Cerrar aplicación correctamente"""
        self.ejecutando = False
        self.enviar_comando('S')  # Detener carro
        if self.bluetooth:
            self.bluetooth.close()
        self.root.destroy()

    def ejecutar(self):
        """Iniciar aplicación"""
        self.root.mainloop()


# ==============================================
# EJECUTAR PROGRAMA
# ==============================================

if __name__ == "__main__":
    print("=== Control de Carro con ESP32-CAM ===")
    print("Controles:")
    print("  W/↑ - Adelante")
    print("  S/↓ - Atrás")
    print("  A/← - Izquierda")
    print("  D/→ - Derecha")
    print("  ESPACIO - Detener")
    print("\n¡Iniciando aplicación...\n")

    app = CarroControlador()
    app.ejecutar()