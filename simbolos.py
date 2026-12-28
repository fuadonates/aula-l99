"""Íconos y colores del aviso de capas. La fuente es un recorte de Lucide (iconos/LICENSE-lucide.txt)."""
import colorsys, json
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

FOLDER=Path(__file__).resolve().parent/'iconos'
MINT,AMBER='#72e4c3','#ffc070'
DEFAULT='keyboard'
# Capa: ícono y color.
LAYERS={
    'Entrenador':('trophy','#ffb0c8'),'Sistema':('settings','#a9c7e8'),'YouTube':('circle-play','#ff8a80'),'Código':('code','#6cb6ff'),'Edición':('scissors','#ff9d7a'),'Carpetas':('folder','#ffd27a'),
    'Menú':('layout-grid',MINT),'Más capas':('layers',MINT),'Por app':('picture-in-picture-2',MINT),'Antigravity':('rocket','#8ab4f8'),'Terminal':('square-terminal','#9db8d9'),'Práctica':('music','#f2a7d8'),'Textos':('file-text','#b7e07a'),'VS Code':('code-xml','#6cb6ff'),'REAPER':('audio-lines','#ff9d7a'),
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
    'Pegar y enviar':'clipboard-paste','Enviar':'send','Resumir':'file-text','Corregir':'spell-check','Explicar':'lightbulb','Continuar':'play','Validar':'list-checks','Iterar':'repeat',
    'Sesión ←':'chevrons-left','Sesión →':'chevrons-right','Nuevo chat':'square-pen','Buscar chat':'search',
    'Modelo':'cpu','Detener':'circle-stop','Claude app':'message-square','Focusrite':'headphones',
    'Conversación ←':'arrow-left','Conversación →':'arrow-right','Hablar':'mic','Terminal':'square-terminal',
    'Panel lateral':'panel-right','Aceptar paso':'list-checks','Rechazar paso':'undo-2',
    'Abrir pestaña':'plus','Comando previo':'history','Buscar texto':'text-search','Dividir panel':'panels-top-left',
    'Copiar':'copy','Pegar':'clipboard-paste',
    'Tempo −':'chevrons-left','Tempo +':'chevrons-right','Metrónomo':'drum','Compás':'music-2','Marcar tempo':'target',
    'Parar tiempo':'circle-stop','Fecha':'calendar','Hora':'clock',
    '2 compases':'music','4 compases':'music','8 compases':'music','Meta +20':'flag','Meta +40':'flame','Tempo fijo':'minimize',
    'Parar':'circle-stop','Ver todas':'layout-grid','Ajustes rápidos':'sliders-horizontal','Salida de audio':'speaker','Bluetooth':'radio','Proyectar':'screen-share','Notificaciones':'bell',
    'Grabar pantalla':'video','Emojis':'heart','Texto de imagen':'text-search','Configuración':'settings',
    'Más lento':'rewind','Pausar video':'pause','Más rápido':'fast-forward','Atrás 10 s':'undo-2','Desde el inicio':'skip-back','Adelante 10 s':'redo-2',
    'Subtítulos':'message-square','Pantalla completa':'maximize','Capítulo →':'skip-forward',
    'Error ←':'chevrons-left','Renombrar':'pencil','Error →':'chevrons-right','Comentar':'message-circle','Arreglo rápido':'lightbulb','Descomentar':'eye',
    'Referencias':'link','Dar formato':'wand-sparkles','Panel de Git':'git-branch',
    'Nueva pista':'plus','Otra toma':'layers','Cruzar':'audio-lines','Zoom selección':'search','Ver todo':'maximize','Región':'flag',
    'Mezclador':'sliders-horizontal','Quitar selección':'crop','Exportar':'download',
    'Subir nivel':'chevrons-left','Nueva carpeta':'folder','Vista previa':'eye','Copiar ruta':'copy','Propiedades':'settings',
    'Tocar guitarra':'guitar','Programar':'code',
    'Micrófono':'mic','Cámara':'video','Compartir':'screen-share','Levantar mano':'hand','Chat reunión':'message-circle',
    'Estado':'activity','Actualizar':'download','Historial':'history','Diferencias':'git-compare','Ramas':'git-branch',
    'PowerShell':'square-terminal','GitHub':'folder-git-2','Pull requests':'git-pull-request',
    'VS Code':'code-xml','REAPER':'audio-lines','Calculadora':'calculator',
    'Voz Claude':'mic','Chat Claude':'message-square',
    'Antigravity':'rocket','Codex':'terminal','DSH':'bot','Hub':'layers',
    'Preset ←':'chevron-left','Preset →':'chevron-right','Banco ←':'chevrons-left','Banco →':'chevrons-right','Afinador':'gauge','Último preset':'undo-2',
}
# Teclas y capas de una herramienta: su logo, con sus colores y proporciones.
LOGOS={
    'Claude':'claude.png','Chat Claude':'claude.png','Claude app':'claude.png','Claude rápido':'claude.png','Claude web':'claude.png','ChatGPT':'chatgpt.png',
    'VS Code':'vscode.png','REAPER':'reaper.png','GitHub':'github.png','PowerShell':'powershell.png',
    'Antigravity':'antigravity.png','Codex':'codex.png','DSH':'deepseek.png','Hub':'hub.png','YouTube':'youtube.png',
}
# Las escenas, los minutos y los compases se distinguen mejor por su número.
TEXT={'Escena 1':'1','Escena 2':'2','Escena 3':'3','5 min':'5','25 min':'25',
      '2 compases':'2','4 compases':'4','8 compases':'8','Meta +20':'+20','Meta +40':'+40'}
