"""
Asistente de gestos con la cámara (Windows) - versión 3.

UNA MANO
  Palma abierta (5)            -> Vista de ventanas (Win+Tab). Luego muestra el NÚMERO de la ventana.
  Puño cerrado                 -> Escritorio (Win+D) + menú numerado: muestra el número para traerla.
  1 dedo (índice)              -> Abre Claude
  2 dedos (índice + medio)     -> Abre WhatsApp y entra en MODO WHATSAPP:
                                    1 dedo = chat siguiente, 2 dedos = chat anterior,
                                    pulgar arriba = entrar al chat a escribir (los gestos se apagan),
                                    pulgar abajo = salir del chat y volver a elegir, puño = salir del modo
  3 dedos                      -> Abre Brave y entra en MODO BRAVE: muestra el número de la pestaña
                                  (Ctrl+1..9). Si hay varias ventanas de Brave, primero un menú numerado.
  4 dedos (sin pulgar)         -> Escritorio remoto (servidor)
  Pulgar arriba                -> Ventana anterior (Alt+Tab)
  Pulgar + meñique ("llamada") -> Pausa / reanuda el asistente

DOS MANOS (se cuentan los dedos de las dos)
  6 dedos                      -> Abre el correo (Outlook)
  7 dedos                      -> Abre el Explorador de archivos y entra en MODO CARPETAS
  10 dedos (dos palmas)        -> Abre SQL Server Management Studio (base de datos)

MODO CARPETAS (después de los 7 dedos; se sale con el puño)
  Paso 1 - elegir lugar con los dedos (1 a 10, sale el menú en pantalla):
     1 Inicio, 2 Galería, 3 OneDrive, 4 Escritorio, 5 Descargas, 6 Documentos,
     7 Imágenes, 8 Música, 9 Vídeos, 10 Este equipo
  Paso 2 - moverse dentro de la carpeta:
     1 dedo -> bajar   2 dedos -> subir   Pulgar arriba -> abrir carpeta o archivo
     "L" (pulgar + índice) o 4 dedos -> carpeta anterior
     3 dedos o palma abierta -> volver al menú de lugares

CARA
  Guiño con un ojo   -> Minimiza la ventana        Guiño con el otro -> Recorte de pantalla
  Boca bien abierta o lengua afuera -> Cierra la pestaña (Ctrl+W)

Modo segundo plano:  pythonw gestos.py --fondo   (sin ventana de cámara; solo avisos pequeños)
Teclas en la ventana de cámara (modo normal):  Q salir,  P pausa,  C cara on/off.
"""

import ctypes
import json
from ctypes import wintypes
import os
import subprocess
import sys
import time
import urllib.request

import cv2
import mediapipe as mp
import numpy as np
import pyautogui

# ----------------------------- configuración -----------------------------
CAMARA = 0
TIEMPO_SOSTENER = 0.6         # segundos que hay que sostener un gesto
TIEMPO_SOSTENER_SELECCION = 0.4
TIEMPO_SOSTENER_CARA = 0.8
ESPERA_ENTRE_ACCIONES = 1.2
DURACION_SELECCION = 7.0      # segundos para elegir ventana después de palma / puño / Brave
DURACION_CHAT = 600.0         # mientras escribes en un chat, los gestos esperan (10 min)
DURACION_MODO_CARPETAS = 30.0 # se sale solo si no haces nada en este tiempo
REPETIR_CARPETAS = 0.6        # en modo carpetas, si sostienes el gesto se repite
USAR_CARA = True

UMBRAL_EXTENDIDO = 1.0
UMBRAL_ANULAR = 0.95        # el anular casi nunca se estira del todo
UMBRAL_GUINO, UMBRAL_OJO_ABIERTO = 0.55, 0.35
UMBRAL_BOCA, UMBRAL_LENGUA = 0.55, 0.4

