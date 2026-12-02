# Asistente de gestos

Maneja Windows con gestos de la mano y de la cara usando la cámara (MediaPipe + OpenCV + PyAutoGUI).

## Cómo usarlo
1. Requiere Python 3.11 o 3.12 y Git.
2. Doble clic en `iniciar.bat`. Cada vez que arranca busca la última versión en GitHub, instala lo que falte y abre la cámara.
3. En la ventana de la cámara: `Q` salir, `P` pausar, `C` activar o desactivar los gestos de cara.

## Gestos
| Gesto | Acción |
| --- | --- |
| Palma abierta | Ver todas las ventanas (Win+Tab) |
| Puño cerrado | Mostrar escritorio (Win+D) |
| 1 dedo | Pestaña siguiente |
| 2 dedos | Pestaña anterior |
| 3 dedos | Abrir Teams |
| 4 dedos (sin pulgar) | Abrir SQL Server Management Studio |
| Pulgar arriba | Ventana anterior (Alt+Tab) |
| Pulgar + meñique | Pausar / reanudar |
| Dos palmas abiertas | Abrir WhatsApp |
| Guiño con un ojo | Minimizar ventana |
| Guiño con el otro ojo | Recorte de pantalla |
| Boca bien abierta o lengua afuera | Cerrar pestaña (Ctrl+W) |

Para cambiar qué hace cada gesto, edita el diccionario `ACCIONES` en `gestos.py`.