# Colores del L99: base arena, teclas crema, y tecla 0 y pantalla oscuras.
BG,DARK,INK,CREAM='#cbb594','#15171c','#27242a','#fbf0dc'
SAND='#e9dcc4'
FONTS=Path(__file__).resolve().parent/'visor'/'fuentes'
TEXTFONT,BOLD='BarlowSemiCondensed-Medium.ttf','BarlowSemiCondensed-SemiBold.ttf'
# Logos blancos: sobre una tecla clara se dibujan oscuros.
WHITE={'chatgpt.png','github.png'}
S=3 # Las formas se dibujan al triple y se reducen para suavizar los bordes.

try:
    CODES=json.loads((FOLDER/'simbolos.json').read_text(encoding='utf8'))
except (OSError,ValueError):
    CODES={}

@lru_cache(64)
def font(name,size):
    for path in (FONTS/name,name):
        try:
            return ImageFont.truetype(str(path),round(size))
        except OSError:
            pass
    return ImageFont.load_default(round(size))

def mix(a,b,t):
    a,b=[[int(c[i:i+2],16) for i in (1,3,5)] for c in (a,b)]
    return '#'+''.join(f'{round(x+(y-x)*t):02x}' for x,y in zip(a,b))

def deep(color,light=.31):
    """El mismo tono, oscuro para leerse sobre crema. Igual que deep() en el visor."""
    hue,_,strength=colorsys.rgb_to_hls(*[int(color[i:i+2],16)/255 for i in (1,3,5)])
    return '#'+''.join(f'{round(v*255):02x}' for v in colorsys.hls_to_rgb(hue,light,strength*.75))

@lru_cache(64)
def picture(name,size):
    with Image.open(FOLDER/'logos'/name) as source:
        return source.convert('RGBA').resize((size,)*2,Image.LANCZOS)

def logo(im,x,y,name,size,ink=None):
    """Pega el logo centrado. Con ink usa solo su silueta. Devuelve False si falta el archivo."""
    try:
        mark=picture(name,round(size))
    except OSError:
        return False
    im.paste(ink or mark,(round(x-size/2),round(y-size/2),round(x-size/2)+mark.width,round(y-size/2)+mark.height),mark)
    return True