LOCAL = os.environ.get("LOCALAPPDATA", "")
# nombre: (programas .exe que lo identifican, texto que debe tener el título o None,
#          texto que debe tener la ruta del .exe o None, formas de abrirlo si no está abierto)
# Formas: "inicio:Nombre" = como sale en el menú Inicio (no toma apps instaladas desde el navegador),
#         "app:ID" = app de la Microsoft Store, o la ruta de un .exe.
PROGRAMAS = {
    "Claude":     (("claude.exe",), None, None, ["inicio:Claude"]),
    "WhatsApp":   (("whatsapp",), None, None,
                   ["app:5319275A.WhatsAppDesktop_cv1g1gvanyjgm!App", "inicio:WhatsApp"]),
    "Brave":      (("brave.exe",), "Brave", None,
                   [os.path.join(LOCAL, "BraveSoftware", "Brave-Browser", "Application", "brave.exe")]),
    "Outlook":    (("olk.exe", "outlook.exe"), None, None,
                   ["app:Microsoft.OutlookForWindows_8wekyb3d8bbwe!Microsoft.OutlookforWindows", "inicio:Outlook"]),
    "Explorador": (("explorer.exe",), None, None, ["explorer.exe"]),
    "SSMS":       (("ssms.exe",), None, None,
                   [r"C:\Program Files\Microsoft SQL Server Management Studio 21\Release\Common7\IDE\SSMS.exe",
                    "inicio:SQL Server Management Studio"]),
    "Escritorio remoto": (("mstsc.exe",), None, None, ["mstsc.exe"]),
}

# Lugares del modo carpetas, en orden: el número de dedos elige el lugar.
LUGARES = [
    ("Inicio",      "shell:::{f874310e-b6b7-47dc-bc84-b9e6b38f5903}"),
    ("Galeria",     "shell:::{e88865ea-0e1c-4e20-9aa6-edcd0212c87c}"),
    ("OneDrive",    os.environ.get("OneDriveCommercial") or os.environ.get("OneDrive") or "shell:OneDrive"),
    ("Escritorio",  "shell:Desktop"),
    ("Descargas",   "shell:Downloads"),
    ("Documentos",  "shell:Personal"),
    ("Imagenes",    "shell:My Pictures"),
    ("Musica",      "shell:My Music"),
    ("Videos",      "shell:My Video"),
    ("Este equipo", "shell:MyComputerFolder"),
]
TIEMPO_SOSTENER_NUMERO = 0.8

CARPETA = os.path.dirname(os.path.abspath(__file__))
MODELOS = {
    "mano": ("hand_landmarker.task", "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
                                     "hand_landmarker/float16/1/hand_landmarker.task"),
    "cara": ("face_landmarker.task", "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
                                     "face_landmarker/float16/1/face_landmarker.task"),
}
ARCHIVO_PID = os.path.join(CARPETA, "asistente.pid")
ARCHIVO_LOG = os.path.join(CARPETA, "asistente.log")
FONDO = "--fondo" in sys.argv
DEDOS = ["Pulgar", "Indice", "Medio", "Anular", "Menique"]

pyautogui.FAILSAFE = False


def log(*texto):
    linea = time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(str(t) for t in texto)
    if FONDO:
        with open(ARCHIVO_LOG, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    else:
        print(linea)


# ------------------------------- ventanas --------------------------------
# Las ventanas se reconocen por el PROGRAMA que las abrió (brave.exe, claude.exe...), no por el título.
user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
dwmapi = ctypes.windll.dwmapi
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetWindow.restype = wintypes.HWND
IGNORAR_TITULOS = ("Program Manager", "Asistente", "Microsoft Text Input Application")
IGNORAR_EXES = ("textinputhost.exe", "shellexperiencehost.exe", "searchhost.exe",
                "startmenuexperiencehost.exe", "lockapp.exe")


class Ventana:
    def __init__(self, hwnd, title, ruta):
        self.hwnd, self.title, self.ruta = hwnd, title, ruta
        self.exe = os.path.basename(ruta).lower()

    def __repr__(self):
        return f"{self.title} [{self.exe}]"


def _ruta_proceso(hwnd):
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = kernel32.OpenProcess(0x1000, False, pid.value)
    if not h:
        return ""
    buf, tam = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
    ok = kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(tam))
    kernel32.CloseHandle(h)
    return buf.value if ok else ""


def _ruta_real(hwnd, ruta):
    """Las apps de la Store salen como ApplicationFrameHost: buscamos el programa de adentro."""
    if not ruta.lower().endswith("applicationframehost.exe"):
        return ruta
    encontrada = []

    def hijo(h, _):
        r = _ruta_proceso(h)
        if r and not r.lower().endswith("applicationframehost.exe"):
            encontrada.append(r)
            return False
        return True
    user32.EnumChildWindows(hwnd, ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(hijo), 0)
    return encontrada[0] if encontrada else ruta


