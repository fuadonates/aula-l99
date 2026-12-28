# Mini Numpad L99

[English](README.md) | **Español**

Convierte la pantalla táctil del teclado **AULA L99** en una botonera para Windows: capas de atajos que cambian según el programa, un aviso flotante con las teclas y un gemelo 3D para probar y editar todo.

[![Pruebas](https://github.com/fuadonates/aula-l99/actions/workflows/pruebas.yml/badge.svg?branch=main)](https://github.com/fuadonates/aula-l99/actions/workflows/pruebas.yml)
[![Licencia: GPL v2](https://img.shields.io/badge/licencia-GPL_v2-blue.svg)](LICENSE)
![Windows](https://img.shields.io/badge/plataforma-Windows-0078D6)
![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB)

![Gemelo 3D del teclado, con las teclas en uso y la lista de capas](docs/imagenes/gemelo.png)

> [!WARNING]
> Este proyecto incluye un conector que puede escribir en la pantalla del teclado. **Un envío cortado puede bloquear el panel** y no hay una forma comprobada de recuperarlo. Los envíos vienen desactivados y todavía no se han probado en el equipo del autor. La botonera no los necesita. Si los activas, es bajo tu responsabilidad.

## Qué hace

- **Capas de atajos.** Dos toques en el 0 abren un menú y un número elige la capa: Windows, Ventanas, IA, Multimedia, Reuniones, Git, Apps y más.
- **Capas por programa.** VS Code, REAPER, el navegador, YouTube, la terminal y otros tienen su propia capa.
- **Editor visual.** Cambia acciones, íconos y colores sin tocar archivos.
- **Música.** Metrónomo, entrenador de tempo y control de una pedalera NUX MG-50Li por USB.
- **Conector MCP.** Prepara textos, imágenes y GIF para la pantalla del teclado y muestra una vista previa. Por defecto solo simula.

Los atajos llegan como teclas de un numpad normal, así que funcionan por cable o Bluetooth.

## Pantallazos

**Aviso flotante.** Aparece sobre lo que estés haciendo y muestra qué hace cada tecla.

![Aviso con el menú, la capa IA y la capa NUX](docs/imagenes/aviso.png)

**Editor de capas.**

![Editor con la capa de REAPER abierta](docs/imagenes/editor.png)

<details>
<summary><b>Ver todas las capas</b></summary>

![Hoja con todas las capas y los toques que las abren](docs/imagenes/capas.png)

</details>

## Instalación

Necesitas Windows, [Python 3.11](https://www.python.org/downloads/) en el PATH y [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/), que ya viene con Windows 11.

```powershell
git clone https://github.com/fuadonates/aula-l99.git
cd aula-l99
.\Iniciar.cmd
```

La primera vez crea un entorno en `.venv` e instala las dependencias. Después se abre el gemelo 3D en simulación, así que puedes probarlo sin tener el teclado.

## Primeros pasos

1. Abre **Mini Numpad** en la pantalla del teclado y enciende Bloq Num.
2. Activa el interruptor de la app y acepta el aviso.
3. Toca el 0 dos veces y elige una capa.

Ten en cuenta:

- Mientras está activa, la app reserva los números de **todos** los teclados numéricos del PC. Un clic en su ícono, junto al reloj, la apaga.
- Se agrega al inicio de Windows la primera vez que se abre. Se quita con clic derecho en el ícono, **Iniciar con Windows**.
- El 7 y el 4 pueden encender el micrófono de Claude, si lo tienes configurado.

## Adáptalo a tu equipo

Los atajos que vienen son los del autor. Lo más probable es que quieras cambiar:

| Qué | Dónde |
| --- | --- |
| Teclas, íconos y colores de las capas | **Editar capas**, en el gemelo 3D |
| Carpeta de la capa Git y enlaces a GitHub | `carpeta` y `acciones`, en [capas.json](capas.json) |
| Rutas de programas y equipos | [perfiles.json](perfiles.json) |

Lo que cambias en el editor queda en `capas.propias.json`, fuera de Git, y una actualización no lo pisa.

## Estado

El autor lo usa en su PC. Parte de las funciones se probó solo en simulación, y la [guía completa](docs/GUIA.md) marca como **Pendiente** lo que falta comprobar en un equipo real. Los cambios de cada versión están en el [CHANGELOG](CHANGELOG.md).

## Envíos al teclado

El servidor MCP (`server.py`) y `datos.py` preparan los datos sin escribir. Un envío exige a la vez pedirlo en la llamada (`enviar=true` o `--enviar`) y activar una variable de entorno: `L99_RTC=1` para hora y datos, o `L99_FLASH=1` para imágenes. Lee antes [Antes de enviar](docs/GUIA.md#antes-de-enviar). El proyecto no instala firmware.

## Contribuir

Los reportes y mejoras son bienvenidos. Empieza por [CONTRIBUTING.md](CONTRIBUTING.md). Para un problema de seguridad, sigue [SECURITY.md](SECURITY.md).

## Créditos y licencia

Código bajo [GPL v2](LICENSE). El protocolo del teclado viene de [Aula_L99_Linux](https://github.com/gavindi/Aula_L99_Linux), de gavindi. Las fuentes, los íconos y las bibliotecas incluidas están en [AVISOS.md](AVISOS.md).

Proyecto personal, sin relación con AULA ni con las demás marcas que aparecen. Sus nombres y logos pertenecen a sus dueños.