@lru_cache(32)
def gradient(size,radius,top,bottom):
    """Fondo de una tecla y su máscara. Las teclas iguales lo comparten."""
    mask=Image.new('L',size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,size[0]-1,size[1]-1),radius,fill=255)
    # El degradado es vertical: se colorea una columna y se estira.
    column=Image.linear_gradient('L').resize((1,size[1]))
    return ImageOps.colorize(column,top,bottom).resize(size,Image.NEAREST),mask

class Sheet:
    """Lienzo en medidas al 100 %. Las formas se suavizan y los textos van encima, a la escala final."""
    def __init__(self,size,scale,back=BG):
        self.size,self.k=[round(v*scale) for v in size],scale
        self.im=Image.new('RGB',[v*S for v in self.size],back)
        self.d=ImageDraw.Draw(self.im)

    def area(self,x,y,w,h):
        return [round(v*self.k*S) for v in (x,y,x+w,y+h)]

    def box(self,x,y,w,h,r,fill):
        x0,y0,x1,y1=self.area(x,y,w,h)
        self.d.rounded_rectangle((x0,y0,x1-1,y1-1),r*self.k*S,fill=fill)

    def shade(self,x,y,w,h,r,top,bottom):
        x0,y0,x1,y1=self.area(x,y,w,h)
        im,mask=gradient((x1-x0,y1-y0),r*self.k*S,top,bottom)
        self.im.paste(im,(x0,y0),mask)

    def finish(self):
        """Pasa a la escala final. Desde acá se dibujan los textos, así quedan nítidos."""
        self.im=self.im.reduce(S)
        self.d=ImageDraw.Draw(self.im)

    def symbol(self,x,y,name,size,color):
        name=name if name in CODES else DEFAULT
        if name in CODES:
            try:
                f=ImageFont.truetype(str(FOLDER/'simbolos.ttf'),round(size*self.k))
            except OSError:
                return
            self.d.text((x*self.k,y*self.k),chr(CODES[name]),font=f,fill=color,anchor='mm')

    def logo(self,x,y,name,size,ink=None):
        return logo(self.im,x*self.k,y*self.k,name,size*self.k,ink)

    def label(self,x,y,text,size,color,width,name=BOLD,left=False,right=False):
        """Texto centrado, desde la izquierda o hasta la derecha. Se achica si no cabe. Devuelve su ancho."""
        k,arrow=self.k,''
        # Barlow no trae flechas ni otros alfabetos.
        if text.endswith((' ←',' →')):
            text,arrow=text[:-2],'arrow-left' if text[-1]=='←' else 'arrow-right'
        if any(ord(c)>0x17f and c not in '–—‘’“”…−' for c in text):
            name='seguisb.ttf'
        while True:
            f=font(name,size*k)
            extra=size+3 if arrow else 0
            wide=self.d.textlength(text,font=f)/k+extra
            if wide<=width or size<=9:
                break
            size-=.5
        start=x if left else x-wide if right else x-wide/2
        self.d.text((start*k,y*k),text,font=f,fill=color,anchor='lm')
        if arrow:
            self.symbol(start+wide-size/2,y,arrow,size,color)
        return wide

# Barra del tiempo restante, dentro de la pantalla del aviso: margen y altura.
BAR=20
def bar_top(height):
    return 47 if height>100 else height-18

