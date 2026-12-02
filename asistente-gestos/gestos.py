"""
Asistente de gestos con la cámara (Windows) - versión 2.

MANOS
  Palma abierta (5 dedos)            -> Win + Tab        (ver todas las ventanas)
  Puño cerrado                       -> Win + D          (mostrar escritorio / volver)
  1 dedo (índice)                    -> Ctrl + Tab       (pestaña siguiente)
  2 dedos (índice + medio)           -> Ctrl+Shift+Tab   (pestaña anterior)
  3 dedos (índice+medio+anular, o
           pulgar+índice+medio)      -> Abre Teams
  4 dedos (sin pulgar)               -> Abre SQL Server Management Studio
  Pulgar arriba                      -> Alt + Tab        (ventana anterior)
  Pulgar + meñique ("llamada")       -> Pausa / reanuda el asistente
  Las DOS manos con la palma abierta -> Abre WhatsApp

CARA
  Guiño con un ojo (sostenido)       -> Minimiza la ventana (Win + Abajo)
  Guiño con el otro ojo              -> Recorte de pantalla (Win + Shift + S)
  Boca bien abierta o lengua afuera  -> Cierra la pestaña (Ctrl + W)

Para cambiar qué hace cada gesto, edita el diccionario ACCIONES más abajo.
Teclas en la ventana de la cámara:  Q = salir,  P = pausar/reanudar,  C = activar/desactivar cara.
"""

import os
import subprocess
import sys
import time
import urllib.request

import cv2
import mediapipe as mp
import pyautogui

# ----------------------------- configuración -----------------------------
CAMARA = 0                  # 0 = cámara principal; prueba 1 si tienes otra
TIEMPO_SOSTENER = 0.6       # segundos que hay que sostener un gesto de mano
TIEMPO_SOSTENER_CARA = 0.8  # los gestos de cara piden un poco más (para no confundir un parpadeo)
ESPERA_ENTRE_ACCIONES = 1.5
USAR_CARA = True

UMBRAL_EXTENDIDO = 1.0      # baja a 0.95 si le cuesta ver dedos estirados; sube a 1.1 si ve dedos de más
UMBRAL_GUINO = 0.55         # qué tan cerrado debe estar el ojo del guiño
UMBRAL_OJO_ABIERTO = 0.35   # el otro ojo debe estar abierto
UMBRAL_BOCA = 0.55          # qué tan abierta debe estar la boca
UMBRAL_LENGUA = 0.4

SSMS = r"C:\Program Files\Microsoft SQL Server Management Studio 21\Release\Common7\IDE\SSMS.exe"

CARPETA = os.path.dirname(os.path.abspath(__file__))
MODELOS = {
    "mano": ("hand_landmarker.task",
             "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/1/hand_landmarker.task"),
    "cara": ("face_landmarker.task",
             "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task"),
}

pyautogui.FAILSAFE = False


# ------------------------------- acciones --------------------------------
def abrir_app_store(app_id, respaldo=None):
    """Abre una app de la Microsoft Store por su identificador (como Teams o WhatsApp)."""
    try:
        subprocess.Popen(["explorer.exe", f"shell:AppsFolder\\{app_id}"])
    except OSError:
        if respaldo:
            os.startfile(respaldo)


def abrir_teams():
    abrir_app_store("MSTeams_8wekyb3d8bbwe!MSTeams", "msteams:")


def abrir_whatsapp():
    abrir_app_store("5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App", "whatsapp:")


def abrir_ssms():
    if os.path.exists(SSMS):
        subprocess.Popen([SSMS])
    else:
        print("No encontré SSMS en:", SSMS)