def ventanas_abiertas():
    """Ventanas normales visibles, de la más reciente a la más antigua."""
    lista = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd) or user32.GetWindow(hwnd, 4):   # 4 = tiene dueño
            return True
        if user32.GetWindowLongW(hwnd, -20) & 0x80:                       # ventana de herramientas
            return True
        oculta = ctypes.c_int(0)
        dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(oculta), 4)   # escondida por Windows
        if oculta.value:
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if not n:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        titulo = buf.value.strip()
        if any(i in titulo for i in IGNORAR_TITULOS):
            return True
        ruta = _ruta_real(hwnd, _ruta_proceso(hwnd))
        v = Ventana(hwnd, titulo, ruta)
        if v.exe in IGNORAR_EXES:
            return True
        lista.append(v)
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return lista


def ventanas(nombre=None):
    """Todas las ventanas, o solo las del programa indicado (clave de PROGRAMAS)."""
    lista = ventanas_abiertas()
    if not nombre:
        return lista
    exes, titulo, ruta, _ = PROGRAMAS[nombre]
    if not exes:
        return []
    res = [v for v in lista if any(e in v.exe for e in exes)
           and (not ruta or ruta.lower() in v.ruta.lower())]
    if titulo:
        con_titulo = [v for v in res if titulo in v.title]
        res = con_titulo or res
    return res


def activar(v):
    try:
        if user32.IsIconic(v.hwnd):
            user32.ShowWindow(v.hwnd, 9)        # restaurar
        pyautogui.press("alt")                  # truco para que Windows deje traer la ventana al frente
        user32.SetForegroundWindow(v.hwnd)
    except Exception as e:  # noqa: BLE001
        log("No pude activar la ventana:", v, e)


def pegar_texto(texto):
    """Copia texto al portapapeles de Windows (sirve con tildes y rutas largas)."""
    user32.OpenClipboard.argtypes = [wintypes.HWND]
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    datos = ctypes.create_unicode_buffer(texto)
    tam = ctypes.sizeof(datos)
    for _ in range(5):
        if user32.OpenClipboard(None):
            break
        time.sleep(0.1)
    else:
        return
    try:
        user32.EmptyClipboard()
        h = kernel32.GlobalAlloc(0x0002, tam)
        p = kernel32.GlobalLock(h)
        ctypes.memmove(p, datos, tam)
        kernel32.GlobalUnlock(h)
        user32.SetClipboardData(13, h)   # 13 = texto Unicode
    finally:
        user32.CloseClipboard()


_APPS_INICIO = None


def apps_inicio():
    """Apps del menú Inicio (nombre e identificador), leídas una vez."""
    global _APPS_INICIO
    if _APPS_INICIO is None:
        try:
            salida = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Get-StartApps | ConvertTo-Json -Compress"],
                capture_output=True, text=True, timeout=20, creationflags=0x08000000).stdout
            datos = json.loads(salida) if salida.strip() else []
            _APPS_INICIO = datos if isinstance(datos, list) else [datos]
        except Exception as e:  # noqa: BLE001
            log("No pude leer el menú Inicio:", e)
            _APPS_INICIO = []
    return _APPS_INICIO


def abrir_desde_inicio(nombre):
    navegador = ("_crx_", "Brave", "Chrome", "Edge", "msedge")
    candidatas = [a for a in apps_inicio()
                  if nombre.lower() in str(a.get("Name", "")).lower()
                  and not any(n.lower() in str(a.get("AppID", "")).lower() for n in navegador)]
    if not candidatas:
        return False
    candidatas.sort(key=lambda a: (a["Name"].lower() != nombre.lower(), len(a["Name"])))
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + candidatas[0]["AppID"]])
    return True


def abrir(nombre):
    """Si el programa ya está abierto, trae su ventana; si no, lo abre."""
    abiertas = ventanas(nombre)
    if abiertas:
        activar(abiertas[0])
        return
    for forma in PROGRAMAS[nombre][3]:
        try:
            if forma.startswith("app:"):
                subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + forma[4:]])
            elif forma.startswith("inicio:"):
                if not abrir_desde_inicio(forma[7:]):
                    continue
            elif os.path.exists(forma) or not os.path.isabs(forma):
                subprocess.Popen([forma])
            else:
                continue
            return
        except OSError:
            continue
    log("No encontré cómo abrir", nombre)


