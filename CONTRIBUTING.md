# Contribuir

Gracias por el interés. Es un proyecto personal, así que las respuestas pueden tardar.

## Reportar un problema

Abre un issue con la plantilla. Ayuda mucho el texto de **Revisar accesos** (clic derecho en el ícono junto al reloj, y Ctrl + C para copiarlo). Antes de pegarlo, quita rutas o datos personales.

## Proponer un cambio

1. Para algo grande, abre primero un issue y lo conversamos.
2. Haz un fork, trabaja un solo tema por rama y abre el PR hacia `main`.
3. Corre las pruebas en Windows:

   ```powershell
   .\.venv\Scripts\python.exe -B pruebas.py
   ```

   Los envíos están simulados y ninguna prueba teclea ni abre programas. No hace falta tener el teclado.
4. Anota el cambio en "Sin publicar" de [CHANGELOG.md](CHANGELOG.md) y actualiza [docs/GUIA.md](docs/GUIA.md).
5. Marca como pendiente lo que no hayas probado en un equipo real.

## Cómo llegan los cambios

Este repositorio solo tiene la rama `main`, con lo terminado. El desarrollo se hace en un repositorio privado y llega aquí en un commit por publicación. Si tu PR se acepta, el cambio se incorpora allá, se publica con la siguiente versión y el PR se cierra con una nota.

## Reglas

- Los envíos al teclado se quedan desactivados por defecto. Un envío cortado puede bloquear el panel.
- No se aceptan cambios de firmware.
- No subas claves, fotos, manuales del fabricante ni rutas personales.
- `panel_protocol.py` y `rtc_protocol.py` son de terceros: conserva su atribución.

Al contribuir aceptas que tu aporte se publique bajo [GPL v2](LICENSE).