ACCIONES = {
    # gesto:         (texto que se muestra,           acción)
    "PALMA":         ("Ver ventanas (Win+Tab)",        lambda: pyautogui.hotkey("win", "tab")),
    "PUNO":          ("Escritorio (Win+D)",            lambda: pyautogui.hotkey("win", "d")),
    "UNO":           ("Pestaña siguiente",             lambda: pyautogui.hotkey("ctrl", "tab")),
    "DOS":           ("Pestaña anterior",              lambda: pyautogui.hotkey("ctrl", "shift", "tab")),
    "TRES":          ("Abrir Teams",                   abrir_teams),
    "CUATRO":        ("Abrir SQL Server (SSMS)",       abrir_ssms),
    "PULGAR":        ("Ventana anterior (Alt+Tab)",    lambda: pyautogui.hotkey("alt", "tab")),
    "DOS_PALMAS":    ("Abrir WhatsApp",                abrir_whatsapp),
    "GUINO_A":       ("Minimizar ventana",             lambda: pyautogui.hotkey("win", "down")),
    "GUINO_B":       ("Recorte de pantalla",           lambda: pyautogui.hotkey("win", "shift", "s")),
    "BOCA":          ("Cerrar pestaña (Ctrl+W)",       lambda: pyautogui.hotkey("ctrl", "w")),
}


