# Cambios

Cada 10 PR fusionados sale una versión nueva: 1.0.1, 1.0.2 y así. La cuenta
parte después de la 1.0.0.

## Sin publicar

### Documentación

- El README está en inglés y en español.
- El desarrollo pasa a un repositorio privado. El público tiene solo `main`, y
  `publicar.py` le sube lo terminado en un commit.

### Mejoras

- Las pruebas corren solas en un Windows de GitHub con cada PR y cada cambio en
  `main`, sin teclado ni pedalera.

### Correcciones

- El conector acepta los archivos de `media` aunque Windows nombre la carpeta con su
  ruta corta. Antes los rechazaba.

## 1.0.4 (27-12-2026)

Reúne los PR 48 a 60. No cuentan el 51, el 58 y el 59, que son de documentación.
Pendiente: probarla en el PC antes de crear la etiqueta.

### Documentación

- El repositorio se prepara para ser público: README con pantallazos, guía completa
  en `docs/GUIA.md`, avisos de terceros, y guías para contribuir y reportar fallos
  de seguridad. El manual del fabricante deja de incluirse.

### Nuevo

- **Por app**, en el 2 de Más capas: reúne las capas de VS Code, REAPER, YouTube y
  las demás aplicaciones. Al elegir una, trae su ventana al frente y abre la capa.
  Si no está abierta, lo dice.

### Mejoras

- El gemelo 3D aprovecha el espacio bajo el teclado: muestra las teclas en uso en
  tamaño legible y todas las capas con el número que las abre. Un clic en una capa
  la muestra ahí y en el teclado 3D, sin abrirla en el numpad.
- **Teclas y capas** oculta o muestra esa parte del gemelo. Sin ella, el teclado 3D
  usa todo el alto. La app recuerda la elección.
- La vista Panel aprovecha todo el ancho y se acerca más. En ventanas angostas, el
  botón de más opciones ya no baja a otra línea.
- La ventana del gemelo se ajusta al alto de la pantalla al abrirse.
- Editar capas muestra una lista con el nombre de cada capa, agrupada por página
  del menú y con el número que la abre. Antes era una fila de íconos sin nombre.
  El teclado 3D ya no sale cortado y los colores quedan a la vista.
- La hoja con todas las capas va por grupos y dice qué toques abren cada una.
- En Entrenador, los compases y las metas se ven como números. En Práctica, la
  tecla Compás muestra el compás en uso. La capa YouTube usa su logo.
- Las pruebas no pueden teclear, abrir programas, sonar, usar la NUX ni cambiar
  Windows. Si una lo intenta, falla. Así se pueden correr con la app abierta.

### Correcciones

- Los botones Manual, Fotos y Vista previa dicen dónde va el archivo si no está en el PC.
  Antes mostraban "Algo falló".
- Cerrar o reiniciar la app ya no deja un error inofensivo en el registro.
- Si una ventana se cierra justo cuando la app la consulta, ya no aparece "Algo
  falló". El error se encontró al correr las pruebas en el Windows de Fuad.
- Práctica vuelve a sonar a tempo fijo. Si Entrenador recordaba una subida, el
  metrónomo de Práctica también subía solo y ahí no había tecla para evitarlo.
- Al recuperar tus cambios de capas, una rutina que depende de otra acción tuya
  ya no se descarta por el orden en que se guardaron.
- YouTube y las IA web se reconocen aunque el navegador muestre el nombre del
  perfil al final del título.
- Cerrar una carpeta justo al tocar el numpad ya no muestra "Algo falló".

## 1.0.3 (27-12-2026)

Reúne los PR 37 a 47, menos el 41, que se cerró sin fusionar. Pendiente: probarla
en el PC antes de crear la etiqueta.

### Correcciones

- Si un cambio propio de las capas deja de servir, se conservan los demás. Antes
  se dejaban de usar todos y el motivo solo se veía en la ventana mini (PR 47).
- Desconectar la NUX justo después de usarla ya no deja la capa NUX sin respuesta
  hasta reiniciar la app (PR 46).
- Si otro programa ocupa un número, el resto del Mini Numpad sigue funcionando y
  el aviso dice cuál es. Antes se apagaba completo (PR 42).
- La ventana de Revisar accesos ya no detiene el numpad. Si el PC se traba, los
  toques que esperaron más de 2 segundos se descartan (PR 38).

### Nuevo

- **Reiniciar**, en el menú del ícono, y un aviso cuando hay una versión nueva
  descargada (PR 44).

### Mejoras

- Editar capas tiene un buscador de acciones, que también dice en qué tecla está
  cada una (PR 45).
- Práctica y Entrenador recuerdan el tempo, el compás y la subida al volver a
  abrir la app (PR 43).
- Revisar accesos muestra la versión en uso, el estado y el último error (PR 40).
- El aviso dice cuándo la ventana al frente está abierta como administrador y
  Windows puede descartar el atajo (PR 39).
- El aviso dice cuándo se apaga Bloq Num, que deja sin efecto el Mini Numpad
  (PR 37).

## 1.0.2 (27-12-2026)

Reúne los PR 27 a 36. Pendiente: probarla en el PC antes de crear la etiqueta.

### Nuevo

- Con el metrónomo o el temporizador en marcha, el 1 de Más capas los detiene
  desde cualquier aplicación (PR 35).
- La hoja con todas las capas se abre desde el numpad, en el 3 de Más capas (PR 34).
- Capa Entrenador: el metrónomo sube solo de a 5 BPM, cada 2, 4 u 8 compases,
  hasta la meta elegida. En el 6 de Más capas (PR 33).
