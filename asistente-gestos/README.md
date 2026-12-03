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
| Palma abierta | Vista de ventanas (Win+Tab); luego muestra el número de la ventana |
| Puño cerrado | Escritorio (Win+D) + menú numerado; muestra el número para traer esa ventana |
| 1 dedo | Claude |
| 2 dedos | WhatsApp + MODO WHATSAPP (ver abajo) |
| 3 dedos | Brave + MODO BRAVE: muestra el número de la pestaña (9 = la última), puño sale |
| 4 dedos sin pulgar | Escritorio remoto |
| Pulgar arriba | Ventana anterior (Alt+Tab) |
| Pulgar + meñique | Pausa / reanuda |
| 6 dedos (dos manos) | Correo (Outlook) |
| 7 dedos (dos manos) | Explorador de archivos + MODO CARPETAS |
| 10 dedos (dos palmas) | SQL Server Management Studio |
| Guiño con un ojo / con el otro | Minimizar / recorte de pantalla |
| Boca bien abierta o lengua afuera | Cerrar pestaña |

**Modo carpetas (7 dedos):**
1. Sale un menú; muestra el número del lugar: 1 Inicio, 2 Galería, 3 OneDrive, 4 Escritorio, 5 Descargas, 6 Documentos, 7 Imágenes, 8 Música, 9 Vídeos, 10 Este equipo.
2. Dentro de la carpeta: 1 dedo bajar, 2 dedos subir, pulgar arriba abrir, "L" (pulgar + índice) o 4 dedos carpeta anterior, 3 dedos o palma abierta volver al menú de lugares, puño salir.

**Modo WhatsApp (2 dedos):** 1 dedo chat siguiente, 2 dedos chat anterior (si los sostienes, siguen pasando), pulgar arriba abrir el chat para escribir (los gestos se apagan), pulgar abajo volver a elegir chat, puño salir.

En los modos, el aviso muestra la línea **"Veo: …"** con el gesto que el asistente está leyendo.

Si un programa ya está abierto, el asistente trae esa ventana en vez de abrir otra. `VER_VENTANAS.bat` muestra cada ventana con su programa.

Para cambiar programas, lugares o acciones edita `PROGRAMAS`, `LUGARES` y `accion_mano` en `gestos.py`.
