# Hand Tracking with MediaPipe + OpenCV

Proyecto de detección y seguimiento de manos en tiempo real utilizando Python, OpenCV y MediaPipe.

El sistema detecta las manos desde la cámara web, dibuja los puntos de referencia (landmarks) y muestra las conexiones y nombres de cada dedo en pantalla.

---

# Tecnologías Utilizadas

* Python 3.11.9
* OpenCV
* MediaPipe 0.10.9

---

# Importante

Este proyecto fue desarrollado utilizando:

## Python 3.11.9

MediaPipe puede presentar errores de compatibilidad con versiones recientes de Python como 3.12 o 3.13.

Por esta razón se recomienda trabajar específicamente con:

```bash
Python 3.11.9
```

---

# Requisitos Previos

Antes de ejecutar el proyecto es necesario:

* Tener Python 3.11.9 instalado
* Crear un entorno virtual
* Instalar las dependencias correctas

---

# Crear Entorno Virtual

Dentro de la carpeta del proyecto ejecutar:

```bash
py -3.11 -m venv venv
```

---

# Activar Entorno Virtual

## Windows

```bash
venv\Scripts\activate
```

---

# Instalar Dependencias

```bash
pip install opencv-python
pip install mediapipe==0.10.9
```

---

# ¿Por qué MediaPipe 0.10.9?

Las versiones recientes de MediaPipe cambiaron su estructura interna y ya no incluyen:

```python
mp.solutions
```

Este proyecto utiliza la API clásica de MediaPipe, por lo que es obligatorio instalar:

```bash
mediapipe==0.10.9
```

---

# Ejecutar Proyecto

```bash
python main.py
```

---

# Funcionalidades

* Detección de manos en tiempo real
* Seguimiento de landmarks
* Visualización de conexiones de la mano
* Detección de dedos:

  * Thumb
  * Index
  * Middle
  * Ring
  * Pinky
* Cámara en tiempo real
* Visualización usando OpenCV

---

# Estructura del Proyecto

```bash
tracker_mano_py/
│
├── main.py
├── README.md
└── venv/
```

---

# Librerías Utilizadas

## OpenCV

Utilizada para:

* Captura de video
* Manipulación de imágenes
* Renderizado en pantalla

## MediaPipe

Utilizada para:

* Detección de manos
* Tracking de landmarks
* Detección de dedos

---

# Autor

Proyecto desarrollado con Python + OpenCV + MediaPipe para prácticas de visión computacional y hand tracking en tiempo real.
