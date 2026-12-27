"""Íconos y colores del aviso de capas. La fuente es un recorte de Lucide (iconos/LICENSE-lucide.txt)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FOLDER=Path(__file__).resolve().parent/'iconos'
MINT,AMBER='#72e4c3','#ffc070'
DEFAULT='keyboard'
# Capa: ícono y color.
LAYERS={
    'Menú':('layout-grid',MINT),'Más capas':('layers',MINT),'Antigravity':('rocket','#8ab4f8'),'Textos':('file-text','#b7e07a'),'VS Code':('code-xml','#6cb6ff'),'REAPER':('audio-lines','#ff9d7a'),
    'Navegador':('globe','#7fd0ff'),'Windows':('app-window','#6fb3ff'),'Ventanas':('panels-top-left','#8fd3e8'),
    'IA':('sparkles','#c9a4ff'),'Multimedia':('circle-play','#ff8fb8'),'Reuniones':('video','#8be28b'),
    'Git':('git-branch','#ffa264'),'Apps':('rocket','#ff9c9c'),'NUX':('guitar','#ffd166'),'Claude':('message-square','#e39a7b'),
}
ACTIONS={
    'Libre':'dot','Salir':'log-out','Menú':'layout-grid','Cambiar perfil':'repeat',
    'Paleta':'terminal','Ir a archivo':'file-search','Buscar todo':'text-search','Volver':'arrow-left','Depurar':'bug',
    'Definición':'code','Guardar':'save','Barra lateral':'panel-left','Panel':'panel-bottom',
    'Grabar':'circle-dot','Play / Stop':'play','Marcador':'bookmark','Ir al inicio':'skip-back','Repetición':'repeat',
    'Dividir':'scissors','Deshacer':'undo-2','Rehacer':'redo-2',
    'Pestaña ←':'chevrons-left','Pestaña →':'chevrons-right','Nueva pestaña':'plus','Recargar':'rotate-cw',
    'Avanzar':'arrow-right','Reabrir pestaña':'history','Buscar':'search','Barra dirección':'link',
    'Recorte':'crop','Archivos':'folder','Explorador':'folder','Portapapeles':'clipboard','Ver tareas':'layers',
    'Ver escritorio':'monitor','Escritorio ←':'arrow-left-to-line','Escritorio →':'arrow-right-to-line',
    'Volumen −':'volume-1','Volumen +':'volume-2','Silenciar':'volume-x',
    'Maximizar':'maximize','Achicar':'minimize','Ventana ←':'panel-left','Ventana →':'panel-right',
    'Ventana previa':'picture-in-picture-2','Monitor ←':'move-left','Monitor →':'move-right',
    'Retroceder':'rewind','Adelantar':'fast-forward','Anterior':'skip-back','Siguiente':'skip-forward','Pausa':'pause',
    'Claude rápido':'message-square','ChatGPT':'bot','Claude web':'globe','Claude voz':'mic','Dictado':'mic','Dictar':'mic',
    'Pegar y enviar':'clipboard-paste','Enviar':'send','Resumir':'file-text','Corregir':'spell-check','Explicar':'lightbulb',
    'Sesión ←':'chevrons-left','Sesión →':'chevrons-right','Nuevo chat':'square-pen','Buscar chat':'search',
    'Modelo':'cpu','Detener':'circle-stop','Claude app':'message-square','Focusrite':'headphones',
    'Conversación ←':'arrow-left','Conversación →':'arrow-right','Hablar':'mic','Terminal':'square-terminal',
    'Panel lateral':'panel-right','Aceptar paso':'list-checks','Rechazar paso':'undo-2',
    'Tocar guitarra':'guitar','Programar':'code',
    'Micrófono':'mic','Cámara':'video','Compartir':'screen-share','Levantar mano':'hand','Chat reunión':'message-circle',
    'Estado':'activity','Actualizar':'download','Historial':'history','Diferencias':'git-compare','Ramas':'git-branch',
    'PowerShell':'square-terminal','GitHub':'folder-git-2','Pull requests':'git-pull-request',
    'VS Code':'code-xml','REAPER':'audio-lines','Calculadora':'calculator',
    'Antigravity':'rocket','Codex':'terminal','DSH':'bot',
    'Preset ←':'chevron-left','Preset →':'chevron-right','Banco ←':'chevrons-left','Banco →':'chevrons-right','Afinador':'gauge',
}
# Teclas y capas de una herramienta: su logo, con sus colores y proporciones.
LOGOS={
    'Claude':'claude.png','Claude app':'claude.png','Claude rápido':'claude.png','Claude web':'claude.png','ChatGPT':'chatgpt.png',
    'VS Code':'vscode.png','REAPER':'reaper.png','GitHub':'github.png','PowerShell':'powershell.png',
    'Antigravity':'antigravity.png','Codex':'codex.png','DSH':'deepseek.png',
}
# Las escenas se distinguen mejor por su número.
TEXT={'Escena 1':'1','Escena 2':'2','Escena 3':'3'}
BG,CELL,EDGE,INK,MUTED,OFF='#10161e','#1b2532','#2b3a4b','#eef3fa','#93a4b8','#52606f'
S=3 # Se dibuja al triple y se reduce para suavizar los bordes.

try:
    CODES=json.loads((FOLDER/'simbolos.json').read_text(encoding='utf8'))
except (OSError,ValueError):
    CODES={}

def font(name,size):
    try:
        return ImageFont.truetype(name,size*S)
    except OSError:
        return ImageFont.load_default(size*S)

def mix(a,b,t):
    a,b=[[int(c[i:i+2],16) for i in (1,3,5)] for c in (a,b)]
    return '#'+''.join(f'{round(x+(y-x)*t):02x}' for x,y in zip(a,b))

def symbol(d,x,y,name,size,color):
    name=name if name in CODES else DEFAULT
    if name in CODES:
        try:
            f=ImageFont.truetype(str(FOLDER/'simbolos.ttf'),size*S)
        except OSError:
            return
        d.text((x*S,y*S),chr(CODES[name]),font=f,fill=color,anchor='mm')

def logo(im,x,y,name,size):
    """Pega el logo centrado. Devuelve False si falta el archivo."""
    try:
        with Image.open(FOLDER/'logos'/name) as source:
            mark=source.convert('RGBA').resize((size*S,size*S),Image.LANCZOS)
    except OSError:
        return False
    im.paste(mark,(round((x-size/2)*S),round((y-size/2)*S)),mark)
    return True

def label(d,x,y,text,name,size,color,width,anchor='mm'):
    f=font(name,size)
    while d.textlength(text,font=f)>width*S and size>9:
        size-=1
        f=font(name,size)
    d.text((x*S,y*S),text,font=f,fill=color,anchor=anchor)

def render(size,title,detail='',icon=DEFAULT,color=MINT,cells=None,active=None,looks=None):
    """Imagen del aviso. Sin celdas muestra un título y una línea de detalle.

    Sin icon usa el logo del título. looks trae el ícono o el color propio de cada tecla.
    """
    w,h=size
    im=Image.new('RGB',(w*S,h*S),BG)
    d=ImageDraw.Draw(im)
    def box(x,y,bw,bh,r,**style):
        d.rounded_rectangle((x*S,y*S,(x+bw)*S-1,(y+bh)*S-1),r*S,**style)
    box(16,12,34,34,10,fill=mix(BG,color,.2))
    own=LOGOS.get(title.removeprefix('Capa ')) if icon is None else None
    if not own or not logo(im,33,29,own,22):
        symbol(d,33,29,icon or DEFAULT,20,color)
    if not cells:
        label(d,62,21,title,'seguisb.ttf',16,INK,w-78,'lm')
        label(d,62,42,detail,'segoeui.ttf',13,MUTED,w-78,'lm')
        return im.resize(size,Image.LANCZOS)
    label(d,62,29,title,'seguisb.ttf',18,INK,w-78,'lm')
    cw,ch,gap=112,76,6
    for i,key in enumerate('7894561230'):
        action=cells[key]
        zero,on,free=key=='0',key==active,action=='Libre'
        x,y=16+i%3*(cw+gap),64+i//3*(ch+gap)
        bw,bh=(w-32,40) if zero else (cw,ch)
        look=(looks or {}).get(key,{})
        custom=look.get('icono')
        tint=look.get('color') or color
        name=custom or ACTIONS.get(action,DEFAULT)
        ink=OFF if free else tint
        fill=mix(CELL,tint,.38) if on else mix(BG,CELL,.5) if free else CELL
        box(x,y,bw,bh,10,fill=fill,outline=tint if on else mix(BG,EDGE,.5) if free else EDGE,width=S)
        if zero:
            label(d,x+18,y+20,key,'seguisb.ttf',14,MUTED,20)
            f=font('segoeui.ttf',14)
            text=EXIT.get(action,action)
            half=d.textlength(text,font=f)/S/2
            symbol(d,x+bw/2-half-7,y+20,name,17,MUTED)
            label(d,x+bw/2+8,y+20,text,'segoeui.ttf',14,INK,bw-90)
            continue
        label(d,x+13,y+14,key,'seguisb.ttf',13,OFF if free else MUTED,20)
        if action in TEXT and not custom:
            label(d,x+bw/2,y+30,TEXT[action],'seguisb.ttf',26,ink,40)
        elif custom or action not in LOGOS or not logo(im,x+bw/2,y+31,LOGOS[action],26):
            symbol(d,x+bw/2,y+31,name,26,ink)
        label(d,x+bw/2,y+60,action,'segoeui.ttf',13,OFF if free else INK,bw-10)
    return im.resize(size,Image.LANCZOS)

MENU_TITLE='Elige una capa'
# Dos toques del 0 en el menú abren la segunda página.
EXIT={'Salir':'Salir  ·  00 más capas'}
