# Mini Numpad L99

**English** | [Español](README.es.md)

Turns the touchscreen on the **AULA L99** keyboard into a shortcut deck for Windows: shortcut layers that change with the program you're using, a floating overlay that shows what each key does, and a 3D twin for trying and editing everything.

[![Tests](https://github.com/fuadonates/aula-l99/actions/workflows/pruebas.yml/badge.svg?branch=main)](https://github.com/fuadonates/aula-l99/actions/workflows/pruebas.yml)
[![License: GPL v2](https://img.shields.io/badge/license-GPL_v2-blue.svg)](LICENSE)
![Windows](https://img.shields.io/badge/platform-Windows-0078D6)
![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB)

![3D twin of the keyboard, with the keys in use and the list of layers](docs/imagenes/gemelo.png)

> [!NOTE]
> The app itself, its screenshots and the detailed guide are in Spanish. Where this page names a button, the Spanish label comes first.

> [!WARNING]
> This project includes a connector that can write to the keyboard's screen. **An interrupted transfer can brick the panel**, and there is no proven way to recover it. Transfers are off by default and have not yet been tested on the author's keyboard. The shortcut deck doesn't need them. If you turn them on, you do so at your own risk.

## What it does

- **Shortcut layers.** Double-tap 0 to open a menu, then tap a number to pick a layer: Windows, window management, AI, media, meetings, Git, apps and more.
- **Layers per program.** VS Code, REAPER, the browser, YouTube, the terminal and others each have their own layer.
- **Visual editor.** Change actions, icons and colors without editing files.
- **Music.** A metronome, a tempo trainer and control of a NUX MG-50Li pedalboard over USB.
- **MCP connector.** Prepares text, images and GIFs for the keyboard's screen and shows a preview. By default it only simulates.

The keyboard sends taps as ordinary numpad keys, so the shortcuts work over a cable or Bluetooth.

## Screenshots

**Floating overlay.** Appears on top of whatever you're doing and shows what each key does.

![Overlay with the menu, the AI layer and the NUX layer](docs/imagenes/aviso.png)

**Layer editor.**

![Editor with the REAPER layer open](docs/imagenes/editor.png)

<details>
<summary><b>See every layer</b></summary>

![Sheet with every layer and the taps that open it](docs/imagenes/capas.png)

</details>

## Installation

You need Windows, [Python 3.11](https://www.python.org/downloads/) on your PATH and [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/), which comes with Windows 11.

```powershell
git clone https://github.com/fuadonates/aula-l99.git
cd aula-l99
.\Iniciar.cmd
```

The first run creates an environment in `.venv` and installs the dependencies. The 3D twin then opens in simulation, so you can try it without the keyboard.

## Getting started

1. Open **Mini Numpad** on the keyboard's screen and turn Num Lock on.
2. Turn on the switch in the app and accept the prompt.
3. Double-tap 0 and pick a layer.

Keep in mind:

- While it's on, the app takes over the number keys of **every** numpad connected to the PC. Click its icon next to the clock to turn it off.
- It adds itself to Windows startup the first time it opens. To undo that, right-click the icon and uncheck **Iniciar con Windows** (Start with Windows).
- Keys 7 and 4 can turn on Claude's microphone, if you have that set up.

## Make it yours

The included shortcuts are the author's own. You will most likely want to change:

| What | Where |
| --- | --- |
| Layer keys, icons and colors | **Editar capas** (Edit layers), in the 3D twin |
| Folder for the Git layer and GitHub links | `carpeta` and `acciones`, in [capas.json](capas.json) |
| Program paths and computers | [perfiles.json](perfiles.json) |

Your changes in the editor are saved to `capas.propias.json`, outside Git, so an update won't overwrite them.

## Status

The author uses it on their own PC. Some features have only been tested in simulation, and the [full guide](docs/GUIA.md) (in Spanish) marks as **Pendiente** (pending) whatever still needs checking on real hardware. The [changelog](CHANGELOG.md), also in Spanish, lists what changed in each version.

## Sending data to the keyboard

The MCP server (`server.py`) and `datos.py` prepare data without writing it. A transfer requires both asking for it in the call (`enviar=true` or `--enviar`) and setting an environment variable: `L99_RTC=1` for the clock and live data, or `L99_FLASH=1` for images. First read [Antes de enviar](docs/GUIA.md#antes-de-enviar) (Before sending). The project does not install firmware.

## Contributing

Bug reports and improvements are welcome, in English or Spanish. Start with [CONTRIBUTING.md](CONTRIBUTING.md). For a security issue, follow [SECURITY.md](SECURITY.md).

## Credits and license

Code under [GPL v2](LICENSE). The keyboard protocol comes from [Aula_L99_Linux](https://github.com/gavindi/Aula_L99_Linux), by gavindi. The bundled fonts, icons and libraries are listed in [AVISOS.md](AVISOS.md).

This is a personal project, not affiliated with AULA or any other brand shown. Names and logos belong to their owners.