def render(size,title,detail='',icon=DEFAULT,color=MINT,cells=None,active=None,looks=None,scale=1):
    """Imagen del aviso. Sin celdas muestra un título y una línea de detalle.

    size va en medidas al 100 % y la imagen sale multiplicada por scale.
    Sin icon usa el logo del título. looks trae el ícono, la cifra o el color propio de cada tecla.
    """
    w,h=size
    p=Sheet(size,scale)
    p.shade(0,0,w,h,0,'#d8c4a5','#bfa885')
    screen=42 if cells else h-20
    p.box(12,10,w-24,screen,9,'#a48e6e')
    p.box(12,10,w-24,screen-1,9,DARK)
    cw,ch,gap,keys=(w-40)/3,75,7,[]
    for i,key in enumerate('7894561230' if cells else ''):
        action=cells[key]
        zero,on,free=key=='0',key==active or (looks or {}).get(key,{}).get('marcada',False),action=='Libre'
        look=(looks or {}).get(key,{})
        tint=deep(look.get('color') or color)
        x,y=13+i%3*(cw+gap),62+i//3*(ch+gap)
        bw,bh=(w-26,42) if zero else (cw,ch)
        if zero:
            side,top,bottom,ink,number='#0d0e11','#34363d','#292b31',CREAM,'#c9bfae'
        elif on:
            side,top,bottom,ink,number=mix(tint,'#000000',.3),mix(tint,'#ffffff',.08),tint,'#ffffff','#ffffff'
        elif free:
            side,top,bottom,ink,number='#b39c79',BG,'#c6b08e','#8a7657','#6f5c40'
        else:
            side,top,bottom,ink,number='#9b8462',CREAM,'#f0e0c4',INK,'#75654d'
        p.box(x,y+2,bw,bh,10,side if free else '#7e6b50')
        p.box(x,y,bw,bh,10,side)
        p.shade(x+3,y+1,bw-6,bh-7,8,top,bottom)
        keys.append((key,action,look.get('texto'),look.get('icono'),look.get('cifra') or TEXT.get(action),x,y,bw,bh,ink,number,tint,on))
    p.finish()
    own=LOGOS.get(title.removeprefix('Capa ')) if icon is None else None
    middle=30 if cells else h/2
    if not own or not p.logo(35,middle,own,23):
        p.symbol(35,middle,icon or DEFAULT,23,color)
    if not cells:
        p.label(56,middle-10,title,18,mix(color,'#ffffff',.25),w-82,left=True)
        p.label(56,middle+9,detail,15,'#c9bfae',w-82,TEXTFONT,True)
        return p.im
    # A la derecha, cómo llegar a la otra capa de la misma aplicación.
    p.label(56,30,title,22,mix(color,'#ffffff',.25),(w-82)*(.45 if detail else 1),left=True)
    if detail:
        p.label(w-26,30,detail,15,'#c9bfae',(w-82)*.5,right=True)
    for key,action,text,custom,figure,x,y,bw,bh,ink,number,tint,on in keys:
        name=custom or ACTIONS.get(action,DEFAULT)
        if key=='0':
            middle=y+bh/2-2
            p.label(x+18,middle,key,18,number,20)
            half=p.label(x+bw/2+11,middle,EXIT.get(action,action),18,ink,bw-90)/2
            p.symbol(x+bw/2-half-7,middle,name,20,ink)
            continue
        p.label(x+15,y+15,key,16,number,20)
        if action=='Libre':
            if text:
                # Programa al frente sin capa: se nombra, apagado.
                p.symbol(x+bw/2,y+30,'monitor',26,ink)
                p.label(x+bw/2,y+bh-18,text,15,number,bw-12)
            continue
        paint,mark='#ffffff' if on else tint,LOGOS.get(action)
        if figure and not custom:
            p.label(x+bw/2,y+30,figure,34,paint,48)
        elif custom or not mark or not p.logo(x+bw/2,y+30,mark,30,('#ffffff' if on else INK) if mark in WHITE else None):
            p.symbol(x+bw/2,y+30,name,30,paint)
        p.label(x+bw/2,y+bh-18,text or action,16,ink,bw-12)
    return p.im

def heading(width,height,text,scale):
    """Título de un grupo en la hoja de capas."""
    p=Sheet((width,height),scale,SAND)
    p.finish()
    p.label(4,height/2-4,text,30,INK,width,left=True)
    return p.im

MENU_TITLE='Elige una capa'
# Dos toques del 0 en el menú abren la segunda página.
EXIT={'Salir':'Salir  ·  00 más capas'}