def diagnostico():
    """python gestos.py --ventanas : muestra cada ventana abierta con su programa."""
    for v in ventanas_abiertas():
        print(f"{v.exe:<28} {v.title[:60]:<62} {v.ruta}")


# ---------------------------- lectura de manos ----------------------------
def distancia(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5


def dedos(lm):
    """[pulgar, índice, medio, anular, meñique] -> True si está estirado."""
    pulgar = distancia(lm[4], lm[17]) > distancia(lm[3], lm[17]) * 1.1
    umbrales = (UMBRAL_EXTENDIDO, UMBRAL_EXTENDIDO, UMBRAL_ANULAR, UMBRAL_EXTENDIDO)
    otros = [distancia(lm[t], lm[0]) > distancia(lm[p], lm[0]) * u
             for (t, p), u in zip(((8, 6), (12, 10), (16, 14), (20, 18)), umbrales)]
    return [pulgar] + otros


def gesto_una_mano(lm):
    p, i, m, a, me = d = dedos(lm)
    if all(d):
        return "PALMA"
    if not any(d):
        return "PUNO"
    if p and me and not (i or m or a):
        return "PAUSA"
    if p and not (i or m or a or me) and lm[4].y < lm[3].y < lm[2].y:
        return "PULGAR"
    if p and not (i or m or a or me) and lm[4].y > lm[3].y > lm[2].y:
        return "PULGAR_ABAJO"
    if p and i and not (m or a or me):
        return "L"
    if i and m and a and me and not p:
        return "CUATRO"
    if (i and m and a and not me) or (p and i and m and not a and not me):
        return "TRES"
    if i and m and not (a or me):
        return "DOS"
    if i and not (m or a or me):
        return "UNO"
    return None


def dedo_doblado(lm):
    """Si hay exactamente un dedo doblado y los otros 4 estirados, devuelve su número (0-4)."""
    d = dedos(lm)
    if d.count(False) == 1:
        return d.index(False)
    return None


def contar_dedos(manos):
    """Total de dedos estirados (0 = puño con una mano). None si no hay manos."""
    if not manos:
        return None
    return sum(sum(dedos(lm)) for lm in manos)


def gesto_dos_manos(lista):
    total = sum(sum(dedos(lm)) for lm in lista)
    return {6: "SEIS", 7: "SIETE", 10: "DIEZ"}.get(total)


# ----------------------------- lectura de cara -----------------------------
def gesto_cara(blend):
    s = {b.category_name: b.score for b in blend}
    izq, der = s.get("eyeBlinkLeft", 0), s.get("eyeBlinkRight", 0)
    if s.get("tongueOut", 0) > UMBRAL_LENGUA or s.get("jawOpen", 0) > UMBRAL_BOCA:
        return "BOCA"
    if izq > UMBRAL_GUINO and der < UMBRAL_OJO_ABIERTO:
        return "GUINO_A"
    if der > UMBRAL_GUINO and izq < UMBRAL_OJO_ABIERTO:
        return "GUINO_B"
    return None


# ------------------------------ aviso en pantalla ------------------------------
class Aviso:
    """Ventanita siempre encima con mensajes y menús (sirve también en segundo plano)."""
    NOMBRE = "Asistente"

    def __init__(self):
        self.lineas, self.hasta, self.visible = [], 0.0, False
        self.veo = None   # gesto que se está viendo (se muestra en los modos)
        ancho, alto = pyautogui.size()
        self.pos = (ancho - 560, alto - 300)
        self.alto_pantalla = alto

    def mostrar(self, lineas, segundos=1.5):
        self.lineas = lineas if isinstance(lineas, list) else [lineas]
        self.hasta = time.time() + segundos

    def dibujar(self):
        if time.time() > self.hasta:
            if self.visible:
                cv2.destroyWindow(self.NOMBRE)
                self.visible = False
            return
        lineas = self.lineas + ([f"Veo: {self.veo or '-'}"] if self.veo is not None else [])
        img = np.zeros((40 + 32 * len(lineas), 540, 3), np.uint8)
        img[:] = (40, 30, 20)
        for n, texto in enumerate(lineas):
            cv2.putText(img, texto[:44], (14, 34 + 32 * n), cv2.FONT_HERSHEY_SIMPLEX,
                        0.7, (0, 230, 255) if n == 0 else (255, 255, 255), 2)
        cv2.imshow(self.NOMBRE, img)
        if not self.visible or getattr(self, "_alto", 0) != img.shape[0]:
            cv2.setWindowProperty(self.NOMBRE, cv2.WND_PROP_TOPMOST, 1)
            cv2.moveWindow(self.NOMBRE, self.pos[0], self.alto_pantalla - img.shape[0] - 90)
            self._alto = img.shape[0]
            self.visible = True


# --------------------------------- lógica ---------------------------------
class Disparador:
    def __init__(self, sostener, repetir=None):
        self.sostener, self.repetir = sostener, repetir
        self.gesto, self.desde, self.ultimo = None, 0.0, None
        self.bloqueado = False

    def bloquear(self, gesto):
        """El gesto que tienes ahora no cuenta hasta que lo cambies."""
        self.gesto, self.desde, self.ultimo, self.bloqueado = gesto, time.time(), time.time(), True

    def listo(self, gesto, ahora):
        if gesto != self.gesto:
            self.gesto, self.desde, self.ultimo, self.bloqueado = gesto, ahora, None, False
            return False
        if self.bloqueado:
            return False
        if gesto is None or ahora - self.desde < self.sostener:
            return False
        if self.ultimo is None or (self.repetir and ahora - self.ultimo >= self.repetir):
            self.ultimo = ahora
            return True
        return False


class Asistente:
    def __init__(self):
        self.activo = True
        self.modo = None            # None | "TASKVIEW" | "MENU" | "CARPETAS"
        self.sub = None             # en CARPETAS: "LUGAR" (elegir lugar) | "NAVEGAR"
        self.modo_hasta = 0.0
        self.menu = []              # ventanas para elegir en modo MENU
        self.ultimo = 0.0
        self.aviso = Aviso()
        self.d_mano = Disparador(TIEMPO_SOSTENER)
        self.d_sel = Disparador(TIEMPO_SOSTENER_SELECCION)
        self.d_carp = Disparador(TIEMPO_SOSTENER, REPETIR_CARPETAS)
        self.d_num = Disparador(TIEMPO_SOSTENER_NUMERO)
        self._ultima_mano = None
        self.despues = None
        self.d_cara = Disparador(TIEMPO_SOSTENER_CARA)

    # ---- utilidades
    def decir(self, texto, seg=1.5):
        log("->", texto)
        self.aviso.mostrar(texto, seg)

    def abrir_menu(self, lista, titulo, numero_actual, despues=None):
        """Menú de ventanas: se elige mostrando el número con los dedos (puño = cancelar)."""
        self.menu, self.despues = lista[:9], despues
        self.modo, self.modo_hasta = "MENU", time.time() + DURACION_SELECCION
        self.d_num.bloquear(numero_actual)
        lineas = [titulo + " - muestra el numero:"]
        lineas += [f"{n + 1}. {w.title}" for n, w in enumerate(self.menu)]
        lineas += ["Puno = cancelar"]
        self.aviso.mostrar(lineas, DURACION_SELECCION)

    def modo_brave(self, numero_actual):
        """Pestañas de Brave: el número de dedos es la pestaña (Ctrl+1 ... Ctrl+9)."""
        self.modo, self.modo_hasta = "BRAVE", time.time() + DURACION_MODO_CARPETAS
        self.d_num.bloquear(numero_actual)
        self.aviso.mostrar(["BRAVE - pestanas", "Muestra el numero de la pestana",
                            "(9 = la ultima) | Puno = salir"], DURACION_MODO_CARPETAS)

    def salir_modo(self, texto=None):
        if self.modo == "TASKVIEW":
            pyautogui.press("esc")
        self.modo, self.menu, self.sub = None, [], None
        if texto:
            self.decir(texto)
        else:
            self.aviso.hasta = 0

    # ---- acciones de una mano
    def accion_mano(self, g):
        if g == "PALMA":
            pyautogui.hotkey("win", "tab")
            self.modo, self.modo_hasta = "TASKVIEW", time.time() + DURACION_SELECCION
            self.d_num.bloquear(5)
            self.aviso.mostrar(["Vista de ventanas", "Muestra el numero de la ventana",
                                "(cambia de gesto primero) | Puno = cancelar"], DURACION_SELECCION)
        elif g == "PUNO":
            lista = ventanas()
            pyautogui.hotkey("win", "d")
            if lista:
                self.abrir_menu(lista, "Escritorio", 0)
        elif g == "UNO":
            self.decir("Abriendo Claude"); abrir("Claude")
        elif g == "DOS":
            log("-> WhatsApp - MODO WHATSAPP"); abrir("WhatsApp")
            self.modo = "WHATSAPP"
            self.wa_lista()
        elif g == "TRES":
            sesiones = ventanas("Brave")
            if len(sesiones) > 1:
                self.abrir_menu(sesiones, "Ventanas de Brave", 3, despues="BRAVE")
            else:
                log("-> Brave"); abrir("Brave")
                self.modo_brave(3)
        elif g == "CUATRO":
            self.decir("Escritorio remoto"); abrir("Escritorio remoto")
        elif g == "PULGAR":
            self.decir("Ventana anterior"); pyautogui.hotkey("alt", "tab")
        elif g == "SEIS":
            self.decir("Abriendo correo"); abrir("Outlook")
        elif g == "SIETE":
            log("-> Explorador - MODO CARPETAS"); abrir("Explorador")
            self.modo = "CARPETAS"
            self.menu_lugares(7)
        elif g == "DIEZ":
            self.decir("Abriendo SQL Server"); abrir("SSMS")
        elif g == "GUINO_A":
            self.decir("Minimizar"); pyautogui.hotkey("win", "down")
        elif g == "GUINO_B":
            self.decir("Recorte de pantalla"); pyautogui.hotkey("win", "shift", "s")
        elif g == "BOCA":
            self.decir("Cerrar pestana"); pyautogui.hotkey("ctrl", "w")

    def menu_lugares(self, numero_actual):
        """Paso 1 del modo carpetas: muestra los lugares numerados."""
        self.sub = "LUGAR"
        self.modo_hasta = time.time() + DURACION_MODO_CARPETAS
        # el número que tienes en la mano ahora mismo no cuenta hasta que lo cambies
        self.d_num.bloquear(numero_actual)
        lineas = ["CARPETAS - muestra el numero:"]
        lineas += [f"{n + 1}. {nombre}" for n, (nombre, _) in enumerate(LUGARES)]
        lineas += ["Puno = salir"]
        self.aviso.mostrar(lineas, DURACION_MODO_CARPETAS)

    def ir_a_lugar(self, numero):
        nombre, ruta = LUGARES[numero - 1]
        abiertas = ventanas("Explorador")
        if abiertas:
            activar(abiertas[0])
            time.sleep(0.3)
        else:
            abrir("Explorador")
            time.sleep(1.5)
        pegar_texto(ruta)
        pyautogui.hotkey("ctrl", "l")
        time.sleep(0.2)
        pyautogui.hotkey("ctrl", "v")
        pyautogui.press("enter")
        self.sub = "NAVEGAR"
        self.modo_hasta = time.time() + DURACION_MODO_CARPETAS
        self.d_carp.gesto, self.d_carp.ultimo = None, None
        self.aviso.mostrar([f"{numero}. {nombre}", "1 dedo bajar | 2 subir",
                            "Pulgar arriba abrir | L atras", "3 dedos lugares | Puno salir"], 4)

    # ---- modo WhatsApp
    def wa_lista(self):
        self.sub = "LISTA"
        self.modo_hasta = time.time() + DURACION_MODO_CARPETAS
        self.d_carp.bloquear("DOS")   # el 2 con que abriste no cuenta
        self.aviso.mostrar(["WHATSAPP - elegir chat", "1 dedo: chat siguiente", "2 dedos: chat anterior",
                            "Pulgar arriba: escribir", "Puno: salir"], DURACION_MODO_CARPETAS)

    def accion_whatsapp(self, g):
        if self.sub == "LISTA":
            if g == "UNO":
                pyautogui.hotkey("ctrl", "tab")
            elif g == "DOS":
                pyautogui.hotkey("ctrl", "shift", "tab")
            elif g == "PULGAR":
                pyautogui.press("enter")            # abre el chat marcado y deja listo para escribir
                self.sub = "CHAT"
                self.modo_hasta = time.time() + DURACION_CHAT
                self.aviso.mostrar(["Escribe normal.", "Pulgar abajo = volver a los chats"], 3)
                return
            elif g == "PUNO":
                self.salir_modo("Sali de MODO WHATSAPP")
                return
            self.modo_hasta = time.time() + DURACION_MODO_CARPETAS
        elif self.sub == "CHAT" and g == "PULGAR_ABAJO":
            self.wa_lista()
            self.d_carp.bloquear("PULGAR_ABAJO")

    def accion_carpetas(self, g):
        teclas = {"UNO": ("down",), "DOS": ("up",), "PULGAR": ("enter",), "L": ("alt", "left"),
                  "CUATRO": ("alt", "left")}
        if g == "PUNO":
            self.sub = None
            self.salir_modo("Sali de MODO CARPETAS")
        elif g in ("TRES", "PALMA"):
            self.menu_lugares(contar_dedos([self._ultima_mano]) if self._ultima_mano else 3)
        elif g in teclas:
            pyautogui.hotkey(*teclas[g])
            self.modo_hasta = time.time() + DURACION_MODO_CARPETAS

    def elegir(self, numero):
        if self.modo == "TASKVIEW":
            pyautogui.press("right", presses=numero - 1, interval=0.08)
            pyautogui.press("enter")
            self.modo = None
            self.decir(f"Ventana {numero}")
        elif self.modo == "MENU" and numero <= len(self.menu):
            w = self.menu[numero - 1]
            despues = self.despues
            self.modo, self.menu = None, []
            activar(w)
            if despues == "BRAVE":
                self.modo_brave(numero)
            else:
                self.decir(w.title)
        elif self.modo == "BRAVE" and 1 <= numero <= 9:
            pyautogui.hotkey("ctrl", str(numero))
            self.modo_hasta = time.time() + DURACION_MODO_CARPETAS

    # ---- ciclo principal
    def procesar(self, manos, cara_g, ahora):
        if self.modo and ahora > self.modo_hasta:
            self.salir_modo()

        una = manos[0] if len(manos) == 1 else None
        g_mano = gesto_una_mano(una) if una else (gesto_dos_manos(manos) if len(manos) == 2 else None)

        if g_mano == "PAUSA" and self.d_mano.listo(g_mano, ahora):
            self.activo = not self.activo
            self.salir_modo("ACTIVO" if self.activo else "EN PAUSA")
            return g_mano
        if not self.activo:
            self.d_mano.listo(g_mano, ahora)
            return g_mano

        # Menús de ventanas y pestañas de Brave: se elige mostrando el número
        if self.modo in ("TASKVIEW", "MENU", "BRAVE"):
            numero = contar_dedos(manos)
            self.aviso.veo = "-" if numero is None else str(numero)
            if self.d_num.listo(numero, ahora):
                if numero == 0:
                    self.salir_modo("Sali de BRAVE" if self.modo == "BRAVE" else "Cancelado")
                elif numero:
                    self.elegir(numero)
                    self.ultimo = ahora
            return g_mano

        self._ultima_mano = una
        self.aviso.veo = (g_mano or "-") if self.modo in ("CARPETAS", "WHATSAPP") and self.sub != "CHAT" else None

        if self.modo == "WHATSAPP":
            if self.sub == "CHAT":
                # escribiendo: solo cuenta el pulgar abajo, sostenido 1 segundo
                if self.d_carp.listo(g_mano if g_mano == "PULGAR_ABAJO" else None, ahora):
                    self.accion_whatsapp(g_mano)
            elif self.d_carp.listo(g_mano, ahora):
                self.accion_whatsapp(g_mano)
            return g_mano

        if self.modo == "CARPETAS":
            if self.sub == "LUGAR":
                numero = contar_dedos(manos)
                if self.d_num.listo(numero, ahora):
                    if numero == 0:
                        self.sub = None
                        self.salir_modo("Sali de MODO CARPETAS")
                    elif 1 <= numero <= len(LUGARES):
                        self.ir_a_lugar(numero)
            elif self.d_carp.listo(g_mano, ahora):
                self.accion_carpetas(g_mano)
            return g_mano

        if ahora - self.ultimo >= ESPERA_ENTRE_ACCIONES:
            for g, disp in ((g_mano, self.d_mano), (cara_g, self.d_cara)):
                if disp.listo(g, ahora) and g:
                    self.accion_mano(g)
                    self.ultimo = ahora
                    break
        else:
            self.d_mano.listo(g_mano, ahora)
            self.d_cara.listo(cara_g, ahora)
        return g_mano


# --------------------------------- inicio ---------------------------------
def ruta_modelo(clave):
    nombre, url = MODELOS[clave]
    ruta = os.path.join(CARPETA, nombre)
    if not os.path.exists(ruta):
        log("Descargando modelo de", clave)
        urllib.request.urlretrieve(url, ruta)
    return ruta


def ya_corriendo():
    if not os.path.exists(ARCHIVO_PID):
        return False
    try:
        pid = int(open(ARCHIVO_PID).read().strip())
    except ValueError:
        return False
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    codigo = ctypes.c_ulong()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(codigo))
    ctypes.windll.kernel32.CloseHandle(h)
    return codigo.value == 259  # STILL_ACTIVE


