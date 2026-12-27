"""Capas del Mini Numpad: datos, validación y aviso flotante."""
import ctypes as ct
import json, os
import tkinter as tk
from PIL import ImageTk
import acciones, nux, simbolos
from acciones import valid_keys

FREE,MENU,APP='Libre','Menú','App'
BG='#10161e'

class Layers:
    def __init__(self,path,cfg):
        self.path=path
        self.cfg=cfg
        self.error=None
        self.data=dict(doble_ms=350,cierre_s=6,capas={},menu={},atajos={},nux={},acciones={},carpeta='',repetir=[])
        try:
            data=self.data|json.loads(path.read_text(encoding='utf-8-sig'))
            self.check(data)
            self.data=data
        except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:
            self.error=f'Capas desactivadas. Revisa capas.json: {exc}'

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
                # Sin atajos: irían a la app que quede al frente. Tampoco otra rutina.
                if (step not in self.cfg['programas'] and step not in data['nux'] and
                        data['acciones'].get(step,[''])[0] not in ('acceso','enlace','terminal')):
                    raise ValueError(f'{name}: {step} no se puede usar en una rutina')
        if not isinstance(data['carpeta'],str):
            raise ValueError('carpeta')
        for key,name in data['menu'].items():
            if key not in list('123456789') or name!=APP and (name not in data['capas'] or data['capas'][name]['app']):
                raise ValueError(f'menú, tecla {key}')
        options=self.options(data)
        for name,layer in data['capas'].items():
            if not isinstance(layer['app'],str):
                raise ValueError(f'app de {name}')
            if name in (MENU,APP):
                raise ValueError(f'nombre de capa {name}')
            if not 2<=layer.get('cierre_s',data['cierre_s'])<=60:
                raise ValueError(f'cierre_s de {name}')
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
        """Capas para la app al frente. Sin app devuelve todas (simulación)."""
        names=[n for n in self.data['capas'] if app is None or not self.apps(n) or app in self.apps(n)]
        return sorted(names,key=lambda n:not self.data['capas'][n]['app'])

    def seconds(self,name):
        return self.data['capas'].get(name,{}).get('cierre_s',self.data['cierre_s'])

    def apps(self,name):
        return [a.strip() for a in self.data['capas'][name]['app'].lower().split(',') if a.strip()]

    def menu(self,app=None):
        """Capa que abre cada número. App es la capa de la aplicación al frente."""
        names=self.available(app)
        own=[n for n in names if self.data['capas'][n]['app']]
        keys={k:(own[0] if own else FREE) if v==APP else v for k,v in self.data['menu'].items()}
        # Una capa nueva sin lugar asignado usa la primera tecla libre.
        rest=[n for n in names if n not in own and n not in keys.values()]
        return keys|dict(zip([k for k in '789456123' if k not in keys],rest))

    def actions(self,name,app=None):
        keys=self.menu(app) if name==MENU else self.data['capas'][name]['teclas']
        return {k:keys.get(k,FREE) for k in '789456123'}|{'0':'Salir' if name==MENU else MENU}

    def save(self,data):
        self.check(data)
        temp=self.path.with_suffix('.tmp')
        temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
        os.replace(temp,self.path)
        self.data=data

    def assign(self,name,key,action):
        if self.error:
            raise ValueError(self.error)
        data=json.loads(json.dumps(self.data))
        if name not in data['capas']:
            raise ValueError('Esa capa no existe')
        data['capas'][name]['teclas'][key]=action
        self.save(data)

    def add(self,name,keys):
        if self.error:
            raise ValueError(self.error)
        name=name.strip()
        if not 1<=len(name)<=20:
            raise ValueError('El nombre debe tener entre 1 y 20 caracteres')
        if name in self.reserved() or name in self.data['atajos'] or name in self.data['nux'] or name in self.data['acciones']:
            raise ValueError(f'Ya existe {name}')
        if not valid_keys(keys):
            raise ValueError('Combinación no válida')
        data=json.loads(json.dumps(self.data))
        data['atajos'][name]=keys
        self.save(data)

class Hud:
    """Aviso siempre visible. No recibe foco ni clics: los atajos van a la app al frente."""
    WIDTH=380
    def __init__(self,root,api=None):
        self.shown=None
        self.photo=None
        self.top=tk.Toplevel(root,bg=BG)
        self.top.overrideredirect(True)
        self.top.attributes('-alpha',0,'-topmost',True)
        self.top.geometry(f'{self.WIDTH}x60+0+0')
        self.canvas=tk.Canvas(self.top,bg=BG,bd=0,highlightthickness=0)
        self.canvas.pack(fill='both',expand=True)
        if api:
            self.top.update_idletasks()
            handle=api.GetParent(self.top.winfo_id())
            # WS_EX_LAYERED, TRANSPARENT, NOACTIVATE y TOOLWINDOW
            api.SetWindowLongW(handle,-20,api.GetWindowLongW(handle,-20)|0x80000|0x20|0x8000000|0x80)
            round_corners(handle)

    def show(self,title,detail='',cells=None,active=None,icon=simbolos.DEFAULT,color=simbolos.MINT,left=None):
        """left es la fracción de tiempo que queda, de 0 a 1."""
        state=(title,detail,tuple(cells.items()) if cells else None,active,icon,color)
        height=366 if cells else 72
        c=self.canvas
        if state!=self.shown:
            fresh=self.shown is None
            self.shown=state
            image=simbolos.render((self.WIDTH,height),title,detail,icon,color,cells,active)
            self.photo=ImageTk.PhotoImage(image,master=self.top)
            c.delete('all')
            c.create_image(0,0,image=self.photo,anchor='nw')
            c.create_rectangle(0,0,0,0,fill=color,width=0,tags='left')
            x=self.top.winfo_screenwidth()-self.WIDTH-24
            y=self.top.winfo_screenheight()-height-76
            self.top.geometry(f'{self.WIDTH}x{height}+{x}+{y}')
            if fresh:
                # Opaco a la vista. Con 1 exacto Tk podría quitar el estilo que deja pasar los clics.
                self.top.attributes('-alpha',.999)
        y=54 if cells else height-3
        c.coords('left',16,y,16+(self.WIDTH-32)*max(0,min(1,left or 0)),y+2)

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
