"""Capas del Mini Numpad: datos, validación y aviso flotante."""
import ctypes as ct
import json, os, re, time
import tkinter as tk
from PIL import ImageTk
import acciones, nux, pantalla, simbolos
from acciones import valid_keys

FREE,MENU,MORE,PLACES,APP,APP2='Libre','Menú','Más capas','Por app','App','App 2'
# Por app reúne las capas de cada aplicación, aunque no esté al frente.
PAGES={MENU:'menu',MORE:'menu2',PLACES:'menu3'}
# Nombre a la vista de programas comunes sin capa propia.
PROGRAMS={
    'notepad.exe':'Bloc de notas','explorer.exe':'Explorador','applicationframehost.exe':'App de Windows',
    'windowsterminal.exe':'Windows Terminal','powershell.exe':'PowerShell','pwsh.exe':'PowerShell','cmd.exe':'Símbolo de sistema',
    'winword.exe':'Word','excel.exe':'Excel','powerpnt.exe':'PowerPoint','outlook.exe':'Outlook','olk.exe':'Outlook',
    'ms-teams.exe':'Teams','teams.exe':'Teams','zoom.exe':'Zoom','firefox.exe':'Firefox','chatgpt.exe':'ChatGPT','codex.exe':'Codex',
    'spotify.exe':'Spotify','discord.exe':'Discord','slack.exe':'Slack','whatsapp.exe':'WhatsApp','whatsapp.root.exe':'WhatsApp',
    'notion.exe':'Notion','obs64.exe':'OBS','vlc.exe':'VLC','steam.exe':'Steam','snippingtool.exe':'Recortes',
    'taskmgr.exe':'Admin. de tareas','systemsettings.exe':'Configuración',
}

def program_name(app):
    """Nombre legible del programa. Si no está en la lista, el del archivo sin .exe."""
    app=app.partition('#')[0]
    return PROGRAMS.get(app) or app.removesuffix('.exe').capitalize()

