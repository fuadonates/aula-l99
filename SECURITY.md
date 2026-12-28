# Seguridad

Las correcciones salen solo para la versión más reciente de `main`.

## Reportar una vulnerabilidad

No abras un issue público. Usa **Report a vulnerability** en la pestaña [Security](https://github.com/fuadonates/aula-l99/security/advisories/new) del repositorio. Es un proyecto personal, sin plazo de respuesta garantizado.

## Qué hace la app en tu PC

- Registra los números del teclado numérico como atajos globales mientras está activa, y envía atajos a la ventana al frente. No guarda un historial de teclas.
- Guarda tus frases en `capas.propias.json`, sin cifrar. No las uses para claves.
- Se conecta a internet solo para el clima ([Open-Meteo](https://open-meteo.com/)), si eliges una ciudad en `Datos.cmd`, para instalar dependencias y cuando abres un enlace o una acción de Git.
- Los envíos a la pantalla del teclado vienen desactivados.
