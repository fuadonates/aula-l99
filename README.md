# AULA L99 para Windows

Abrí [Iniciar.cmd](Iniciar.cmd). La primera vez arranca en el gemelo Three.js en simulación. Después de activar una vez el Mini Numpad, arranca activo y en segundo plano. Elegí Vivobook o Escritorio. El equipo queda guardado en [perfiles.json](perfiles.json). El modo Auto sigue la ventana activa, con Música en REAPER y Trabajo en las demás aplicaciones.

## Gemelo 3D para Windows

- Arrastrá para rotar y usá la rueda para acercar. **3D** restablece el encuadre. **Superior** muestra la distribución. **Panel** acerca el Mini Numpad virtual. Los clics son de prueba. El 0 cambia el perfil.
- Bajo el teclado se ven las teclas en uso y todas las capas con el número que las abre. Un clic en una capa la muestra ahí y en el teclado 3D, sin abrirla en el numpad. **Volver**, o un toque real, muestra otra vez lo que está en uso. El botón **Teclas y capas** oculta esa parte para agrandar el teclado, y la app recuerda la elección. **Pendiente**: probar en el PC esa memoria y el tamaño inicial de la ventana, que se ajusta al alto de la pantalla.
- **Probar teclas** desactiva los atajos y muestra códigos VK en la ventana enfocada. Las teclas comunes se iluminan mientras el visor tiene foco. Pueden proceder de cualquier teclado de Windows. No se guarda un historial.
- **Activar Mini Numpad** pide confirmación. En modo activo, las pulsaciones registradas por Windows se reflejan también con el visor en segundo plano. El 7 intenta mantener Ctrl derecho y Mayús derecha. El 9 abre el chat rápido. La indicación de teclas pulsadas no confirma que Claude esté escuchando.
- **•••** abre el manual, las fotos, la carpeta de vistas previas o el modo mini. Volvé al gemelo con **Vista 3D**. Cerrar cualquiera de las dos ventanas deja la app junto al reloj. Para arrancar directamente en modo mini usá `.\.venv\Scripts\pythonw.exe botonera.py --mini`.
- Se usa WebView2 con pywebview y Three.js r180 incluido en [visor/vendor](visor/vendor/LICENSE). El servidor del visor usa un puerto local temporal y es independiente del servidor MCP. La escena aproxima la unidad fotografiada. El panel y la iluminación son virtuales. No se lee el contenido físico ni se escriben ajustes al operar la escena.

## Atajos físicos

Abrí **Mini Numpad** en la pantalla del teclado, activá Bloq Num y pulsá **Activar Mini Numpad** en Windows. Los clics con el mouse siguen siendo de prueba. Podés cerrar la ventana: la app sigue en la bandeja y los atajos quedan activos.

| Num | Acción inicial |
| --- | --- |
| 7 | Mantiene Ctrl derecho y Mayús derecha para voz de Claude |
| 8 | Alt + Espacio para ChatGPT |
| 9 | Ctrl + Alt + Espacio para chat rápido de Claude |
| 4 | Mantiene Ctrl derecho para dictar |
| 5 / 6 | Reproducir o pausar / siguiente |
| 1 | VS Code en Vivobook, REAPER en Escritorio |
| 2 | Calculadora en Trabajo, pista anterior en Música |
| 3 | Explorador en Trabajo, REAPER en Música |
| 0 | Alternar Trabajo y Música. Elegí Auto para volver al cambio por ventana |
| 0 dos veces | Abrir el menú de capas |

### Bandeja e inicio con Windows

El doble 0 necesita la app abierta y el Mini Numpad activado. La app queda en la bandeja, junto al reloj. El ícono es verde si está activado y gris si está apagado. Windows puede guardarlo en la flecha de íconos ocultos. Arrastralo a la barra para verlo siempre.