class Layers:
    def __init__(self,path,cfg):
        self.path=path
        self.cfg=cfg
        self.own_path=path.with_name('capas.propias.json')
        self.error=None
        self.warning=''
        self.own={}
        self.past=[]
        self.data=dict(doble_ms=350,cierre_s=6,capas={},menu={},menu2={},menu3={},atajos={},nux={},acciones={},estilo={},carpeta='',repetir=[])
        bad=(OSError,ValueError,TypeError,KeyError,AttributeError)
        try:
            data=self.data|json.loads(path.read_text(encoding='utf-8-sig'))
            self.check(data)
            self.data=data
        except bad as exc:
            self.error=f'Capas desactivadas. Revisa capas.json: {exc}'
        self.base=self.data
        if self.error or not self.own_path.exists():
            return
        try:
            own=json.loads(self.own_path.read_text(encoding='utf-8-sig'))
            data=merge(self.base,own)
            self.check(data)
            self.own,self.data=own,data
        except bad as exc:
            self.rescue(exc)

    def rescue(self,exc):
        """Conserva lo que se pueda de los cambios propios. El archivo original queda aparte.

        Pasa si se daña el archivo o si una versión nueva ya no trae una acción que se usaba.
        """
        bad=(OSError,ValueError,TypeError,KeyError,AttributeError)
        failed=self.own_path.with_name('capas.propias.con-error.json')
        try:
            failed.write_bytes(self.own_path.read_bytes())
        except OSError:
            # Sin poder guardarlo aparte no se toca: siguen las capas originales.
            self.error=f'Sin tus cambios de capas. Revisa capas.propias.json: {exc}'
            return
        copies=sorted(self.own_path.parent.glob('capas.propias.????-??-??.json'),reverse=True)
        for path in (self.own_path,*copies):
            try:
                own=json.loads(path.read_text(encoding='utf-8-sig'))
                parts=list(leaves(own,self.base))
            except bad:
                continue
            # Un cambio puede depender de otro, como una rutina de sus pasos: se insiste mientras alguno entre.
            tried=None
            while parts and len(parts)!=tried:
                tried,rest=len(parts),[]
                for part,value in parts:
                    trial=json.loads(json.dumps(self.own))
                    try:
                        branch(trial,*part[:-1])[part[-1]]=value
                        data=merge(self.base,trial)
                        self.check(data)
                    except bad:
                        rest.append((part,value))
                    else:
                        self.own,self.data=trial,data
                parts=rest
            lost=[' '.join(part[1:] or part) for part,_ in parts]
            source='' if path==self.own_path else f' Son los de la copia {path.stem[14:]}.'
            self.warning=('No se pudo usar: '+', '.join(lost[:3])+(f' y {len(lost)-3} más' if len(lost)>3 else '')+'.' if lost else
                          'Se recuperaron tus cambios de capas.')+source+' El archivo anterior quedó en capas.propias.con-error.json.'
            return
        self.error='Sin tus cambios de capas. No se pudo leer capas.propias.json ni sus copias.'

    def check(self,data):
        if not (150<=data['doble_ms']<=1000 and 2<=data['cierre_s']<=60):
            raise ValueError('tiempos fuera de rango')
        for name,keys in data['atajos'].items():
            if name in self.reserved() or not valid_keys(keys):
                raise ValueError(f'atajo {name}')
        for name,action in data['nux'].items():
            if name in self.reserved() or name in data['atajos']:
                raise ValueError(f'acción {name}')
            nux.check(action)
        for name,action in data['acciones'].items():
            if name in self.reserved() or name in data['atajos'] or name in data['nux']:
                raise ValueError(f'acción {name}')
            acciones.check(action)
            for step in action[1] if action[0]=='rutina' else ():
                if step not in self.steps(data):
                    raise ValueError(f'{name}: {step} no se puede usar en una rutina')
        if not isinstance(data['carpeta'],str):
            raise ValueError('carpeta')
        for key,name in [*data['menu'].items(),*data['menu2'].items()]:
            layer=data['capas'].get(name)
            # Además de capas, el menú admite un acceso directo o un enlace.
            fits=not layer['app'] if layer else data['acciones'].get(name,[''])[0] in ('acceso','enlace','hoja','parar')
            if key not in list('123456789') or name not in (APP,APP2,PLACES,FREE) and not fits:
                raise ValueError(f'menú, tecla {key}')
        for key,name in data['menu3'].items():
            if key not in list('123456789') or name!=FREE and not data['capas'].get(name,{}).get('app'):
                raise ValueError(f'{PLACES}, tecla {key}')
        for name,look in data['estilo'].items():
            if name not in data['capas'] or not set(look.get('teclas',{}))<=set('123456789'):
                raise ValueError(f'estilo de {name}')
            for part in (look,*look.get('teclas',{}).values()):
                if not (re.fullmatch('[a-z0-9-]{1,40}',part.get('icono','x')) and
                        re.fullmatch('#[0-9a-f]{6}',part.get('color','#000000'))):
                    raise ValueError(f'ícono o color de {name}')
        options=self.options(data)
        for name,layer in data['capas'].items():
            if not isinstance(layer['app'],str):
                raise ValueError(f'app de {name}')
            if name in (*PAGES,APP,APP2):
                raise ValueError(f'nombre de capa {name}')
            if not 2<=layer.get('cierre_s',data['cierre_s'])<=60:
                raise ValueError(f'cierre_s de {name}')
            if type(layer.get('fija',False)) is not bool:
                raise ValueError(f'fija de {name}')
            for key,action in layer['teclas'].items():
                if key not in list('123456789') or action not in options:
                    raise ValueError(f'{name}, tecla {key}')

    def reserved(self):
        return {FREE,'Cambiar perfil',*self.cfg['atajos'],*self.cfg['programas'],*self.cfg['mantener']}

    def options(self,data=None):
        # Las acciones sostenidas quedan fuera: soltarlas depende de su tecla original.
        data=data or self.data
        return [FREE,*sorted({*self.cfg['atajos'],*self.cfg['programas'],*data['atajos'],*data['nux'],*data['acciones']},key=str.casefold)]

    def available(self,app=None):
        """Capas para la app al frente. Sin app devuelve todas (simulación).

        Un sitio o una ventana especial llega como chrome.exe#youtube, y su capa va primero.
        """
        def fits(name):
            own,(program,_,place)=self.apps(name),(app or '').partition('#')
            return app is None or not own or program in own or bool(place) and '#'+place in own
        return sorted(filter(fits,self.data['capas']),key=lambda n:(not self.apps(n),not app or not any(a[0]=='#' for a in self.apps(n))))

    def app_layer(self,app):
        """Capa propia de una aplicación, si tiene."""
        return next((n for n in self.available(app) if self.data['capas'][n]['app']),None)

    def seconds(self,name):
        return self.data['capas'].get(name,{}).get('cierre_s',self.data['cierre_s'])

    def pinned(self,name):
        """La capa queda abierta hasta salir con el 0."""
        return self.data['capas'].get(name,{}).get('fija',False)

    def hold(self,name,seconds):
        """Cuánto queda abierta una capa. 0 la deja fija."""
        self.known(name)
        if type(seconds) is not int:
            raise ValueError('Elige un tiempo')
        def edit(own):
            layer=branch(own,'capas',name)
            layer['fija']=not seconds
            if seconds:
                layer['cierre_s']=seconds
        self.change(edit)

    def apps(self,name):
        return [a.strip() for a in self.data['capas'][name]['app'].lower().split(',') if a.strip()]

    def menu(self,app=None,page=MENU):
        """Capa que abre cada número. App es la capa de la aplicación al frente."""
        names=self.available(app)
        own=[n for n in names if self.data['capas'][n]['app']]
        first=own[0] if own else FREE
        # En simulación están todas: la segunda es la otra capa de la misma aplicación.
        second=next((n for n in own[1:] if app is not None or set(self.apps(n))&set(self.apps(first))),FREE)
        pages={p:{k:{APP:first,APP2:second}.get(v,v) for k,v in self.data[p].items()} for p in PAGES.values()}
        # Una capa nueva sin lugar asignado usa la primera tecla libre, de la primera página o de la segunda.
        placed={*own,*pages['menu'].values(),*pages['menu2'].values()}
        free=[(p,k) for p in ('menu','menu2') for k in '789456123' if k not in pages[p]]
        for (p,k),name in zip(free,[n for n in names if n not in placed]):
            pages[p][k]=name
        return pages[PAGES[page]]

    def owner(self,name):
        """Primera capa de la misma aplicación: Código es de VS Code."""
        return next(n for n in self.data['capas'] if self.apps(n)==self.apps(name))

    def sibling(self,name,app):
        """Toques que llevan, desde esta capa, a la otra capa de la aplicación al frente, o vacío."""
        for page,touches in ((MENU,'0'),(MORE,'000')):
            for key,mark in self.data[PAGES[page]].items():
                other=self.menu(app,page).get(key)
                if app and mark in (APP,APP2) and other not in (FREE,name) and self.data['capas'].get(name,{}).get('app'):
                    return f'{touches} {key} · {other}'
        return ''

    def actions(self,name,app=None):
        keys=self.menu(app,name) if name in PAGES else self.data['capas'][name]['teclas']
        return {k:keys.get(k,FREE) for k in '789456123'}|{'0':'Salir' if name==MENU else MENU}

    def look(self,name):
        """Ícono y color de una capa. Sin ícono propio y con logo, el ícono es None."""
        icon,color=simbolos.LAYERS.get(name,(simbolos.DEFAULT,simbolos.MINT))
        own=self.data['estilo'].get(name,{})
        return own.get('icono') or (None if name in simbolos.LOGOS else icon),own.get('color') or color

    def looks(self,name,cells):
        """Íconos y colores propios de cada tecla. En el menú son los de la capa que abre."""
        if name in PAGES:
            return {k:dict(icono=self.look(v)[0],color=self.look(v)[1]) for k,v in cells.items() if v in self.data['capas'] or v==PLACES}
        # Una frase propia no tiene ícono de fábrica.
        own={k:dict(icono='file-text') for k,v in cells.items()
             if v not in simbolos.ACTIONS and self.data['acciones'].get(v,[''])[0]=='texto'}
        return merge(own,self.data['estilo'].get(name,{}).get('teclas',{}))

    def steps(self,data=None):
        """Lo que puede abrir una rutina. Sin atajos: irían a la app que quede al frente."""
        data=data or self.data
        return [*self.cfg['programas'],*(n for n,a in data['acciones'].items() if a[0] in ('acceso','enlace','terminal')),*data['nux']]

    def change(self,edit):
        """Aplica un cambio propio. Se guarda aparte de capas.json, que se actualiza con git pull."""
        if self.error:
            raise ValueError(self.error)
        own=json.loads(json.dumps(self.own))
        edit(own)
        data=merge(self.base,own)
        self.check(data)
        if own==self.own:
            return
        self.backup()
        self.save(own)
        self.past=[*self.past,self.own][-30:]
        self.own,self.data=own,data

    def save(self,own):
        temp=self.own_path.with_suffix('.tmp')
        temp.write_text(json.dumps(own,ensure_ascii=False,indent=2),encoding='utf8')
        os.replace(temp,self.own_path)

    def backup(self):
        """Una copia por día, de antes del primer cambio. Conserva las 7 últimas."""
        copy=self.own_path.with_name(f'capas.propias.{time.strftime("%Y-%m-%d")}.json')
        if not self.own_path.exists() or copy.exists():
            return
        try:
            copy.write_bytes(self.own_path.read_bytes())
            for old in sorted(copy.parent.glob('capas.propias.????-??-??.json'))[:-7]:
                old.unlink()
        except OSError:
            pass

    def undo(self):
        """Vuelve al estado anterior al último cambio de esta sesión."""
        if not self.past:
            raise ValueError('No hay cambios para deshacer')
        own=self.past[-1]
        data=merge(self.base,own)
        self.check(data)
        self.save(own)
        self.past.pop()
        self.own,self.data=own,data

    def known(self,name,key=''):
        if name not in self.data['capas'] or key and key not in list('123456789'):
            raise ValueError('Esa capa o tecla no existe')

    def assign(self,name,key,action):
        self.known(name,key)
        def edit(own):
            branch(own,'capas',name,'teclas')[key]=action
            # El ícono propio era de la acción anterior.
            branch(own,'estilo',name,'teclas').pop(key,None)
        self.change(edit)

    def place(self,page,key,name):
        """Pone una capa en una tecla del menú. La que estaba ahí pasa al lugar de la otra."""
        if page not in PAGES or name==FREE:
            raise ValueError('Elige una capa')
        menus={p:dict(self.data[p]) for p in PAGES.values()}
        for menu in menus.values():
            for k,v in menu.items():
                if v==name:
                    menu[k]=menus[PAGES[page]].get(key,FREE)
        menus[PAGES[page]][key]=name
        self.change(lambda own:own.update(menus))

    def phrase(self,name,text,layer,key):
        """Crea o cambia un texto y lo deja en una tecla."""
        self.known(layer,key)
        name=name.strip()
        if not text.strip():
            raise ValueError('Escribe el texto')
        if len(text)>500:
            raise ValueError('El texto admite hasta 500 caracteres')
        kind=self.data['acciones'].get(name,[''])[0]
        if kind not in acciones.WRITES:
            self.fresh(name)
            kind='texto'
        def edit(own):
            branch(own,'acciones')[name]=[kind,text]
            if self.data['capas'][layer]['teclas'].get(key)!=name:
                branch(own,'capas',layer,'teclas')[key]=name
                branch(own,'estilo',layer,'teclas').pop(key,None)
        self.change(edit)

    def forget(self,name):
        """Elimina una frase propia y libera sus teclas."""
        if name in self.base['acciones'] or self.data['acciones'].get(name,[''])[0]!='texto':
            raise ValueError('Solo se eliminan las frases que creaste')
        def edit(own):
            del own['acciones'][name]
            for layer in own.get('capas',{}).values():
                for key,action in layer.get('teclas',{}).items():
                    if action==name:
                        layer['teclas'][key]=FREE
        self.change(edit)

    def style(self,name,key='',icon=None,color=None):
        self.known(name,key)
        def edit(own):
            target=branch(own,'estilo',name,'teclas',key) if key else branch(own,'estilo',name)
            for field,value in (('icono',icon),('color',color)):
                if value:
                    target[field]=value
                else:
                    target.pop(field,None)
        self.change(edit)

    def routine(self,name,steps):
        if self.data['acciones'].get(name,[''])[0]!='rutina':
            raise ValueError('Esa rutina no existe')
        self.change(lambda own:branch(own,'acciones').update({name:['rutina',steps]}))

    def restore(self,name,key=''):
        """Vuelve a lo que trae capas.json, también el texto o los pasos de esas teclas."""
        if name in PAGES:
            # Todas las páginas juntas: una capa pudo pasar de una a otra.
            self.change(lambda own:[own.pop(p,None) for p in PAGES.values()])
            return
        self.known(name,key)
        def edit(own):
            for layer in (self.base,self.data):
                keys=layer['capas'][name]['teclas']
                for action in [keys.get(key)] if key else keys.values():
                    if action in self.base['acciones']:
                        branch(own,'acciones').pop(action,None)
            if key:
                branch(own,'capas',name,'teclas').pop(key,None)
                branch(own,'estilo',name,'teclas').pop(key,None)
            else:
                for part in ('capas','estilo'):
                    branch(own,part).pop(name,None)
        self.change(edit)

    def fresh(self,name):
        if not 1<=len(name)<=20:
            raise ValueError('El nombre debe tener entre 1 y 20 caracteres')
        if name in self.reserved() or name in self.data['atajos'] or name in self.data['nux'] or name in self.data['acciones']:
            raise ValueError(f'Ya existe {name}')

    def add(self,name,keys):
        name=name.strip()
        self.fresh(name)
        if not valid_keys(keys):
            raise ValueError('Combinación no válida')
        self.change(lambda own:branch(own,'atajos').update({name:keys}))

