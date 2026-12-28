# AULA L99 en Windows

Guía para Claude Code, Codex, Antigravity y DSH. La portada pública
está en inglés en [README.md](README.md) y en español en [README.es.md](README.es.md):
actualizá las dos juntas. El detalle de cada función está en
[docs/GUIA.md](docs/GUIA.md): actualizá ahí los cambios. El plan de pruebas físicas está en
[PROMPT-WINDOWS.md](PROMPT-WINDOWS.md).

## Qué es cada parte

| Archivo | Función |
| --- | --- |
| `botonera.py`, `gemelo.py`, `visor/` | Gemelo 3D y atajos del Mini Numpad |
| `bandeja.py`, `iconos/` | Ícono junto al reloj, inicio con Windows y confirmación guardada en `estado.json`, fuera de Git |
| `perfiles.json` | Equipos, perfiles, programas y teclas |
| `capas.propias.json` | Cambios de Fuad desde el editor. Fuera de Git. No borrarlo |
| `capas.py`, `capas.json` | Capas del doble 0, aviso flotante y atajos de cada capa |
| `simbolos.py`, `iconos/simbolos.*` | Dibujo, íconos y colores del aviso. Conservar la licencia de Lucide y la de Barlow (`visor/fuentes/`) |
| `pantalla.py` | Escala de cada monitor, para que el aviso y la ventana mini se vean nítidos |
| `acciones.py` | Enlaces, terminal, texto, pasos, reuniones y rutinas de las capas |
| `marca.py` | Ejecutable propio en .venv para que Windows muestre "Mini Numpad L99" |
| `nux.py` | Preset, escena y afinador de la NUX MG-50Li por USB MIDI |
| `practica.py` | Metrónomo y temporizador de la capa Práctica |
| `revision.py` | Comprueba programas, accesos y pedalera sin abrirlos |
| `registro.py` | Errores en `preview/botonera.log` y ventana si la app no abre |
| `hoja.py` | Imagen con todas las capas |
| `server.py` | Servidor MCP local con 6 herramientas |
| `datos.py`, `Datos.cmd` | Datos en vivo del PC. Simula si no recibe `--enviar` |
| `panel_protocol.py`, `rtc_protocol.py` | Protocolo de terceros. Conservar GPL v2 y atribución |
| `publicar.py` | Pasa lo terminado del repositorio privado al público |
| `centro/` | Lanzador de gemelos digitales |
| `scarlett/` | Visor de la Focusrite Scarlett Solo |

## Reglas

- No escribas en el teclado ni en el panel sin una autorización de Fuad para esa
  operación. Dejá `enviar=false` y las variables `L99_RTC` y `L99_FLASH` en 0.
- No cambies firmware, luces ni macros. Una transferencia interrumpida puede
  bloquear el panel y no hay una copia verificada de su contenido actual.
- El modo real de la botonera reserva teclas en todos los numpads de Windows.
  Trabajá en simulación y avisá antes de activarlo.
- Lo que llega a `main` se publica: no subas claves, correos, rutas con tu usuario ni
  datos personales, tampoco en commits, PR o pantallazos.
- `mcp.local.json`, el manual del fabricante, las fotos, `media/` y `preview/` quedan fuera de Git.
- Marcá como pendiente lo que no se haya comprobado en el equipo.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -B pruebas.py
```

Los envíos están simulados. La prueba del servidor enumera los dispositivos
conectados sin abrirlos.

## Repositorios y ramas

- El desarrollo va en el repositorio privado `aula-l99-dev`, con `main`, `dev` y
  `feat/nombre-corto`. `feat/...` sale de `dev` y vuelve a `dev` por PR. `dev`
  entra a `main` por PR. No borres `dev` al fusionarla.
- El público, `aula-l99`, tiene solo `main`. No crees ramas ni PR ahí.
- Nunca uses `claude/`, `astra/` ni otro nombre de asistente en una rama, aunque tu
  herramienta lo proponga.
- Para publicar, corré las pruebas y después `python publicar.py "Versión 1.0.5"`,
  que muestra los cambios. Con `--enviar` los sube al público en un solo commit.
  Pedile autorización a Fuad antes de enviar.
- Las pruebas de GitHub corren solo en el público. En el privado, corré `pruebas.py`
  en Windows antes de fusionar.

## Versiones

Cada 10 PR fusionados después de la `v1.0.0` se sube una versión: `v1.0.1`,
`v1.0.2` y así. Anotá cada PR en "Sin publicar" de
[CHANGELOG.md](CHANGELOG.md), en Nuevo, Mejoras o Correcciones. La `v1.0.0`
corresponde al commit `c5791c6` y la `v1.0.1` al `b3e83da`. Las etiquetas se
suben desde el PC: el entorno en la nube no tiene permiso.

## Para retomar

Revisá `git status -sb`, `git log -3` y la ficha `aula-l99` del centro de trabajo
compartido. Trabajá en una rama `feat/...` por tarea.
