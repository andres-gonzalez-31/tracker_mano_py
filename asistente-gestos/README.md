# Asistente de gestos (v3)

Maneja Windows con gestos de la mano y de la cara usando la cámara (MediaPipe + OpenCV + PyAutoGUI).

## Archivos para usar
| Archivo | Para qué |
| --- | --- |
| `INICIO_AUTOMATICO_ACTIVAR.bat` | Lo deja arrancando solo, en segundo plano, cada vez que inicias sesión. Lo arranca de una vez. |
| `INICIO_AUTOMATICO_QUITAR.bat` | Quita el arranque automático y lo detiene. |
| `DETENER_ASISTENTE.bat` | Lo apaga (sin quitar el arranque automático). |
| `iniciar.bat` | Lo abre con la ventana de la cámara, para probar y ajustar. |

Cada vez que arranca busca la última versión en GitHub. Requiere Python 3.11/3.12 y Git.
En segundo plano escribe lo que hace en `asistente.log`.

## Gestos
| Gesto | Acción |
| --- | --- |
| Palma abierta | Vista de ventanas (Win+Tab); luego dobla un dedo para elegir: pulgar 1ª … meñique 5ª |
| Puño cerrado | Escritorio (Win+D); luego palma con un dedo doblado para traer esa ventana |
| 1 dedo | Claude |
| 2 dedos | WhatsApp |
| 3 dedos | Brave (si hay varias ventanas, menú para elegir doblando un dedo) |
| 4 dedos sin pulgar | Escritorio remoto |
| Pulgar arriba | Ventana anterior (Alt+Tab) |
| Pulgar + meñique | Pausa / reanuda |
| 6 dedos (dos manos) | Correo (Outlook) |
| 7 dedos (dos manos) | Explorador de archivos + MODO CARPETAS |
| 10 dedos (dos palmas) | SQL Server Management Studio |
| Guiño con un ojo / con el otro | Minimizar / recorte de pantalla |
| Boca bien abierta o lengua afuera | Cerrar pestaña |

**Modo carpetas:** 1 dedo bajar, 2 dedos subir, pulgar arriba abrir, "L" (pulgar + índice) carpeta anterior, 3 dedos cambiar de panel, puño salir.

Para cambiar programas o acciones edita `PROGRAMAS` y `accion_mano` en `gestos.py`.