- **Clic:** apaga o activa el Mini Numpad. Mientras está activado, los numpads no escriben números.
- **Clic derecho:** abre el gemelo 3D o el modo mini, muestra todas las capas, revisa los accesos, cambia **Iniciar con Windows** y permite **Salir**.
- Si algo falla, el aviso muestra el motivo y el detalle queda en `preview/botonera.log`, solo en este PC. Si la app no puede abrir, una ventana dice qué falta.
- **Aviso grande**, en ese menú, agranda el aviso un 30 % y lo recuerda. No pasa de dos tercios del alto del monitor. **Pendiente**: verlo en el PC.
- **Ver todas las capas**, en ese menú, abre una imagen con todas, tal como están, con tus cambios incluidos. Sirve para consultar o imprimir. Se guarda en `preview/capas.png`, fuera de Git.
- **Revisar accesos**, en el mismo menú, dice qué programas, accesos directos, carpeta y pedalera encuentra la app, sin abrir nada (`revision.py`). Al final muestra la versión en uso, si está activo y el último error, para saber qué pasó cuando algo no funciona. El aviso se copia con Ctrl + C. **Pendiente**: probarlo en el PC.
- La primera vez que se abre, la app se agrega al inicio de Windows del usuario actual. Arranca sin ventana.
- Siempre arranca con el Mini Numpad activado y sin ventana, aunque lo hayas apagado antes de salir. La primera vez hay que aceptar el aviso del micrófono. Esa aceptación se guarda en `estado.json`.
- Windows no deja enviar atajos a un programa abierto como administrador, por ejemplo PowerShell. La app lo avisa. La solución es abrir ese programa sin esos permisos. **Pendiente**: comprobar el aviso en el PC.
- Bloq Num tiene que estar encendido. Si está apagado al arrancar o se apaga con la app activa, la app avisa. **Pendiente**: comprobar el segundo caso en el PC.
- Si un `git pull` deja archivos más nuevos que la copia abierta, la app avisa. **Reiniciar**, en el menú del ícono, pasa a la versión nueva sin abrir `Iniciar.cmd`. **Pendiente**: probarlo en el PC.
- Después de un `git pull`, `Iniciar.cmd` cierra la copia abierta, suelta sus teclas y arranca la versión nueva. También reinicia si cambió capas.json. **Pendiente**: comprobarlo en Windows.
- Si no hay cambios, abrir la app cuando ya está en marcha muestra el gemelo 3D. `botonera.py --gemelo` lo abre desde el arranque.

- La app aparece como **Mini Numpad L99**. Windows toma ese nombre del ejecutable, así que `marca.py` copia el `pythonw.exe` instalado como `.venv\Scripts\MiniNumpadL99.exe` y le cambia la ficha y el ícono. Queda fuera de Git y no descarga nada. La copia pierde la firma digital de Python: si el antivirus la bloquea, la app sigue con `pythonw.exe` y el nombre anterior.
- La marca de **Iniciar con Windows** muestra el estado real, también si se desactivó en el Administrador de tareas. Volver a marcarla la activa otra vez. **Revisar accesos** también lo muestra. **Pendiente**: probarlo en el PC.
- La entrada de inicio con Windows pasa sola al nombre nuevo y conserva si estaba activada.

**Prueba del nombre, 27 de diciembre de 2026**. Con Python para Windows bajo Wine funcionaron la copia, el arranque de la app con ella y el cambio de la entrada de inicio. **Pendiente** en el PC: el nombre en la bandeja y los avisos, el gemelo 3D con el ejecutable nuevo y el inicio automático.

### Capas

Tocá dos veces el 0 para ver el menú y un número para elegir la capa. Las demás teclas cambian de función. Dentro de una capa el 0 vuelve al menú, y en el menú cierra. Dos toques del 0 en el menú abren **Más capas**, la segunda página, con Textos en el 7, el Hub Trabajo Compartido en el 8, Práctica en el 9 y la hoja con todas las capas en el 3. Con el metrónomo o el temporizador en marcha, el 1 los detiene. El 2 abre **Por app**: las capas de VS Code, Terminal, REAPER, YouTube, Antigravity, el navegador y las carpetas, aunque estés en otra ventana. Al elegir una, la app trae esa ventana al frente y abre su capa. Si no hay una ventana abierta, avisa y no la abre. YouTube necesita el video en la pestaña a la vista. La capa Claude sigue en el 7 del menú. **Pendiente**: probarlo en el PC. El 4 abre la segunda capa de la aplicación al frente, si tiene: Código en VS Code, Edición en REAPER y Navegador en YouTube.

| Num | Capa |
| --- | --- |
| 7 | La de la aplicación al frente: VS Code, REAPER, Navegador, YouTube, Carpetas, Claude, Antigravity o Terminal. Cambia si pasás a otra ventana con el menú abierto. En una aplicación sin capa muestra **Ir a** y la última que sí tenía: al tocarlo trae esa ventana al frente y abre su capa. Si no hay ninguna abierta, muestra el nombre del programa al frente. Los nombres legibles están en `PROGRAMS`, en `capas.py` |
| 8 / 9 | Windows / Ventanas |
| 4 / 5 / 6 | IA / Multimedia / Reuniones |
| 1 / 2 | Git / NUX |
| 3 | Apps |

El orden está en las secciones `menu` y `menu2` de [capas.json](capas.json). Además de capas admiten un acceso directo o un enlace de la sección `acciones`, como `Hub`, que abre el acceso **Hub Trabajo Compartido** del escritorio o del menú Inicio y también arranca su servidor (**pendiente** de probar en el PC). Una capa nueva sin número asignado toma la primera tecla libre de las dos páginas.