- Capa Sistema: salida de audio, Bluetooth, pantallas, notificaciones y grabación
  de pantalla, en el 5 de Más capas (PR 32).
- Capas YouTube, para estudiar con videos, y Carpetas, para el Explorador (PR 31).
- Una aplicación puede tener dos capas. VS Code suma Código y REAPER suma
  Edición, en el 4 de Más capas (PR 31).
- La capa IA trae Continuar, Validar e Iterar en el 1, 2 y 3. Escriben el pedido
  y lo envían solo si hay una IA al frente. Resumir, Corregir y Explicar siguen
  disponibles en el editor (PR 28).

### Mejoras

- El título de una capa de aplicación muestra cómo llegar a su segunda capa
  (PR 36).
- Un fallo se ve en el aviso y queda anotado en `preview/botonera.log`. Si la app
  no puede abrir, dice qué falta (PR 29).
- La rutina Programar abre solo VS Code (PR 28).
- El aviso se dibuja más rápido, y volver a un menú reciente no lo dibuja otra
  vez. Los atajos se atienden al llegar, sin consultar 55 veces por segundo (PR 27).

### Correcciones

- **Iniciar con Windows** aparecía marcado aunque estuviera desactivado en el
  Administrador de tareas. Ahora muestra el estado real, lo corrige al marcarlo
  y avisa el resultado (PR 30).
- Un programa sin instalar o con otra ruta fallaba sin avisar (PR 29).
- Un corte al cambiar de equipo ya no puede dañar `perfiles.json` (PR 29).

## 1.0.1 (27-12-2026)

Reúne los PR 17 a 26. Fuad confirmó ese día que funciona en su PC, sin detallar
cada función.

### Nuevo

- Los textos admiten `{fecha}` y `{hora}`. La capa Textos trae Fecha y Hora
  en el 1 y el 2 (PR 25).
- Una capa puede quedar fija hasta tocar el 0, por ejemplo la de REAPER para
  grabar. El editor también cambia cuánto tarda en cerrarse (PR 23).
- **Ver todas las capas**, en el ícono junto al reloj, abre una hoja para
  consultar o imprimir (PR 22).
- **Revisar accesos**, en el mismo menú, muestra qué programas y accesos
  encuentra la app (PR 21).
- Capa Práctica, con metrónomo y temporizador (PR 20).
- Capa Terminal, para Windows Terminal. Ninguna tecla ejecuta comandos (PR 18).
- Más capas abre el Hub Trabajo Compartido con el 8 (PR 18).
- En la capa NUX, el 2 vuelve al último preset usado (PR 18).

### Mejoras

- **Aviso grande**, en el ícono junto al reloj, agranda el aviso un 30 % (PR 26).
- El editor de capas suma **Deshacer** y una copia diaria de tus cambios (PR 24).
- El aviso sale en el monitor donde está la ventana en uso, no solo en el
  principal (PR 19).
- El aviso muestra el motivo si la NUX no responde (PR 18).
- El menú muestra nombres legibles de los programas, como Bloc de notas (PR 18).
- El 7 del menú ya no queda vacío: vuelve a la última aplicación con capa, o
  muestra el nombre del programa al frente (PR 17).

## 1.0.0 (27-12-2026)

Reúne los PR 1 a 15 sobre el gemelo 3D, los atajos físicos, la voz y el conector
del panel que ya existían. Fuad confirmó la prueba en su PC, sin detallar cada
tecla. Lo que falta comprobar está marcado como pendiente en la [guía](docs/GUIA.md).

### Nuevo

- Capas de atajos con dos toques en el 0, un aviso flotante y un menú con
  números. Otros dos toques dentro del menú abren la segunda página (PR 2, 8 y 12).
- Capas para la aplicación al frente: VS Code, REAPER, Navegador, Claude y
  Antigravity (PR 2, 7, 11 y 12).
- Capas Windows, Ventanas, IA, Multimedia, Reuniones, Git, Apps y Textos
  (PR 2, 8, 9 y 12).
- Capa NUX para la MG-50Li por USB MIDI: escenas, presets, bancos, afinador y
  nombre del preset (PR 5 y 11).
- Rutinas Tocar guitarra y Programar, que abren varias aplicaciones con una
  tecla (PR 11).
- Editor visual de capas en el gemelo 3D. Los cambios quedan en
  `capas.propias.json`, fuera de Git (PR 2 y 11).
- Ícono junto al reloj e inicio con Windows, siempre activado y en segundo plano
  (PR 7 y 8).
- Ventana con los datos en vivo del PC: hora, CPU, GPU y clima. Solo simula, por
  cable o por el receptor 2.4G. No se ha enviado nada al teclado (PR 1 y 4).

### Mejoras

- La aplicación se llama Mini Numpad L99 en Windows, con ejecutable e ícono
  propios, en vez de Python (PR 11).
- Diseño Teclas L99 en el aviso, la ventana mini, el gemelo 3D y el editor (PR 14).
- Íconos por tecla, logos de cada herramienta y una barra con el tiempo que le
  queda al aviso (PR 9).
- `Iniciar.cmd` reemplaza la copia abierta cuando hay una versión más nueva (PR 10).
- El menú sigue a la ventana al frente y dice qué programa no tiene capa (PR 15).

### Correcciones

- El aviso se ve nítido en monitores con escala (PR 14).
- El 8 de la Capa Windows abre el Explorador. Antes enviaba Win + V, que una
  directiva de Windows bloquea en el PC (PR 3).
- Las flechas, Inicio y las teclas Windows ya no se confunden con las del numpad (PR 2).
- La primera lectura de CPU ya no sale errónea (PR 4).