def main():
    if ya_corriendo():
        log("El asistente ya está corriendo.")
        return
    with open(ARCHIVO_PID, "w") as f:
        f.write(str(os.getpid()))

    vision, base = mp.tasks.vision, mp.tasks.BaseOptions
    modo = vision.RunningMode.VIDEO
    detector_manos = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=base(model_asset_path=ruta_modelo("mano")), running_mode=modo, num_hands=2,
        min_hand_detection_confidence=0.6, min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.5))
    detector_cara = None
    if USAR_CARA:
        detector_cara = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=base(model_asset_path=ruta_modelo("cara")), running_mode=modo,
            num_faces=1, output_face_blendshapes=True))

    cam = None
    for _ in range(30):  # al iniciar sesión la cámara puede tardar en estar lista
        cam = cv2.VideoCapture(CAMARA, cv2.CAP_DSHOW)
        if cam.isOpened():
            break
        time.sleep(2)
    if not cam or not cam.isOpened():
        log("No se pudo abrir la cámara.")
        return

    asis = Asistente()
    asis.decir("Asistente de gestos ACTIVO", 3)
    cara_activa, inicio = USAR_CARA, time.time()
    log("Iniciado", "(segundo plano)" if FONDO else "")

    try:
        while True:
            ok, frame = cam.read()
            if not ok:
                time.sleep(0.5)
                continue
            frame = cv2.flip(frame, 1)
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            ts = int((time.time() - inicio) * 1000)

            manos = detector_manos.detect_for_video(img, ts).hand_landmarks
            cara_g = None
            if detector_cara and cara_activa and asis.modo is None:
                r = detector_cara.detect_for_video(img, ts)
                if r.face_blendshapes:
                    cara_g = gesto_cara(r.face_blendshapes[0])

            g = asis.procesar(manos, cara_g, time.time())
            asis.aviso.dibujar()

            if not FONDO:
                h, w = frame.shape[:2]
                for lm in manos:
                    for p in lm:
                        cv2.circle(frame, (int(p.x * w), int(p.y * h)), 3, (0, 255, 0), -1)
                estado = ("ACTIVO" if asis.activo else "EN PAUSA") + (f"  modo: {asis.modo}" if asis.modo else "")
                cv2.putText(frame, estado, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                            (0, 200, 0) if asis.activo else (0, 0, 255), 2)
                cv2.putText(frame, f"Mano: {g or '-'}  Cara: {cara_g or '-'}", (10, 60),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                cv2.imshow("Asistente de gestos (Q salir, P pausa, C cara)", frame)

            tecla = cv2.waitKey(1) & 0xFF
            if tecla == ord("q"):
                break
            if tecla == ord("p"):
                asis.activo = not asis.activo
            if tecla == ord("c"):
                cara_activa = not cara_activa
    finally:
        cam.release()
        cv2.destroyAllWindows()
        detector_manos.close()
        if detector_cara:
            detector_cara.close()
        if os.path.exists(ARCHIVO_PID):
            os.remove(ARCHIVO_PID)
        log("Detenido")


if __name__ == "__main__":
    if "--ventanas" in sys.argv:
        diagnostico()
    else:
        main()