| Num | VS Code | REAPER | Navegador (Chrome, Edge y Brave) | Windows |
| --- | --- | --- | --- | --- |
| 7 | Paleta | Grabar | Pestaña anterior | Recorte |
| 8 | Ir a archivo | Reproducir o detener | Nueva pestaña | Explorador de archivos |
| 9 | Buscar en todo | Marcador | Pestaña siguiente | Vista de tareas |
| 4 | Volver | Ir al inicio | Volver | Escritorio anterior |
| 5 | Depurar | Repetición | Recargar | Mostrar escritorio |
| 6 | Definición | Dividir | Avanzar | Escritorio siguiente |
| 1 | Guardar | Deshacer | Reabrir pestaña | Bajar volumen |
| 2 | Barra lateral | Rehacer | Buscar | Silenciar |
| 3 | Panel | Guardar | Barra de dirección | Subir volumen |

| Num | YouTube | Código (VS Code) | Edición (REAPER) | Carpetas (Explorador) |
| --- | --- | --- | --- | --- |
| 7 | Más lento | Error anterior | Nueva pista | Subir nivel |
| 8 | Pausar | Renombrar símbolo | Otra toma | Nueva carpeta |
| 9 | Más rápido | Error siguiente | Cruzar elementos | Nueva pestaña |
| 4 | Atrás 10 s | Comentar | Zoom a la selección | Volver |
| 5 | Desde el inicio | Arreglo rápido | Ver todo el proyecto | Vista previa |
| 6 | Adelante 10 s | Descomentar | Crear región | Avanzar |
| 1 | Subtítulos | Referencias | Mezclador | Renombrar |
| 2 | Pantalla completa | Dar formato | Quitar selección | Copiar ruta |
| 3 | Capítulo siguiente | Panel de Git | Exportar (abre la ventana) | Propiedades |