# --------------------------- lectura de la mano ---------------------------
def distancia(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5


def dedos_levantados(lm):
    """[pulgar, índice, medio, anular, meñique]: True si el dedo está estirado."""
    # Pulgar: la punta (4) se aleja de la base del meñique (17) más que su articulación (3)
    pulgar = distancia(lm[4], lm[17]) > distancia(lm[3], lm[17]) * 1.1
    # Demás dedos: la punta está más lejos de la muñeca (0) que la articulación media
    otros = [distancia(lm[t], lm[0]) > distancia(lm[p], lm[0]) * UMBRAL_EXTENDIDO * 1.05
             for t, p in ((8, 6), (12, 10), (16, 14), (20, 18))]
    return [pulgar] + otros


def clasificar_mano(lm):
    p, i, m, a, me = dedos_levantados(lm)
    if all([p, i, m, a, me]):
        return "PALMA"
    if not any([p, i, m, a, me]):
        return "PUNO"
    if p and me and not any([i, m, a]):
        return "PAUSA"
    if p and not any([i, m, a, me]) and lm[4].y < lm[3].y < lm[2].y:
        return "PULGAR"
    if i and m and a and me and not p:
        return "CUATRO"
    if (i and m and a and not me) or (p and i and m and not a and not me):
        return "TRES"
    if i and m and not a and not me:
        return "DOS"
    if i and not m and not a and not me:
        return "UNO"
    return None


def clasificar_manos(lista):
    gestos = [clasificar_mano(lm) for lm in lista]
    if len(gestos) == 2:
        if gestos[0] == "PALMA" and gestos[1] == "PALMA":
            return "DOS_PALMAS"
        return None  # con dos manos solo cuenta el gesto de dos palmas
    return gestos[0] if gestos else None


# --------------------------- lectura de la cara ---------------------------
def clasificar_cara(blend):
    s = {b.category_name: b.score for b in blend}
    ojo_izq, ojo_der = s.get("eyeBlinkLeft", 0), s.get("eyeBlinkRight", 0)
    if s.get("tongueOut", 0) > UMBRAL_LENGUA or s.get("jawOpen", 0) > UMBRAL_BOCA:
        return "BOCA"
    if ojo_izq > UMBRAL_GUINO and ojo_der < UMBRAL_OJO_ABIERTO:
        return "GUINO_A"
    if ojo_der > UMBRAL_GUINO and ojo_izq < UMBRAL_OJO_ABIERTO:
        return "GUINO_B"
    return None


# --------------------------------- main ----------------------------------
def ruta_modelo(clave):
    nombre, url = MODELOS[clave]
    ruta = os.path.join(CARPETA, nombre)
    if not os.path.exists(ruta):
        print(f"Descargando el modelo de {clave} (solo la primera vez)...")
        urllib.request.urlretrieve(url, ruta)
    return ruta


class Disparador:
    """Ejecuta un gesto solo si se sostiene un tiempo, y una sola vez por gesto."""

    def __init__(self, sostener):
        self.sostener = sostener
        self.gesto, self.desde, self.hecho = None, 0.0, False

    def listo(self, gesto, ahora):
        if gesto != self.gesto:
            self.gesto, self.desde, self.hecho = gesto, ahora, False
        if gesto and not self.hecho and ahora - self.desde >= self.sostener:
            self.hecho = True
            return True
        return False


def main():
    vision = mp.tasks.vision
    base = mp.tasks.BaseOptions
    modo = vision.RunningMode.VIDEO

    manos = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=base(model_asset_path=ruta_modelo("mano")),
        running_mode=modo, num_hands=2,
        min_hand_detection_confidence=0.6, min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.5))

    cara = None
    if USAR_CARA:
        cara = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=base(model_asset_path=ruta_modelo("cara")),
            running_mode=modo, num_faces=1, output_face_blendshapes=True))

    cam = cv2.VideoCapture(CAMARA, cv2.CAP_DSHOW)
    if not cam.isOpened():
        print("No se pudo abrir la cámara. Revisa que no la esté usando Teams u otra app.")
        sys.exit(1)

    activo, cara_activa = True, USAR_CARA
    disp_mano, disp_cara = Disparador(TIEMPO_SOSTENER), Disparador(TIEMPO_SOSTENER_CARA)
    ultimo_disparo, mensaje, mensaje_hasta = 0.0, "", 0.0
    inicio = time.time()

    while True:
        ok, frame = cam.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        imagen = mp.Image(image_format=mp.ImageFormat.SRGB,
                          data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        ts = int((time.time() - inicio) * 1000)
        h, w = frame.shape[:2]

        res_m = manos.detect_for_video(imagen, ts)
        gesto_mano = clasificar_manos(res_m.hand_landmarks)
        for lm in res_m.hand_landmarks:
            for pto in lm:
                cv2.circle(frame, (int(pto.x * w), int(pto.y * h)), 3, (0, 255, 0), -1)

        gesto_cara = None
        if cara and cara_activa:
            res_c = cara.detect_for_video(imagen, ts)
            if res_c.face_blendshapes:
                gesto_cara = clasificar_cara(res_c.face_blendshapes[0])

        ahora = time.time()
        for gesto, disp in ((gesto_mano, disp_mano), (gesto_cara, disp_cara)):
            if not disp.listo(gesto, ahora):
                continue
            if ahora - ultimo_disparo < ESPERA_ENTRE_ACCIONES:
                continue
            if gesto == "PAUSA":
                activo = not activo
                mensaje = "ACTIVO" if activo else "EN PAUSA"
            elif activo and gesto in ACCIONES:
                nombre, accion = ACCIONES[gesto]
                accion()
                mensaje = nombre
                print(time.strftime("%H:%M:%S"), "->", nombre)
            ultimo_disparo, mensaje_hasta = ahora, ahora + 1.5

        estado = "ACTIVO" if activo else "EN PAUSA (pulgar + menique para activar)"
        cv2.putText(frame, estado, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (0, 200, 0) if activo else (0, 0, 255), 2)
        cv2.putText(frame, f"Mano: {gesto_mano or '-'}   Cara: {gesto_cara or '-'}"
                    + ("" if cara_activa else " (apagada)"),
                    (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        if ahora < mensaje_hasta:
            cv2.putText(frame, mensaje, (10, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.imshow("Asistente de gestos  (Q salir, P pausa, C cara)", frame)

        tecla = cv2.waitKey(1) & 0xFF
        if tecla == ord("q"):
            break
        if tecla == ord("p"):
            activo = not activo
        if tecla == ord("c") and cara:
            cara_activa = not cara_activa

    cam.release()
    cv2.destroyAllWindows()
    manos.close()
    if cara:
        cara.close()


if __name__ == "__main__":
    main()
