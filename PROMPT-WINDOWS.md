# Tarea
Continuá el proyecto AULA L99 en esta carpeta de Windows con PowerShell y Python 3.11.
Priorizá que el Mini Numpad funcione de forma confiable y que se pueda probar el panel sin sobrescribir contenido por accidente.
Conservá el simulador, los perfiles, el servidor MCP y los cambios locales de Fuad.

# Punto de partida
Leé docs/GUIA.md, PROMPT.md, perfiles.json, botonera.py, server.py y pruebas.py.
Consultá el manual y las fotos de docs, si están en tu copia, para identificar los controles de esta unidad.
Usá https://github.com/gavindi/Aula_L99_Linux como referencia de protocolo.
Compará panel_protocol.py y rtc_protocol.py con la revisión citada en docs/GUIA.md antes de proponer cambios. Conservá la atribución y la licencia GPL v2.

# Diagnóstico sin escrituras
1. Ejecutá `.\.venv\Scripts\python.exe pruebas.py` y registrá el resultado inicial.
2. Consultá `estado` mediante un cliente MCP por stdio con server.py. Mantené L99_RTC y L99_FLASH deshabilitadas.
3. Identificá por separado el teclado HID (USB 0C45:800A, interfaz 3) y el panel serie (EEEF:268A). Detectá el COM actual. No asumas que sigue siendo COM5.
4. Si falta un dispositivo, distinguí entre ausencia, permisos y puerto ocupado cuando haya evidencia. Continuá con las pruebas que puedas ejecutar sin hardware.

# Mini Numpad
Probá en simulación Vivobook y Escritorio, los modos Trabajo y Música y el cambio automático al entrar y salir de REAPER.
Coordiná con Fuad una prueba física breve con Bloq Num activo. Avisá que el modo real puede reservar las teclas de otros numpads.
Verificá qué recibe Windows al pulsar 7 y 4 por primera y segunda vez, incluso si Mayús cambia el código recibido.
Comprobá la liberación de Ctrl derecho y Mayús derecha al repetir el toque, desactivar, cerrar y vencer el límite de 45 segundos.
Probá 8 y 9 sin enviar mensajes. Registrá qué aplicación se abre y cualquier conflicto con Windows.
Al terminar, soltá los modificadores y volvé a simulación.

# Panel y reloj
Prepará por separado hora, estadísticas, texto, imagen y GIF con enviar=false. Verificá que hora y estadísticas usen HID y que el contenido gráfico use el puerto serie.
Mostrá las vistas previas de 320 x 480 e indicá qué destino se reemplazaría y si existe una copia recuperable.
Antes de cualquier escritura al dispositivo, pedí autorización específica para esa operación. Habilitá solo la variable correspondiente durante la prueba autorizada.
No cambies firmware, arranque de Windows ni configuración de clientes MCP.

# Criterios de aceptación
Corregí los fallos reproducibles con cambios acotados y agregá pruebas de regresión. Repetí pruebas.py y compará con el resultado inicial.
Actualizá docs/GUIA.md con los resultados y los pasos para repetir las pruebas. Separá simulación, USB, receptor de 2,4 GHz y Bluetooth. Marcá como pendiente lo que no se haya comprobado.
Entregá en español un resumen de cambios, pruebas, limitaciones y el próximo paso concreto. Si necesitás una pulsación física, indicá una sola acción por vez y qué resultado esperás observar.