- Si la aplicación tiene dos capas, el título de cada una muestra a la derecha los toques que llevan a la otra, por ejemplo `000 4 · Código`.
- **YouTube** aparece con una pestaña de YouTube al frente en Chrome, Edge o Brave, reconocida por su título. Usa los [atajos de YouTube](https://support.google.com/youtube/answer/7631406), que son letras sueltas: hacé clic en el video antes. Si el cursor está en el buscador o en un comentario, las letras se escriben ahí.
- **Carpetas** aparece solo con una ventana del Explorador, no con el escritorio ni la barra de tareas.
- **Código** usa los [atajos de VS Code](https://code.visualstudio.com/docs/reference/default-keybindings). No hay una tecla para subir cambios: VS Code no trae un atajo y buscarlo en la paleta podría elegir otra orden.
- **Edición** usa los atajos de la [guía rápida de REAPER](https://www.reaper.fm/guides/REAPER%20Quick%20Start.pdf).
- En `capas.json`, la `app` de una capa admite `#youtube` y `#carpeta` además de nombres de programas.
- **Pendiente**: probar las cuatro en el PC.

Capa **Sistema**, en el 5 de Más capas:

| 7 / 8 / 9 | 4 / 5 / 6 | 1 / 2 / 3 |
| --- | --- | --- |
| Ajustes rápidos / Salida de audio / Bluetooth | Proyectar / Notificaciones / Grabar un área de la pantalla | Emojis / Copiar texto de una imagen / Configuración |

Son [atajos de Windows 11](https://support.microsoft.com/en-us/help/12445/windows-keyboard-shortcuts.). Salida de audio sirve para pasar de la Focusrite a otro equipo. Cada tecla solo abre el panel: la elección se hace ahí. **Pendiente**: probarla en el PC.

Capa **Claude**, con su app de escritorio al frente:

| 7 / 8 / 9 | 4 / 5 / 6 | 1 / 2 / 3 |
| --- | --- | --- |
| Sesión anterior / Nuevo chat / Sesión siguiente | Dictado de Windows / Buscar chat / Enviar | Modelo / Detener / Pegar y enviar |

Capa **Antigravity**, con su app al frente:

| 7 / 8 / 9 | 4 / 5 / 6 | 1 / 2 / 3 |
| --- | --- | --- |
| Conversación anterior / Nuevo chat / Conversación siguiente | Hablar / Buscar chat / Enviar | Terminal / Panel lateral / Ir a archivo |

Son los atajos de la [app Antigravity](https://antigravity.google/docs/cheatsheet/). El editor Antigravity IDE es otro programa y usa los suyos. Aceptar paso y Rechazar paso se pueden asignar desde **Editar capas**: responden a lo que el agente pide permiso para hacer. **Pendiente**: confirmar en Windows que el proceso se llama `antigravity.exe` y probar sus teclas.

Capa **Terminal**, con Windows Terminal al frente:

| 7 / 8 / 9 | 4 / 5 / 6 | 1 / 2 / 3 |
| --- | --- | --- |
| Pestaña anterior / Abrir pestaña / Pestaña siguiente | Comando previo / Buscar texto / Dividir panel | Copiar / Paleta / Pegar |

Son los [atajos de fábrica de Windows Terminal](https://github.com/microsoft/terminal/blob/main/src/cascadia/TerminalSettingsModel/defaults.json). Ninguna tecla ejecuta un comando: Comando previo solo lo escribe y falta pulsar Enter. Al pegar varias líneas, Windows Terminal pide confirmar si conserva su configuración de fábrica. Una terminal abierta como administrador no recibe los atajos, porque la app no tiene ese permiso. **Pendiente**: probarla en el PC.

En la capa Claude, los atajos de sesión, chat nuevo, modelo y detener son los de [Claude Code en el escritorio](https://code.claude.com/docs/en/desktop). Buscar chat (Ctrl + K) no figura en la documentación oficial. Las capturas de Fuad del 27 de diciembre de 2026 muestran que la capa aparece y abre. **Pendiente**: probar cada tecla.

- La capa se cierra al usar una tecla o sola: a los 6 segundos, 10 en Ventanas, Multimedia y Claude, 20 en IA, Reuniones y NUX. Volumen, deshacer, pestañas y otras acciones de la lista `repetir` la dejan abierta.
- Una capa puede quedar **fija**: en **Editar capas**, elegí la capa, **Toda la capa** y **Queda fija hasta tocar el 0**. El aviso se achica a una barra y muestra lo último que tocaste. Si es de una aplicación, suelta las teclas al pasar a otra y sigue al volver. Mientras está fija, los números hacen lo de la capa y no los atajos directos. Ahí mismo se cambia el tiempo de cierre. **Pendiente**: probarlo en el PC.
- Las capas de una aplicación solo envían con esa aplicación al frente. Si cambió, se cierran sin enviar. **Ir a** abre la capa cuando la ventana ya está al frente; si Windows no la trae en 1 segundo, avisa y no envía nada. Las capturas de Fuad del 27 de diciembre de 2026 muestran **Ir a Claude** y el nombre del programa en el 7. **Pendiente**: confirmar que trae la ventana.
- Un aviso opaco en la esquina de la pantalla muestra la capa y sus teclas con íconos, o el tiempo restante de la voz. La barra de color indica cuánto falta para que se cierre. No recibe foco ni clics.
- El diseño usa los colores del L99: base arena, teclas crema, y tecla 0 y pantalla oscuras. El logo del Hub sale de su propio repositorio. La letra es [Barlow Semi Condensed](https://github.com/jpt/barlow), con licencia OFL, en `visor/fuentes/`. En la capa NUX queda marcada la escena en uso.
- El aviso sale en el monitor de la ventana al frente y se dibuja a su escala real (`pantalla.py`), así no se ve borroso al 125 % o 150 %. Si cambia la escala o el monitor, se vuelve a dibujar. La ventana mini se ajusta al pasar a un monitor con otra escala. **Pendiente**: probarlo en el PC con los dos monitores. Con Python para Windows bajo Wine se comprobaron el tamaño y la posición al 100 % y 150 %, con un solo monitor.
- Cada capa tiene su color. Los íconos y colores están en `simbolos.py`, que los oscurece para que se lean sobre las teclas crema. Un atajo propio usa un teclado como ícono. La fuente `iconos/simbolos.ttf` es un recorte de [Lucide](https://lucide.dev), con licencia ISC y MIT.
- Las herramientas usan sus logos, en `iconos/logos/`. Claude, ChatGPT, Codex, Antigravity, DeepSeek y GitHub salen de [LobeHub Icons](https://github.com/lobehub/lobe-icons) 1.107.0 (MIT), VS Code de [Devicon](https://github.com/devicons/devicon) (MIT), PowerShell de [su repositorio](https://github.com/PowerShell/PowerShell) (MIT), YouTube de [Simple Icons](https://github.com/simple-icons/simple-icons) (CC0) y REAPER del tema [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) (GPL v3). Son marcas de sus dueños.
- **Editar capas**, en el gemelo 3D, abre el editor debajo del teclado, que muestra cada cambio en su pantalla simulada. Las capas se eligen en la lista de la izquierda, agrupadas por página del menú y con el número que las abre, y las teclas también con un clic en esa pantalla. Las teclas se ven como en el aviso. Al elegir una se cambia su acción, su ícono y su color. También ordena el menú, cambia el aspecto de una capa entera, edita los pasos de una rutina y las frases, crea atajos y restaura lo original.
- Esos cambios se guardan al momento en `capas.propias.json`, fuera de Git, y se suman a [capas.json](capas.json). Así un `git pull` no los pisa ni choca con ellos. Si una versión nueva ya no trae algo que usabas, se conserva el resto, la app avisa y el archivo anterior queda en `capas.propias.con-error.json`. **Deshacer** revierte los cambios hechos desde que se abrió la app, uno por uno. Además, antes del primer cambio de cada día se guarda una copia en `capas.propias.AAAA-MM-DD.json`, con las 7 últimas. No tocan perfiles.json. Si el archivo tiene un error, se usan las capas originales y el editor no guarda encima. **Pendiente**: probar el editor nuevo en Windows. Las acciones que se mantienen, como la voz, no se pueden asignar a una capa.
- El 0 simple conserva su función y responde unos 0,4 segundos después, porque espera el segundo toque. Se ajusta con `doble_ms`. Las demás teclas no tienen espera.
- Los atajos suponen la configuración de fábrica de cada programa.

### IA, Ventanas, Multimedia, Reuniones y Git

| Num | IA | Ventanas | Multimedia | Reuniones | Git |
| --- | --- | --- | --- | --- | --- |
| 7 | Claude rápido | Escritorio anterior | Retroceder | Micrófono | Estado |
| 8 | ChatGPT | Maximizar | Subir volumen | Cámara | Actualizar (`git pull --ff-only`) |
| 9 | Claude web | Escritorio siguiente | Adelantar | Compartir pantalla | Historial |
| 4 | Dictado de Windows | A la izquierda | Anterior | Levantar la mano | Diferencias |
| 5 | Pegar y enviar | Ventana previa | Pausa | Chat | PowerShell |
| 6 | Enviar | A la derecha | Siguiente | Libre | Ramas |
| 1 | Continuar | Al monitor izquierdo | Silenciar | Bajar volumen | VS Code |
| 2 | Validar | Achicar | Bajar volumen | Silenciar | GitHub |
| 3 | Iterar | Al monitor derecho | Libre | Subir volumen | Pull requests |

- **IA**: Continuar, Validar e Iterar escriben un pedido completo y lo envían con Enter. Solo funcionan con Claude, ChatGPT, Codex o Antigravity al frente, o con la web de una IA en Chrome, Edge o Brave, que se reconoce por el título de la pestaña. En otra ventana no escriben nada y el aviso lo dice. Eso incluye VS Code y la terminal, donde no se sabe si el cursor está en un chat. El texto va donde esté el cursor: si hay un borrador, se envía junto. Una conversación de ChatGPT en la web puede no reconocerse si su título no incluye el nombre del sitio. **Pendiente**: probarlos en el PC. Resumir, Corregir y Explicar siguen en **Editar capas** y solo escriben el comienzo de un pedido. Pegar y enviar pega lo copiado y pulsa Enter en la ventana al frente. Revisá cuál es antes de tocarlo.
- **Multimedia**: Retroceder y Adelantar envían las flechas a la ventana al frente.
- **Reuniones**: solo envía con Zoom, Teams o una pestaña de Meet al frente. Si falta la reunión o la aplicación no tiene ese atajo, el aviso lo dice. Compartir no funciona en Meet, y en Zoom solo con el foco en la barra de la reunión. Chat no funciona en Teams.
- **Git**: abre PowerShell en la `carpeta` de capas.json y deja la ventana abierta.

### Práctica

Tocá el 0 dos veces, otra vez dos veces y después el 9. Sirve para practicar guitarra con cualquier aplicación al frente.

| 7 / 8 / 9 | 4 / 5 / 6 | 1 / 2 / 3 |
| --- | --- | --- |
| Tempo −5 / Metrónomo / Tempo +5 | Compás (4/4, 3/4, 2/4, 6/8) / Marcar tempo / Afinador de la NUX | 5 minutos / 25 minutos / Parar el tiempo |

- El aviso muestra el tempo, el compás y el tiempo que queda. El metrónomo y el temporizador siguen con la capa cerrada. Apagar el Mini Numpad detiene el metrónomo.
- Marcar tempo promedia los últimos toques, desde el tercero.
- El sonido sale por el dispositivo de audio de Windows, no por la NUX ni por el metrónomo de REAPER. Se genera en `practica.py`, en tramos de un minuto que se repiten.
- **Pendiente**: escucharlo en el PC, sobre todo la unión de cada minuto, y probarlo con la Focusrite y REAPER abiertos.

El tempo, el compás y la subida del Entrenador se guardan en `estado.json`. El metrónomo siempre parte detenido.

### Entrenador

En el 6 de Más capas. Sube el tempo solo, para llevar un ejercicio de lento a rápido sin soltar la guitarra.

| 7 / 8 / 9 | 4 / 5 / 6 | 1 / 2 / 3 |
| --- | --- | --- |
| Tempo −5 / Metrónomo / Tempo +5 | Subir cada 2 / 4 / 8 compases | Meta +20 / Meta +40 / Tempo fijo |

Elegir los compases lo pone en marcha. Sube de a 5 BPM, siempre al empezar un compás. Al terminar el tramo más rápido vuelve al tempo inicial. El aviso muestra el tempo actual y la meta. Usa el mismo metrónomo y compás de Práctica. **Pendiente**: escucharlo en el PC.

### Textos

Escribe frases guardadas donde esté el cursor, sin enviarlas ni tocar el portapapeles. Trae Fecha en el 1 y Hora en el 2. En **Editar capas**, elegí la capa Textos, una tecla y **Nueva frase**. En cualquier frase, `{fecha}` y `{hora}` se cambian por las del momento, por ejemplo 27-12-2026 y 16:05. Admite 500 caracteres en una sola línea.

Las frases quedan en `capas.propias.json`, solo en este PC y sin cifrar. No sirve para claves. Con el mismo editor se cambian los pedidos Continuar, Validar e Iterar de la capa IA. **Pendiente**: probarla en Windows.

### Apps

| Num | Abre |
| --- | --- |
| 7 / 8 / 9 | VS Code / Antigravity / Codex |
| 4 / 5 / 6 | DSH (DeepSeek Harness) / PowerShell / GitHub |
| 1 | REAPER |
| 2 / 3 | Rutinas Tocar guitarra / Programar |

Antigravity y DSH abren el acceso directo con ese nombre, del escritorio o del menú Inicio. Si no hay acceso, se busca la app con ese nombre en el menú Inicio. Codex abre un chat nuevo con el enlace [codex://threads/new](https://learn.chatgpt.com/docs/reference/commands) de su app. **Pendiente**: probar esta capa en Windows y confirmar que la app de Codex está instalada.

Una **rutina** abre varias cosas con un toque. **Tocar guitarra** abre REAPER y Focusrite Control 2. **Programar** abre VS Code. Si algo no abre, sigue con lo demás y el aviso dice qué faltó. Se cambian desde **Editar capas**, al elegir su tecla. También se pueden escribir en la sección `acciones`:

```json
"Tocar guitarra": ["rutina", ["REAPER", "Focusrite"]]
```

Cada paso es un programa de perfiles.json, una acción de la sección `nux` o una acción `acceso`, `enlace` o `terminal`. No admite atajos, porque irían a la aplicación que quede al frente. Para sumar un preset de la NUX, creá primero su línea en la sección `nux`. **Pendiente**: probar las rutinas en Windows.

La sección `acciones` admite `enlace` (https o codex), `acceso` (nombre de un acceso directo), `terminal`, `texto` (una línea), `pasos` (varios atajos seguidos), `reunion` y `rutina`. Se asignan desde **Editar capas**.

**Pendiente**: probar en Windows estas cinco capas. Fuad confirmó que el menú abre.

### Capa NUX

Tocá el 0 dos veces y después el 2. Controla la NUX MG-50Li por USB, sin importar qué aplicación esté al frente.

| Num | Acción |
| --- | --- |
| 7 / 8 / 9 | Escena 1 / 2 / 3 |
| 4 / 6 | Preset anterior / siguiente |
| 1 / 3 | Banco anterior / siguiente, con la misma letra |
| 5 | Abrir o cerrar el afinador |
| 2 | Volver al último preset usado |

- La capa queda abierta 20 segundos desde el último toque (`cierre_s`). El 0 vuelve al menú.
- El aviso muestra el preset, su nombre y la escena que informa la pedalera después de cada cambio. El nombre se lee del preset guardado, sin escribir nada. Si no llega, queda solo el número. Comprobado con la pedalera el 27 de diciembre de 2026.
- Windows entrega el puerto MIDI a un solo programa. Cerrá NUX Audio antes de usarla. La app lo suelta 3 segundos después del último cambio.
- No guarda nada en la pedalera. Cambiar de preset descarta las ediciones sin guardar, igual que con los pulsadores.
- El 2 alterna entre dos presets. Cuenta como usado el que estuvo 5 segundos o más, así no vuelve a los que pasaste de largo. La tecla muestra a cuál vuelve, por ejemplo **Volver a 41B**. Empieza sin historial cada vez que se abre la app, y lo que cambies con los pulsadores lo nota al abrir la capa. **Pendiente**: probarlo con la pedalera.
- Si la pedalera no responde, el aviso muestra el motivo.
- Para un preset fijo, agregá en la sección `nux` de capas.json una línea como `"Solo": ["preset", "90A"]` y asignala desde **Editar capas**.

**Prueba del 27 de diciembre de 2026**. Fuad confirmó que la capa funciona con la pedalera conectada y que el 5 abre el afinador.

Si capas.json tiene un error, las capas se desactivan y los atajos directos siguen funcionando.

**Prueba en Windows del 27 de diciembre de 2026**. En simulación funcionaron el doble clic en el 0, el cambio de capa, el cierre automático y el editor. Fuad confirmó por Bluetooth con el teclado físico el doble toque del 0, el aviso flotante, el volumen y el segundo toque del 7 con la voz activa. Pendiente probar los atajos de VS Code, REAPER y el navegador.

Los atajos de voz dependen de la configuración local de Quick Write. Otro toque asignado libera las teclas. Si Mayús cambia el código que emite el numpad, usá **Desactivar y soltar teclas**. Se liberan automáticamente tras 45 segundos. Evitá escribir mientras estén pulsadas. La app no graba ni envía mensajes. El 9 solo abre el chat. Alt + Espacio puede abrir el menú de Windows si ChatGPT no tiene asignado ese atajo.

Windows reserva las teclas asignadas en todos los numpads, incluso con Ctrl o Ctrl + Mayús, mientras el modo real está activo. Si hay un conflicto la app vuelve a simulación. Editá las rutas y códigos de tecla virtual en perfiles.json con la app cerrada. Los números e iconos del teclado siguen siendo los de fábrica.

## Datos en vivo

Abrí [Datos.cmd](Datos.cmd). Muestra una vista aproximada de Real-time Data con hora, fecha, CPU, GPU, temperatura exterior y humedad. Solo simula, no escribe en el teclado. La primera vez pide una ciudad para el clima y la guarda en `datos.local.json`, fuera de Git. Con Enter se omite. La ciudad y sus coordenadas se consultan en [Open-Meteo](https://open-meteo.com/). Para cambiarla usá `.\.venv\Scripts\python.exe datos.py --ciudad "Nombre"`.

El uso de GPU sale de los contadores de Windows. En la vista lo que falta dice "sin dato". Al teclado se enviaría como cero, porque la pantalla no admite un campo vacío.

El envío requiere autorización de Fuad para esa conexión, `L99_RTC=1` y `--enviar`. Usa el cable, o el receptor con `--via 2.4g`. Si un envío falla el programa se detiene sin reintentar. Con `--una-vez` hace una sola lectura, sin ventana, y termina. En el equipo de Fuad se comprobaron la ventana y el clima. CPU y GPU coincidieron con el Administrador de tareas, 96 % y 11 % frente a 98 % y 11 %. Pendiente probar el envío.

| Conexión | Hora y datos en la pantalla |
| --- | --- |
| Cable | Preparado. Pendiente probar en el equipo. |
| Receptor 2.4G | Preparado y probado con un receptor simulado. Primero hace dos consultas de solo lectura y solo sigue si responde un L99. Otros usuarios lo comprobaron en su L99. Pendiente en el de Fuad. |
| Bluetooth | No disponible. En el equipo de Fuad solo aparecen teclas y controles multimedia, sin canal HID del fabricante. |

Fondos, fotos y GIF van solo por cable. Por 2.4G el teclado funciona con batería y no se midió cuánto consume el envío continuo. `--cada` acepta hasta 60 segundos.

## Servidor local MCP

El entorno Python 3.11 ya está preparado en esta carpeta. Para otro equipo copiá el proyecto sin .venv, abrí Iniciar.cmd con Python 3.11 instalado y actualizá las rutas absolutas de [mcp.local.json](mcp.local.json). Para Claude Desktop integrá la entrada aula-l99 dentro de mcpServers conservando los otros servidores. El archivo es una configuración de ejemplo, no se modificó ningún cliente.

Para un cliente MCP por stdio usá como comando la ruta completa de `.venv\Scripts\python.exe` y como argumento la de `server.py`. No requiere claves ni abre puertos de red.

| Herramienta | Ejemplo de argumentos |
| --- | --- |
| estado | `{}` |
| mostrar_texto | `{"titulo":"Trabajo","texto":"Revisar el informe a las 15 h"}` |
| mostrar_imagen | `{"archivo":"paisaje.jpg","destino":"fondo","modo":"ajustar"}` |
| subir_gif | `{"archivo":"ondas.gif","intervalo_ms":100,"modo":"rellenar"}` |
| sync_hora | `{}` |
| set_stats | `{"gpu":32,"temp_gpu":56,"humedad":50}` |

Colocá los archivos en **media**. Las vistas previas se reemplazan en **preview**. Ajustar conserva la imagen completa con bandas negras. Rellenar recorta al centro. Salida de 320 × 480, GIF de 2 a 200 cuadros y velocidad uniforme. La vista previa muestra el encuadre antes de la reducción de color. El codificador puede rechazar animaciones por tamaño o formato. Solo la carga de CPU se mide automáticamente al llamar a set_stats. Los demás campos omitidos se envían en cero.

### Antes de enviar

Las llamadas preparan paquetes sin escribir. El envío requiere tanto `enviar=true` en la llamada como la variable de entorno correspondiente en 1 al iniciar el servidor. L99_RTC habilita hora y estadísticas. L99_FLASH habilita sobrescribir fondo, foto o animación. Habilitá solo la función que vayas a probar. Cerrá el software del fabricante o desconectá su sesión serie antes de usar el puerto. Conservá tus archivos originales, mantené el cable conectado y evitá actualizaciones frecuentes de imágenes. Una transferencia interrumpida puede bloquear el panel. No se instala firmware.

**Validación local**. Se detectaron el AULA L99 USB 0C45:800A en la interfaz 3 y el panel EEEF:268A en COM5. El puerto se busca de nuevo en cada operación. El aislamiento de algunas aplicaciones puede ocultar HID. Se comprobó la simulación, la generación de paquetes y la conexión de un cliente MCP por stdio. Quedan pendientes la prueba física del Mini Numpad, las aplicaciones de voz, los modos inalámbricos y el envío al equipo. Ejecutá `.venv\Scripts\python.exe pruebas.py` para repetir las pruebas sin envío.

## Pruebas en Windows del 22 de diciembre de 2026

Ejecutá `.\.venv\Scripts\python.exe pruebas.py` desde PowerShell. Pasaron las 3 pruebas iniciales y las 7 de la versión ampliada. Los módulos de protocolo coincidieron con la revisión indicada abajo al normalizar los finales de línea.

| Entorno | Resultado |
| --- | --- |
| Simulación | Se probaron los perfiles, el cambio automático con procesos simulados, las secuencias de 8 y 9 y la liberación de 7 y 4 por segundo toque, cierre, desactivación y límite de 45 s con reloj simulado. |
| Windows | Las cuatro rutas de programas existen. Ctrl + Alt + Espacio abrió Quick Entry de Claude. Alt + Espacio no mostró una ventana identificable de ChatGPT. No se enviaron mensajes. |
| USB | Windows detectó el teclado en interfaz 3 y el panel en COM5. El cliente MCP aislado detectó solo COM5. Sin escrituras. |
| Receptor de 2,4 GHz | Pendiente. |
| Bluetooth | WinRT confirmó AULA L99-1 conectado. El visor mostró el enlace y la simulación del 7 llegó al programa. Sin puerto del panel ni HID USB en esta prueba. Pendiente comprobar el Mini Numpad físico por Bluetooth. |

En **Probar teclas** la botonera desactiva sus atajos globales. Con esa ventana enfocada y Bloq Num activo, Fuad confirmó con capturas que el 7 del Mini Numpad llega como VK 103 y el 4 como VK 100. La ventana muestra el último código reconocido sin guardarlo.

Fuad confirmó con una captura que Mayús derecha + 7 táctil emite Inicio (VK 36) con Bloq Num activo. En la versión 1.1 solo durante la voz del 7 se reservan Ctrl+Inicio y Ctrl+Mayús+Inicio de todos los teclados para soltar los modificadores. Si hay conflicto se cancela la activación de voz. Windows aceptó el registro y la liberación temporal en una prueba sin pulsaciones. Pasaron 9 pruebas automatizadas. El segundo toque físico con voz activa quedó confirmado el 27 de diciembre de 2026. Si no se liberan las teclas, usá el mouse para pulsar **Desactivar y soltar teclas**.

Las muestras locales de `preview/demo` son una tarjeta para foto, un fondo y una animación de ocho cuadros. No son copias del contenido actual del teclado. No se verificó una copia recuperable. Antes de cada envío confirmá el destino y pedí autorización específica.

## Referencias de tu unidad

- [Manual original de 29 páginas](docs/AULA_L99_Manual.pdf)
- [Teclado encendido y menú Mini Numpad](docs/fotos/1000283722.jpg)
- [Distribución y guía rápida](docs/fotos/1000283718.jpg) y [segunda copia original](docs/fotos/f75526b4-801e-4a73-b025-564c044da170-1_all_61553.jpg)
- [Conexión e iluminación](docs/fotos/1000283720.jpg)
- [Garantía en chino](docs/fotos/1000283719.jpg) y [en inglés](docs/fotos/1000283721.jpg)
- [Captura de fondo principal](docs/capturas/fondo.png) y [captura de animación](docs/capturas/animacion.png)
- [Prompt de continuidad](PROMPT.md)

## Procedencia

Código bajo [GPL v2](LICENSE). rtc_protocol.py es la copia de la versión 0.10.24, que corrige el formato del receptor 2.4G. panel_protocol.py conserva la revisión enlazada. Ambos son copias de los módulos protocol.py de aula_l99_screen y aula_l99_hacky del [proyecto de gavindi](https://github.com/gavindi/Aula_L99_Linux/tree/30f170afa1757b26ff038b46c8eda19e8b340e42/tools). La adaptación de transportes a Windows está en server.py. Las fotos, el manual y las capturas conservan sus derechos originales. No publiques tus fotos ni tus rutas personales al compartir el código.