def leaves(own,base,path=()):
    """Cada cambio propio por separado, con las acciones antes que las teclas que las usan."""
    order=('acciones','atajos','nux')
    for key,value in sorted(own.items(),key=lambda v:not path and v[0] not in order):
        here=(*path,key)
        if isinstance(value,dict) and value and not (len(here)==2 and here[0]=='capas' and key not in base['capas']):
            yield from leaves(value,base,here)
        else:
            yield here,value

def branch(data,*names):
    for name in names:
        data=data.setdefault(name,{})
    return data

def merge(base,own):
    """Suma los cambios propios a lo que trae capas.json."""
    result=dict(base)
    for key,value in own.items():
        result[key]=merge(result[key],value) if isinstance(value,dict) and isinstance(result.get(key),dict) else value
    return result

class Hud:
    """Aviso siempre visible. No recibe foco ni clics: los atajos van a la app al frente."""
    WIDTH=380
    KEEP=12
    size=1 # 1.3 con Aviso grande
    def __init__(self,root,api=None):
        self.shown=None
        self.photos={}
        self.api=api
        self.top=tk.Toplevel(root,bg=simbolos.BG)
        self.top.overrideredirect(True)
        self.top.attributes('-alpha',0,'-topmost',True)
        self.top.geometry(f'{self.WIDTH}x60+0+0')
        self.canvas=tk.Canvas(self.top,bg=simbolos.BG,bd=0,highlightthickness=0)
        self.canvas.pack(fill='both',expand=True)
        if api:
            self.top.update_idletasks()
            handle=api.GetParent(self.top.winfo_id())
            # WS_EX_LAYERED, TRANSPARENT, NOACTIVATE y TOOLWINDOW
            api.SetWindowLongW(handle,-20,api.GetWindowLongW(handle,-20)|0x80000|0x20|0x8000000|0x80)
            round_corners(handle)

    def show(self,title,detail='',cells=None,active=None,icon=simbolos.DEFAULT,color=simbolos.MINT,left=None,looks=None):
        """left es la fracción de tiempo que queda, de 0 a 1."""
        state=(title,detail,tuple(cells.items()) if cells else None,active,icon,color,json.dumps(looks))
        height=362 if cells else 76
        c=self.canvas
        scale,edges=self.place()
        # Al cambiar de escala o de monitor se dibuja de nuevo, sin estirar la imagen.
        state+=(scale,edges)
        if state!=self.shown:
            fresh=self.shown is None
            self.shown=state
            # Los últimos avisos quedan listos: volver a un menú no lo dibuja otra vez.
            key=state[:-1]
            photo=self.photos.pop(key,None) or ImageTk.PhotoImage(
                simbolos.render((self.WIDTH,height),title,detail,icon,color,cells,active,looks,scale),master=self.top)
            self.photos[key]=photo
            if len(self.photos)>self.KEEP:
                del self.photos[next(iter(self.photos))]
            c.delete('all')
            c.create_image(0,0,image=photo,anchor='nw')
            c.create_rectangle(0,0,0,0,fill=color,width=0,tags='left')
            w,h=photo.width(),photo.height()
            x,y=edges[2]-w-round(24*scale),edges[3]-h-round(76*scale)
            self.top.geometry(f'{w}x{h}+{x}+{y}')
            if fresh:
                # Opaco a la vista. Con 1 exacto Tk podría quitar el estilo que deja pasar los clics.
                self.top.attributes('-alpha',.999)
        y,wide=simbolos.bar_top(height),self.WIDTH-2*simbolos.BAR
        c.coords('left',*(round(v*scale) for v in (simbolos.BAR,y,simbolos.BAR+wide*max(0,min(1,left or 0)),y+2.5)))

    def place(self):
        scale,edges=pantalla.front() if self.api else (1,(0,0,self.top.winfo_screenwidth(),self.top.winfo_screenheight()))
        # Nunca más de dos tercios del alto del monitor.
        return min(scale*self.size,max(scale,(edges[3]-edges[1])/1.5/362)),edges

    def hide(self):
        if self.shown is not None:
            self.shown=None
            self.top.attributes('-alpha',0)
            self.top.update_idletasks()

def round_corners(handle):
    """Esquinas redondeadas de Windows 11. En versiones anteriores quedan rectas."""
    try:
        ct.windll.dwmapi.DwmSetWindowAttribute(handle,33,ct.byref(ct.c_int(2)),4)
    except (AttributeError,OSError):
        pass
