"""Botonera local. Solo registra las teclas asignadas al activar el modo real."""
import registro
if __name__=='__main__':
    registro.install()
import ctypes as ct
from concurrent.futures import Future
from ctypes import wintypes as w
import os, json, queue, threading, subprocess, sys, time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
import psutil, win32process, win32gui, win32api
import acciones, hoja, marca, nux, pantalla, practica, revision, simbolos
from bandeja import State, Tray, autostart, blocked, first_instance, outdated, set_autostart, update_autostart
from capas import APP, FREE, MENU, MORE, PAGES, PLACES, Hud, Layers, program_name

ROOT=Path(__file__).resolve().parent
config=ROOT/'perfiles.json'
cfg=json.loads(config.read_text(encoding='utf-8-sig'))
state=State(ROOT/'estado.json')
layers=Layers(ROOT/'capas.json',cfg)
user=ct.windll.user32
events=queue.Queue()
stop=threading.Event()
stop.set()
pedal=nux.Pedal(lambda text,state:events.put(('nux',(text,state))),
                named=lambda slot,name:events.put(('nombre',(slot,name))))

practice=practica.Practice()
practice.restore(state['practica'])

# Segundos que un toque puede esperar si el PC se traba.
LATE=2

def mapping(equipo,perfil):
    return cfg['base'] | cfg['equipos'][equipo] | cfg['perfiles'][perfil]

def foreground():
    try:
        window=win32gui.GetForegroundWindow()
        pid=win32process.GetWindowThreadProcessId(window)[1]
        # Se consulta varias veces por segundo: el nombre se busca solo al cambiar de ventana.
        if foreground.last[0]!=(window,pid):
            foreground.last=(window,pid),psutil.Process(pid).name().lower()
        return foreground.last[1]
    except (psutil.Error,OSError,ValueError,win32gui.error):
        # Si la ventana se cierra justo ahora, Windows puede dar un número de proceso inválido.
        return ''

foreground.last=None,''

def shielded():
    """La ventana al frente no recibe atajos de esta app. Se consulta una vez por ventana."""
    window=win32gui.GetForegroundWindow()
    if shielded.last[0]!=window:
        try:
            pid=win32process.GetWindowThreadProcessId(window)[1]
            shielded.last=window,bool(pid) and acciones.shielded(pid)
        except Exception:
            # Es solo un aviso: si no se puede saber, no se dice nada.
            shielded.last=window,False
    return shielded.last[1]
shielded.last=None,False

def front_title():
    try:
        return win32gui.GetWindowText(win32gui.GetForegroundWindow())
    except win32gui.error:
        return ''

def front_place():
    """Programa al frente, con el sitio o la ventana que tiene capa propia: chrome.exe#youtube."""
    app=foreground()
    return place(app,front_title() if app in acciones.BROWSERS else '',win32gui.GetForegroundWindow())

def place(app,title,window):
    if app in acciones.BROWSERS and acciones.site(app,title,('YouTube',)):
        return app+'#youtube'
    # El escritorio y la barra de tareas también son explorer.exe.
    try:
        if app=='explorer.exe' and win32gui.GetClassName(window)=='CabinetWClass':
            return app+'#carpeta'
    except win32gui.error:
        # La ventana se cerró justo ahora.
        pass
    return app

def find_window(fits):
    """Ventana abierta más reciente que cumple, o None. fits recibe lo mismo que informa front_place."""
    windows=[]
    # Windows las entrega de adelante hacia atrás.
    win32gui.EnumWindows(lambda window,_:windows.append(window) or True,None)
    for window in windows:
        try:
            title=win32gui.GetWindowText(window)
            # Con dueña es un cuadro de diálogo o una ventana flotante de otra.
            if not title or not win32gui.IsWindowVisible(window) or win32gui.GetWindow(window,4):
                continue
            app=psutil.Process(win32process.GetWindowThreadProcessId(window)[1]).name().lower()
            if fits(place(app,title,window)):
                return window
        except (psutil.Error,OSError,ValueError,win32gui.error):
            continue
    return None

def front_window():
    return win32gui.GetForegroundWindow()

def is_open(window):
    return bool(win32gui.IsWindow(window))

def raise_window(window):
    """Pide a Windows traer la ventana al frente. Puede negarse: hay que comprobarlo después."""
    try:
        if win32gui.IsIconic(window):
            win32gui.ShowWindow(window,9)
        win32gui.SetForegroundWindow(window)
    except win32gui.error:
        pass

def home_keys(ids,enable,api):
    # Windows puede retirar Mayús al convertir Num 7 en Inicio.
    for mod in (2,6):
        ident=800+mod
        if enable and ident not in ids:
            if not api.RegisterHotKey(None,ident,0x4000|mod,36):
                home_keys(ids,False,api)
                raise RuntimeError('Conflicto con Ctrl + Inicio o Ctrl + Mayús + Inicio. Voz cancelada.')
            ids[ident]=('7',mod)
        elif not enable and ident in ids:
            if not api.UnregisterHotKey(None,ident):
                raise RuntimeError('No se pudo liberar Inicio. Desactiva la botonera.')
            del ids[ident]

def wake():
    """Despierta al hilo de los atajos para que atienda una orden o termine."""
    if listen.thread:
        user.PostThreadMessageW(listen.thread,0,0,0)

def listen(keys,commands):
    ids={}
    msg=w.MSG()
    try:
        # PeekMessage crea la cola de mensajes del hilo. Desde ahí se lo puede despertar.
        user.PeekMessageW(ct.byref(msg),None,0,0,0)
        listen.thread=ct.windll.kernel32.GetCurrentThreadId()
        taken=[]
        for key in keys:
            for mod in (0,2,6):
                ident=100+mod*10+int(key)
                if user.RegisterHotKey(None,ident,0x4000|mod,96+int(key)):
                    ids[ident]=(key,mod)
                    continue
                # Completa o nada: con Ctrl o Mayús a medias, la voz no se podría soltar.
                for done in [n for n in ids if ids[n][0]==key]:
                    user.UnregisterHotKey(None,done)
                    del ids[done]
                taken.append(key)
                break
        if '0' in taken or not ids:
            # Sin el 0 no hay menú de capas.
            events.put(('error','Otro programa usa Num '+', '.join(taken)))
            return
        events.put(('ok',taken))
        while not stop.is_set():
            # Duerme hasta que llegue un atajo o una orden. El límite cubre un aviso perdido.
            user.MsgWaitForMultipleObjects(0,None,False,100,0x4FF)
            if stop.is_set():
                break
            # Primero los mensajes: una orden que llegue después deja su propio aviso en la cola.
            while user.PeekMessageW(ct.byref(msg),None,0,0,1):
                if msg.message==0x312 and msg.wParam in ids:
                    events.put(('key',ids[msg.wParam],time.monotonic()))
            while not commands.empty():
                enable,done=commands.get_nowait()
                try:
                    home_keys(ids,enable,user)
                except Exception as exc:
                    done.set_exception(exc)
                else:
                    done.set_result(None)
    finally:
        listen.thread=None
        for ident in ids:
            user.UnregisterHotKey(None,ident)
listen.thread=None

def keyevent(vk,up=False):
    # Flechas, Inicio y Windows son teclas extendidas. Sin la marca pasan por numpad.
    extended=vk in (33,34,35,36,37,38,39,40,45,46,91,92,163,165) or 173<=vk<=183
    flags=int(extended) | (2 if up else 0)
    win32api.keybd_event(vk, user.MapVirtualKeyW(vk,0),flags,0)

# Los colores del L99, como el aviso.
BG,INK,MUTED='#e9dcc4','#27242a','#65563f'
CREAM,DARK,FIELD='#fbf0dc','#292b31','#f0e0c4'
LABELS={'Claude voz':'Voz Claude','Claude rápido':'Chat Claude'}
FONT='Segoe UI'

class Pad(tk.Canvas):
    def __init__(self,parent,key,command,z):
        """z convierte medidas al 100 % a la escala de la pantalla."""
        wide=key=='0'
        width,height=z(318 if wide else 102),z(32 if wide else 52)
        super().__init__(parent,width=width,height=height,bg=BG,bd=0,
                         highlightthickness=0,takefocus=True,cursor='hand2')
        self.key=key
        self.selected=False
        self.hover=False
        self.base=DARK if wide else CREAM
        r=z(9)
        self.shape=self.create_polygon(0,r,0,0,r,0,width-r,0,width,0,width,r,
            width,height-r,width,height,width-r,height,r,height,0,height,0,height-r,
            smooth=True,fill=self.base)
        self.number=self.create_text(z(99 if wide else 51),z(16 if wide else 15),text=key,font=(FONT,-z(16),'bold'))
        self.caption=self.create_text(z(173 if wide else 51),z(16 if wide else 36),font=(FONT,-z(13),'bold'))
        self.bind('<Enter>',lambda e:self.paint(True))
        self.bind('<Leave>',lambda e:self.paint(False))
        self.bind('<FocusIn>',lambda e:self.paint(True))
        self.bind('<FocusOut>',lambda e:self.paint(False))
        for event in ('<Button-1>','<Return>','<space>'):
            self.bind(event,lambda e:command())
        self.paint()

    def paint(self,hover=None):
        if hover is not None:
            self.hover=hover
        dark=self.key=='0'
        self.itemconfigure(self.shape,fill='#8a2b2b' if self.selected else
                           ('#45474f' if dark else '#ecd9b6') if self.hover else self.base)
        self.itemconfigure(self.caption,fill=CREAM if dark or self.selected else INK)
        self.itemconfigure(self.number,fill=CREAM if dark or self.selected else MUTED)

    def show(self,action,selected):
        self.itemconfigure(self.caption,text=LABELS.get(action,action))
        self.selected=selected
        self.paint()

DOCUMENTS={'Manual':'docs/AULA_L99_Manual.pdf','Fotos':'docs/fotos','Vista previa':'preview'}


class App:
    layer=None
    layer_sim=False
    layer_app=None
    layer_until=0
    seen=None
    last_app=None
    returning=None
    tapped=0
    kept=None
    pending=None
    hud=None
    pedal_state=None
    pedal_name=None
    closed=None
    lock=None
    next_look=0
    viewer_exe=sys.executable
    notice=None
    flash=None
    tray=None
    body=None
    fault=None,0

    def __init__(self,r):
        self.r=r
        r.report_callback_exception=lambda kind,error,trace:self.failed(error)
        r.title(marca.NAME)
        r.configure(bg=BG)
        r.resizable(False,False)
        self.held=[]
        self.until=0
        self.worker=None
        self.last=None
        self.viewer=None
        self.previous=None
        self.sequence=0
        self.simulated=True
        self.team=tk.StringVar(value=cfg['equipo'])
        self.mode=tk.StringVar(value='Auto')
        self.profile='Trabajo'
        self.build()
        r.protocol('WM_DELETE_WINDOW',self.hide)
        self.hud=Hud(r,user)
        if layers.error or layers.warning:
            self.info.config(text=layers.error or layers.warning)
        self.tick()

    def build(self):
        """Arma la ventana mini en la escala del monitor donde está."""
        info=self.info.cget('text') if self.body else 'Clic para simular una tecla'
        if self.body:
            self.body.destroy()
        self.scale=pantalla.window(self.r.winfo_id())
        z=lambda v:round(v*self.scale)
        body=self.body=tk.Frame(self.r,bg=BG)
        body.pack(padx=z(10),pady=z(9))
        bar=tk.Frame(body,bg=BG)
        bar.pack(fill='x',padx=z(3))
        style=dict(bg=BG,fg=INK,activebackground=FIELD,activeforeground=INK,
                   relief='flat',bd=0,highlightthickness=0,cursor='hand2',takefocus=True)
        def dropdown(parent,**kw):
            btn=tk.Menubutton(parent,**style,**kw)
            menu=tk.Menu(btn,tearoff=False,bg=CREAM,fg=INK,font=(FONT,-z(14)),
                         activebackground=DARK,activeforeground=CREAM)
            btn.config(menu=menu)
            return btn,menu
        more,menu=dropdown(bar,text='•••',font=(FONT,-z(14),'bold'))
        more.pack(side='right')
        tk.Button(bar,text='Vista 3D',font=(FONT,-z(13),'bold'),command=self.open_viewer,
                  **style).pack(side='right',padx=z(4))
        menu.add_command(label='Probar teclas',command=self.probe)
        menu.add_separator()
        for text in DOCUMENTS:
            menu.add_command(label=text,command=lambda t=text:self.open_document(t))
        self.heading=tk.Label(bar,bg=BG,font=(FONT,-z(12),'bold'))
        self.heading.pack(side='left')
        selectors=tk.Frame(body,bg=BG)
        selectors.pack(fill='x',pady=(z(5),z(6)))
        for i,(var,values) in enumerate([(self.team,list(cfg['equipos'])),(self.mode,['Auto',*cfg['perfiles']])]):
            selectors.columnconfigure(i,weight=1,uniform='select')
            btn,menu=dropdown(selectors,textvariable=var,font=(FONT,-z(13)),indicatoron=True,
                              anchor='w',padx=z(9),pady=z(4))
            btn.config(bg=CREAM)
            btn.grid(row=0,column=i,padx=z(3),sticky='ew')
            for value in values:
                menu.add_radiobutton(label=value,variable=var,value=value,command=lambda:self.changed(None))
        grid=tk.Frame(body,bg=BG)
        grid.pack()
        self.buttons={}
        for i,key in enumerate('7894561230'):
            pad=Pad(grid,key,lambda k=key:self.press(k,True),z)
            pad.grid(row=i//3,column=i%3,padx=z(3),pady=z(3),columnspan=3 if key=='0' else 1)
            self.buttons[key]=pad
        self.info=tk.Label(body,text=info,bg=BG,fg=MUTED,
                           font=(FONT,-z(13)),wraplength=z(314),justify='left',anchor='w',width=1,height=2)
        self.info.pack(fill='x',padx=z(3),pady=z(2))
        self.toggle=tk.Button(body,text='Activar Mini Numpad' if stop.is_set() else 'Desactivar y soltar teclas',font=(FONT,-z(14),'bold'),
                              command=self.switch,pady=z(6),**style)
        self.toggle.pack(fill='x',padx=z(3),pady=(0,z(2)))
        self.redraw()

    def open_viewer(self):
        if self.viewer and self.viewer.poll() is None:
            if not self.outbox.full():
                self.outbox.put_nowait('focus')
            return
        self.previous=None
        self.inbox=queue.Queue()
        self.outbox=queue.Queue(maxsize=8)
        self.viewer=subprocess.Popen([self.viewer_exe,str(ROOT/'gemelo.py')],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            text=True,encoding='utf-8',creationflags=subprocess.CREATE_NO_WINDOW)
        proc=self.viewer
        started,own=time.monotonic(),Path(self.viewer_exe).name==marca.EXE
        def read(inbox):
            for line in proc.stdout:
                if line.startswith('L99:'):
                    inbox.put(json.loads(line[4:]))
            if proc.wait() and time.monotonic()-started<20 and own:
                events.put(('visor',None))
        def write(outbox):
            try:
                while proc.poll() is None:
                    try:
                        msg=outbox.get(timeout=.25)
                    except queue.Empty:
                        continue
                    if msg is None:
                        break
                    proc.stdin.write(msg+chr(10))
                    proc.stdin.flush()
            except OSError:
                pass
            finally:
                proc.stdin.close()
        for func,q in [(read,self.inbox),(write,self.outbox)]:
            threading.Thread(target=func,args=(q,),daemon=True).start()
        self.r.withdraw()

    def handle_view(self,cmd,arg):
        if cmd=='mini':
            self.outbox.put_nowait(None)
            self.viewer=None
            self.r.deiconify()
        elif cmd=='disable':
            self.disable()
        elif cmd=='vista':
            state.set(capas=arg=='capas')
        elif cmd=='enable' and stop.is_set():
            self.switch(confirmed=True)
        elif cmd=='simulate' and arg in self.actions:
            self.press(arg,True)
        elif cmd=='tap':
            key,when=json.loads(arg)
            if key in self.actions:
                self.press(key,True,when/1000,.3)
        elif cmd in ('capa','cierre','atajo','menu','estilo','rutina','restaurar','frase','olvidar','deshacer'):
            try:
                if cmd=='capa':
                    name,key,action=json.loads(arg)
                    layers.assign(name,key,action)
                    text=f'Capa {name} · Num {key}   /   {action} · Guardado'
                elif cmd=='deshacer':
                    layers.undo()
                    text='Último cambio deshecho'
                elif cmd=='cierre':
                    name,seconds=json.loads(arg)
                    layers.hold(name,seconds)
                    text=f'Capa {name} · '+(f'Se cierra a los {seconds} s' if seconds else 'Queda fija')+' · Guardado'
                elif cmd=='menu':
                    page,key,name=json.loads(arg)
                    layers.place(page,key,name)
                    text=f'{page} · Num {key}   /   {name} · Guardado'
                elif cmd=='frase':
                    name,phrase,layer,key=json.loads(arg)
                    layers.phrase(name,phrase,layer,key)
                    text=f'Capa {layer} · Num {key}   /   {name.strip()} · Texto guardado'
                elif cmd=='olvidar':
                    layers.forget(arg)
                    text=f'{arg} · Eliminado'
                elif cmd=='estilo':
                    name,key,icon,color=json.loads(arg)
                    layers.style(name,key,icon,color)
                    text=f'Capa {name}'+(f' · Num {key}' if key else '')+' · Aspecto guardado'
                elif cmd=='rutina':
                    name,steps=json.loads(arg)
                    layers.routine(name,steps)
                    text=f'Rutina {name} guardada'
                elif cmd=='restaurar':
                    name,key=json.loads(arg)
                    layers.restore(name,key)
                    text=('Menú' if name in PAGES else f'Capa {name}')+(f' · Num {key}' if key else '')+' · Original restaurado'
                else:
                    name,keys=json.loads(arg)
                    layers.add(name,keys)
                    text=f'Atajo {name.strip()} guardado'
                self.redraw(self.profile)
                self.info.config(text=text)
            except (ValueError,TypeError,AttributeError,OSError) as exc:
                self.info.config(text=f'Sin guardar. {exc}')
        elif cmd=='team' and arg in cfg['equipos']:
            self.team.set(arg)
            self.changed(None)
        elif cmd=='mode' and arg in ['Auto',*cfg['perfiles']]:
            self.mode.set(arg)
            self.disable()
        elif cmd=='document' and arg in DOCUMENTS:
            self.open_document(arg)

    def open_document(self,name):
        """Abre el manual, las fotos o las vistas previas. No vienen en el repositorio: si faltan, dice dónde van."""
        path=ROOT/DOCUMENTS[name]
        if path.exists():
            os.startfile(path)
            return
        text=f'Falta {DOCUMENTS[name]} en la carpeta de la app'
        self.notice=(f'{name} · No está en este PC',text,time.monotonic()+6)
        self.info.config(text=text)

    def update_viewer(self):
        if not getattr(self,'viewer',None):
            return
        if self.viewer.poll() is not None:
            error=self.viewer.returncode
            self.viewer=None
            if not error:
                self.hide()
                return
            self.disable()
            self.r.deiconify()
            self.info.config(text='Error 3D. Revisa preview/gemelo.log')
            return
        while not self.inbox.empty():
            self.handle_view(*self.inbox.get_nowait())
            if not self.viewer:
                return
        data=json.dumps(dict(team=self.team.get(),profile=self.profile,active=not stop.is_set(),
            mode=self.mode.get(),teams=list(cfg['equipos']),modes=['Auto',*cfg['perfiles']],
            info=self.info.cget('text'),seq=self.sequence,key=self.last,sim=self.simulated,
            layer=self.layer,layers={n:c['teclas'] for n,c in layers.data['capas'].items()},
            menu=layers.data['menu'],menu2=layers.data['menu2'],menu3=layers.data['menu3'],close={n:0 if layers.pinned(n) else layers.seconds(n) for n in layers.data['capas']},style=layers.data['estilo'],steps=layers.steps(),
            routines={n:a[1] for n,a in layers.data['acciones'].items() if a[0]=='rutina'},
            texts={n:a[1] for n,a in layers.data['acciones'].items() if a[0] in acciones.WRITES},prompts=[n for n,a in layers.data['acciones'].items() if a[0]=='pedido'],mine=[*layers.own.get('acciones',{}).keys()-layers.base['acciones'].keys()],
            undo=len(layers.past),deck=state['capas'],options=layers.options(),shortcuts=layers.data['atajos'],held=self.held,actions={k:LABELS.get(v,v) for k,v in self.actions.items()}))
        if data!=self.previous and not self.outbox.full():
            self.outbox.put_nowait(data)
            self.previous=data

    def probe(self):
        self.disable()
        window=tk.Toplevel(self.r)
        window.title(marca.NAME+' | Prueba local')
        tk.Label(window,text='Con Bloq Num encendido, tocá 7 en el Mini Numpad.\nSolo se muestran números y teclas de navegación.\nSin atajos globales ni activación de voz.',padx=22,pady=14).pack()
        result=tk.StringVar(value='Esperando una tecla…')
        tk.Label(window,textvariable=result,font=('Segoe UI',13,'bold'),pady=16).pack()
        def show(event):
            vk=event.keycode
            if 96<=vk<=105 or 48<=vk<=57 or 33<=vk<=40 or vk in (12,45,46):
                result.set(f'{event.keysym}   /   VK {vk}   /   Bloq Num {"sí" if win32api.GetKeyState(144)&1 else "no"}')
        window.bind('<KeyPress>',show)
        ttk.Button(window,text='Cerrar',command=window.destroy).pack(pady=10)
        window.transient(self.r)
        window.grab_set()
        window.focus_set()

    def changed(self,event):
        self.disable()
        cfg['equipo']=self.team.get()
        # Un corte a mitad de camino no debe dejar perfiles.json dañado.
        temp=config.with_suffix('.tmp')
        temp.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf8')
        os.replace(temp,config)
        self.redraw()

    def redraw(self,profile=None):
        self.profile=profile or (cfg['ventanas'].get(foreground(),'Trabajo') if self.mode.get()=='Auto' else self.mode.get())
        self.actions=(layers.actions(self.layer,self.layer_app) if self.layer else
                      mapping(self.team.get(),self.profile))
        idle=stop.is_set()
        status='Simulación' if idle else 'Activo'
        self.heading.config(text=f'●  {status}   /   '+(f'Capa {self.layer}' if self.layer else self.profile),fg=MUTED if idle else '#1d6b45')
        self.toggle.config(bg=DARK if idle else '#8a2b2b',fg=CREAM,
                           activebackground='#45474f' if idle else '#a63a3a',activeforeground=CREAM)
        for key,pad in self.buttons.items():
            pad.show(self.actions.get(key,'Libre'),key==self.last)

    def reserve_home(self,enable):
        # RegisterHotKey y UnregisterHotKey deben ejecutarse en el mismo hilo.
        done=Future()
        self.commands.put((enable,done))
        wake()
        try:
            done.result(timeout=1)
        except TimeoutError:
            stop.set()
            raise RuntimeError('Sin respuesta del controlador de atajos. Reinicia la botonera.')

    def release(self):
        for vk in reversed(self.held):
            keyevent(vk,True)
        self.held.clear()
        if getattr(self,'home_reserved',False):
            self.home_reserved=False
            if not stop.is_set():
                self.reserve_home(False)
        self.info.config(text=f'Num {self.last} · Teclas liberadas' if getattr(self,'last',None) else 'Teclas liberadas')

    def disable(self):
        stop.set()
        wake()
        pedal.clear()
        practice.stop()
        self.pending=None
        self.layer=None
        self.kept=None
        if self.worker:
            self.worker.join(.5)
        self.release()
        while not events.empty():
            events.get_nowait()
        self.toggle.config(text='Activar Mini Numpad')
        self.info.config(text='Simulación · Los clics solo muestran la acción.')
        self.redraw()

    def switch(self,confirmed=False):
        if not stop.is_set():
            self.disable()
            return
        self.pending=None
        if self.layer:
            self.set_layer(None)
        if not confirmed and not messagebox.askokcancel('Activar atajos globales','Se reservarán las teclas asignadas del numpad de todos los teclados, también con Ctrl o Ctrl+Mayús. Durante la voz del 7, Ctrl+Inicio y Ctrl+Mayús+Inicio también la detienen. Los atajos de voz pueden activar el micrófono. Usa Bloq Num encendido.'):
            return
        state.set(aceptado=True)
        stop.clear()
        self.commands=queue.Queue()
        self.worker=threading.Thread(target=listen,args=(list(self.actions),self.commands),daemon=True)
        self.worker.start()
        self.toggle.config(text='Desactivar y soltar teclas')
        self.redraw()

    def set_layer(self,name):
        self.layer=name
        self.layer_until=time.monotonic()+layers.seconds(name)
        if name=='NUX' and not self.layer_sim:
            self.pedal_state=None
            self.pedal_name=None
            pedal.send('leer')
        self.redraw(self.profile)
        self.tune()
        self.info.config(text='Capa cerrada' if not name else 'Elige una capa con un número. El 0 sale y dos veces muestra más capas.' if name==MENU
                         else 'Elige una capa con un número. El 0 vuelve al menú.' if name in PAGES
                         else f'Capa {name} · Elige una tecla. El 0 vuelve al menú.')
        if name and name not in PAGES and not any(v!=FREE for k,v in self.actions.items() if k!='0'):
            self.notice=(f'Capa {name} vacía','Agrega teclas desde Editar capas',time.monotonic()+4)
        self.update_hud()

    def tune(self):
        """Detenido, el metrónomo queda fijo en Práctica y sube solo en la capa que elige cuánto sube."""
        kinds={layers.data['acciones'].get(v,[''])[0] for v in self.actions.values()}
        if self.layer and self.layer not in PAGES and 'metronomo' in kinds and not practice.on:
            practice.rising='subida' in kinds

    def remember(self):
        """Guarda la última ventana al frente que tiene una capa propia."""
        window=front_window()
        if not window or window==self.seen:
            return
        app=foreground()
        if not app or front_window()!=window:
            return
        self.seen=window
        name=layers.app_layer(app)
        if name:
            self.last_app=(name,window)

    def way_back(self):
        """Tecla del menú libre por falta de capa y la capa de app a la que puede volver."""
        if self.layer not in PAGES or self.layer_sim:
            return None,None
        key=next((k for k,v in layers.data[PAGES[self.layer]].items() if v==APP and self.actions.get(k)==FREE),None)
        if self.last_app and (self.last_app[0] not in layers.data['capas'] or not is_open(self.last_app[1])):
            self.last_app=None
        return key,self.last_app if key else None

    def come_back(self):
        """Abre la capa solo cuando su app ya está al frente. Si no llega, avisa y no envía nada."""
        name,until=self.returning
        if self.layer not in PAGES:
            self.returning=None
        elif name in layers.available(front_place()):
            self.returning=None
            self.set_layer(name)
        elif time.monotonic()>=until:
            self.returning=None
            self.notice=(f'No se pudo volver a {name}','Pasa a esa ventana y toca el número otra vez',time.monotonic()+4)
            self.layer_until=time.monotonic()+layers.seconds(self.layer)
            self.info.config(text=self.notice[0])

    def bring(self,name,window):
        raise_window(window)
        self.returning=(name,time.monotonic()+1)
        self.layer_until=time.monotonic()+layers.seconds(self.layer)
        self.come_back()

    def go_to(self,name):
        """Trae al frente la aplicación de esa capa. Si no está abierta, avisa y no la abre."""
        window=find_window(lambda app:name in layers.available(app))
        if window:
            self.bring(name,window)
            return
        self.layer_until=time.monotonic()+layers.seconds(self.layer)
        self.notice=(f'{layers.owner(name)} · Sin ventana abierta','Deja el video en la pestaña a la vista' if '#youtube' in layers.apps(name) else
                     'Ábrela y toca el número otra vez',time.monotonic()+4)
        self.info.config(text=self.notice[0])

    def leave(self):
        """Cambió la app al frente. Una capa fija vuelve sola cuando vuelva su app."""
        name=self.layer
        self.set_layer(None)
        self.kept=name if layers.pinned(name) else None

    def follow(self):
        """Suelta o retoma una capa fija de app según la ventana al frente."""
        name=self.layer or self.kept
        if self.layer_sim or not layers.pinned(name) or not layers.data['capas'][name]['app']:
            self.kept=None
            return
        app=front_place()
        if self.layer and app and name not in layers.available(app):
            self.leave()
        elif not self.layer and not self.held and not self.pending and name in layers.available(app):
            self.kept=None
            self.set_layer(name)
            self.layer_until=time.monotonic()

    def flush(self):
        # El 0 simple espera a que venza el doble toque y conserva su acción.
        if self.pending:
            simulate=self.pending[1]
            self.pending=None
            self.act('0',simulate)

    def open_menu(self,simulate,page=MENU):
        self.mark('0',simulate)
        self.kept=None
        self.layer_sim=simulate
        self.layer_app=None if simulate else front_place()
        self.set_layer(page)

    def press(self,key,simulate=False,when=None,slack=.05):
        # El doble toque se mide con la hora del toque. La app puede procesarlo tarde.
        now=time.monotonic()
        when=now if when is None else when
        self.tapped=when
        closed,self.closed=self.closed,None
        if self.held:
            self.act(key,simulate)
        elif self.layer:
            if key=='0' and self.layer==MENU:
                self.closed=(when,simulate)
            self.press_layer(key,simulate)
        elif key=='0' and closed and closed[1]==simulate and when-closed[0]<=layers.data['doble_ms']/1000:
            # El menú se cierra con un 0. Otro seguido abre la segunda página.
            self.open_menu(simulate,MORE)
        elif key=='0' and layers.available(None if simulate else front_place()):
            limit=layers.data['doble_ms']/1000
            if self.pending and self.pending[1]==simulate and when-self.pending[0]<=limit:
                self.pending=None
                self.open_menu(simulate)
            else:
                self.flush()
                self.pending=(when,simulate,now+limit+slack)
        else:
            self.flush()
            self.act(key,simulate)

    def press_layer(self,key,simulate):
        self.returning=None
        if not self.layer_sim:
            # Un atajo de REAPER en otra app podría escribir letras o recargar una página.
            self.layer_app=front_place()
            if self.layer in PAGES:
                self.actions=layers.actions(self.layer,self.layer_app)
            elif self.layer not in layers.available(self.layer_app):
                self.leave()
                self.info.config(text='Cambió la app al frente. Capa cerrada sin enviar.')
                return
        if key=='0':
            self.mark(key,simulate)
            self.set_layer(None if self.layer==MENU else MENU)
            return
        action=self.actions.get(key,FREE)
        if self.layer in PAGES:
            self.mark(key,simulate)
            if self.layer==PLACES and action!=FREE and not simulate and not self.layer_sim and action not in layers.available(self.layer_app):
                self.go_to(action)
            elif action in layers.data['capas'] or action==PLACES:
                self.set_layer(action)
            elif layers.data['acciones'].get(action,[''])[0]=='parar' and not practice.running():
                # Sin nada en marcha es una tecla libre.
                self.layer_until=time.monotonic()+layers.seconds(self.layer)
            elif action!=FREE:
                self.set_layer(None)
                self.act(key,simulate,action)
            elif not simulate and key==(back:=self.way_back())[0] and back[1]:
                name,window=back[1]
                self.bring(name,window)
            elif not simulate and layers.data[PAGES[self.layer]].get(key)==APP:
                # Con el nombre a la vista se sabe qué ventana está al frente y qué poner en capas.json.
                self.layer_until=time.monotonic()+layers.seconds(self.layer)
                self.notice=('Sin capa para esta app','Al frente: '+(f'{program_name(self.layer_app)} ({self.layer_app})' if self.layer_app else 'ninguna ventana'),time.monotonic()+4)
                self.info.config(text=f'{self.notice[0]}. {self.notice[1]}')
            return
        if action in layers.data['repetir'] or action==FREE:
            if action!=FREE:
                self.flash=(key,time.monotonic()+.25)
            if not layers.pinned(self.layer):
                self.layer_until=time.monotonic()+layers.seconds(self.layer)
            self.act(key,simulate,action)
        elif layers.pinned(self.layer):
            self.flash=(key,time.monotonic()+.25)
            self.layer_until=time.monotonic()
            self.act(key,simulate,action)
        else:
            # Se cierra antes de enviar para no salir en un recorte de pantalla.
            self.set_layer(None)
            self.act(key,simulate,action)

    def update_hud(self):
        if not self.hud:
            return
        now=time.monotonic()
        if stop.is_set():
            self.hud.hide()
        elif self.held:
            name=self.actions.get(self.last,'')
            self.hud.show(f'{LABELS.get(name,name)} · {max(0,int(self.until-now)+1)} s',
                          f'Repite Num {self.last} para soltar las teclas',
                          icon=simbolos.ACTIONS.get(name,simbolos.DEFAULT),left=(self.until-now)/45)
        elif self.notice and now<self.notice[2]:
            # La ventana mini suele estar oculta: el motivo se ve en el aviso.
            self.hud.show(*self.notice[:2],icon='triangle-alert',color=simbolos.AMBER,left=(self.notice[2]-now)/4)
        elif self.layer:
            title={MENU:simbolos.MENU_TITLE,MORE:MORE}.get(self.layer) or self.layer
            if self.layer=='NUX' and self.pedal_state:
                slot,name=self.pedal_name or (None,'')
                title=('' if name and slot==self.pedal_state[0] else 'NUX · ')+nux.describe(
                    self.pedal_state,name if slot==self.pedal_state[0] else '')
            icon,color=layers.look(self.layer)
            looks,cells=layers.looks(self.layer,self.actions),self.actions
            key,back=self.way_back()
            if back:
                icon_back,color_back=layers.look(back[0])
                cells=cells|{key:back[0]}
                looks[key]=dict(icono=icon_back,color=color_back,texto=f'Ir a {back[0]}')
            elif key and self.layer_app:
                looks[key]=dict(texto=program_name(self.layer_app))
            for k,v in self.actions.items() if self.layer in PAGES else ():
                if layers.data['acciones'].get(v,[''])[0]=='parar':
                    going=practice.running()
                    looks[k]=looks.get(k,{})|dict(texto=going)
                    if not going:
                        cells=cells|{k:FREE}
            active=self.flash[0] if self.flash and now<self.flash[1] else None
            slot=pedal.last() if self.layer=='NUX' else None
            if slot is not None:
                for key,name in self.actions.items():
                    if layers.data['nux'].get(name,[''])[0]=='volver':
                        looks[key]=looks.get(key,{})|dict(texto=f'Volver a {nux.label(slot)}')
            if self.layer in ('Práctica','Entrenador'):
                title=practice.describe()
                for k,v in self.actions.items():
                    if layers.data['acciones'].get(v)==['metronomo','compas']:
                        looks[k]=looks.get(k,{})|dict(cifra=practice.meter())
                if self.layer=='Entrenador':
                    # Quedan a la vista los compases y la meta elegidos.
                    for k,v in self.actions.items():
                        if layers.data['acciones'].get(v) in (['subida',practice.bars],['meta',practice.goal]):
                            looks[k]=looks.get(k,{})|dict(marcada=True)
                if practice.on and not active:
                    active=next((k for k,v in self.actions.items() if v=='Metrónomo'),None)
            if self.layer=='NUX' and self.pedal_state and not active:
                # La escena en uso queda marcada.
                active=next((k for k,v in self.actions.items() if v==f'Escena {self.pedal_state[1]}'),None)
            if layers.pinned(self.layer) and now>=self.layer_until:
                # Fija: queda una barra chica y muestra lo último que se tocó.
                name=self.actions.get(self.last) if self.flash and now<self.flash[1]+1.5 else None
                self.hud.show(title,LABELS.get(name,name) or 'Fija · El 0 vuelve al menú',icon=icon,color=color)
                return
            self.hud.show(title,layers.sibling(self.layer,self.layer_app),cells,active,icon,color,(self.layer_until-now)/layers.seconds(self.layer),looks)
        else:
            self.hud.hide()

    def mark(self,key,simulate):
        self.sequence=getattr(self,'sequence',0)+1
        self.simulated=simulate
        self.last=key
        self.notice=None

    def chord(self,keys):
        try:
            for v in keys:
                self.held.append(v)
                keyevent(v)
        finally:
            self.release()

    def run_action(self,kind,value):
        """Ejecuta una acción de capa y devuelve el resultado para mostrar."""
        if kind=='enlace':
            acciones.open_link(value)
            return 'Enlace abierto'
        if kind=='acceso':
            acciones.open_shortcut(value)
            return 'Abierto'
        if kind=='rutina':
            failed=[]
            for step in value:
                try:
                    if step in layers.data['nux']:
                        pedal.send(*layers.data['nux'][step])
                    elif step in cfg['programas']:
                        self.launch(step)
                    else:
                        self.run_action(*layers.data['acciones'][step])
                except (OSError,ValueError,RuntimeError):
                    failed.append(step)
            if failed:
                raise ValueError('No abrió: '+', '.join(failed))
            return 'Rutina lista'
        if kind=='terminal':
            acciones.open_terminal(layers.data['carpeta'],value)
            return 'PowerShell abierto'
        if kind in ('tempo','tiempo','metronomo','subida','meta','parar'):
            result=practice.run(kind,value,self.tapped)
            state.set(practica=practice.saved())
            self.tune()
            return result
        if kind=='hoja':
            # Dibujar todas las capas toma alrededor de un segundo: va aparte para no frenar las teclas.
            threading.Thread(target=self.open_sheet,daemon=True).start()
            return 'Abriendo todas las capas'
        if kind=='texto':
            acciones.type_text(acciones.fill(value),user)
            return 'Texto escrito'
        if kind=='pedido':
            return self.ask(value)
        if kind=='pasos':
            for i,keys in enumerate(value):
                if i:
                    time.sleep(.15)
                self.chord(keys)
            return 'Atajos enviados'
        name=acciones.meeting(foreground(),front_title())
        if not name:
            raise ValueError('Pon la reunión al frente')
        if name not in value:
            raise ValueError(f'{name} no tiene este atajo')
        self.chord(value[name])
        return f'Enviado a {name}'

    def ask(self,text):
        """Escribe un pedido y lo envía, solo con una IA al frente."""
        window=front_window()
        name=acciones.assistant(foreground(),front_title())
        if not name:
            raise ValueError('Pon Claude, ChatGPT u otra IA al frente')
        acciones.type_text(acciones.fill(text),user)
        time.sleep(.15)
        if front_window()!=window:
            raise ValueError('Cambió la ventana. Quedó escrito, sin Enter')
        self.chord([13])
        return f'Enviado a {name}'

    def launch(self,name):
        exe=Path(os.path.expandvars(cfg['programas'][name]))
        if not exe.is_file() or exe.suffix.lower()!='.exe':
            raise ValueError('Revisa la ruta de '+name+' en perfiles.json')
        subprocess.Popen([str(exe)])

    def act(self,key,simulate=False,action=None):
        self.sequence=getattr(self,'sequence',0)+1
        self.simulated=simulate
        self.notice=None
        if self.held:
            self.release()
            return
        self.last=key
        for k,pad in self.buttons.items():
            pad.selected=k==key
            pad.paint()
        action=action or self.actions.get(key,'Libre')
        if action=='Cambiar perfil':
            self.mode.set('Música' if self.profile=='Trabajo' else 'Trabajo')
            self.redraw()
        if simulate:
            self.info.config(text=f'Prueba · Num {key}   /   {action}')
            return
        self.info.config(text=f'Num {key}   /   {action}')
        kind=layers.data['acciones'].get(action,[''])[0]
        if (action in cfg['mantener'] or action in cfg['atajos'] or action in layers.data['atajos'] or
                kind in (*acciones.WRITES,'pasos','reunion')) and shielded():
            self.notice=('Puede que no llegue','Esta ventana está abierta como administrador',time.monotonic()+4)
        if action in cfg['mantener']:
            if key=='7' and 161 in cfg['mantener'][action]:
                self.reserve_home(True)
                self.home_reserved=True
            self.until=time.monotonic()+45
            for v in cfg['mantener'][action]:
                self.held.append(v)
                keyevent(v)
            self.info.config(text=f'Num {key} · {LABELS.get(action,action)} · Repite para soltar (45 s)')
        elif action in cfg['atajos'] or action in layers.data['atajos']:
            self.chord(cfg['atajos'].get(action) or layers.data['atajos'][action])
            self.info.config(text=f'Num {key} · {LABELS.get(action,action)} · Atajo enviado')
        elif action in layers.data['nux']:
            pedal.send(*layers.data['nux'][action])
        elif action in layers.data['acciones']:
            try:
                result=self.run_action(*layers.data['acciones'][action])
            except (OSError,ValueError,RuntimeError) as e:
                result=f'No enviado: {e}'
                self.notice=(f'{action} · No enviado',str(e),time.monotonic()+4)
                self.update_hud()
            self.info.config(text=f'Num {key} · {action} · {result}')
        elif action in cfg['programas']:
            try:
                self.launch(action)
            except (OSError,ValueError) as e:
                self.info.config(text=f'Num {key} · {e}')
                self.notice=(f'{action} · No abrió','Revisa su ruta en perfiles.json',time.monotonic()+4)
                self.update_hud()

    def resize_hud(self):
        if self.hud:
            self.hud.size=1.3 if state['grande'] else 1
        if self.tray:
            self.tray.large=state['grande']

    def open_sheet(self):
        try:
            os.startfile(hoja.save(layers,ROOT/'preview'/'capas.png'))
        except OSError as exc:
            if self.tray:
                self.tray.notify(f'No se pudo abrir la hoja: {exc}')

    def tray_command(self,name):
        if name=='alternar':
            # El aviso del micrófono se acepta una vez. Después alcanza un clic.
            self.switch(confirmed=state['aceptado'])
        elif name=='abrir':
            self.open_viewer()
        elif name=='mini':
            if self.viewer and self.viewer.poll() is None:
                self.handle_view('mini','')
            self.r.deiconify()
            self.r.lift()
        elif name=='grande':
            state.set(grande=not state['grande'])
            self.resize_hud()
            self.notice=('Aviso '+('grande' if state['grande'] else 'normal'),'Así se verá de ahora en adelante',time.monotonic()+4)
        elif name=='hoja':
            # Tarda unos segundos: en otro hilo no frena el numpad.
            threading.Thread(target=self.open_sheet,daemon=True).start()
        elif name=='revisar':
            items=revision.collect(cfg,layers.data,bool(win32api.GetKeyState(144)&1),pedal.load,autostart())
            items.insert(0,(not (layers.error or layers.warning),'Tus capas',layers.error or layers.warning))
            messagebox.showinfo('Mini Numpad L99 · Revisar accesos',revision.report(items,not stop.is_set()))
        elif name=='reiniciar':
            # La copia nueva carga primero y después cierra esta. Si no puede abrir, esta sigue.
            try:
                subprocess.Popen([str(marca.executable()),str(ROOT/'botonera.py'),'--reiniciar'],cwd=ROOT)
            except OSError as exc:
                registro.write(exc)
                self.tray.notify('No se pudo reiniciar. Abre Iniciar.cmd.')
        elif name=='inicio':
            on=not autostart()
            try:
                set_autostart(on)
            except OSError as exc:
                registro.write(exc)
            done=autostart()==on
            self.tray.notify(('Se abrirá con Windows.' if on else 'Ya no se abrirá con Windows.') if done else
                             'Windows no permitió el cambio. Revisa Configuración > Aplicaciones > Inicio.')

    def failed(self,error):
        """Suelta las teclas y muestra el error. Si se repite, avisa una vez por minuto."""
        text,now=registro.explain(error),time.monotonic()
        if text!=self.fault[0] or now-self.fault[1]>=60:
            self.fault=text,now
            registro.write(error)
            self.notice=('Algo falló',text,now+6)
        self.release()
        self.info.config(text=text)

    def watch_files(self):
        """Avisa una vez si un git pull dejó archivos más nuevos que esta copia."""
        now=time.monotonic()
        if self.tray and now>=self.next_look:
            self.next_look=now+60
            if outdated(psutil.Process().create_time()):
                self.next_look=float('inf')
                self.tray.notify('Hay una versión nueva. Clic derecho en este ícono y Reiniciar para usarla.')

    def watch_lock(self):
        """Sin Bloq Num el numpad manda flechas y los atajos callan. Se avisa al apagarse."""
        was,self.lock=self.lock,None if stop.is_set() else bool(win32api.GetKeyState(144)&1)
        if was and self.lock is False:
            self.notice=('Bloq Num apagado','Enciéndelo para usar el Mini Numpad',time.monotonic()+5)

    def tick(self):
        try:
            while self.tray and not self.tray.clicks.empty():
                name=self.tray.clicks.get_nowait()
                if name=='salir':
                    self.close()
                    return
                if name=='revisar':
                    # Una ventana de Windows retiene a quien la abre: aparte, el numpad sigue andando.
                    self.r.after(1,self.tray_command,name)
                else:
                    self.tray_command(name)
            if self.tray:
                self.tray.show(not stop.is_set())
            if self.held and time.monotonic()>=self.until:
                self.release()
            if self.mode.get()=='Auto':
                profile=cfg['ventanas'].get(foreground(),'Trabajo')
                if profile!=self.profile:
                    self.redraw(profile)
            while not events.empty():
                kind,value,*when=events.get_nowait()
                if kind=='error':
                    self.disable()
                    self.info.config(text=value)
                    if self.tray:
                        self.tray.notify(value+'. El Mini Numpad quedó apagado.')
                elif kind=='nux':
                    text,state=value
                    self.pedal_state=state or self.pedal_state
                    self.info.config(text='NUX   /   '+text)
                    if not state and text!='Afinador enviado':
                        # Un fallo o una acción sin efecto se ve en el aviso, no solo en la ventana.
                        self.notice=('NUX',text,time.monotonic()+4)
                elif kind=='nombre':
                    self.pedal_name=value
                elif kind=='visor':
                    # No abrió con el ejecutable propio. Se usa el de Python.
                    self.viewer_exe=str(Path(sys.executable).with_name('pythonw.exe'))
                    self.open_viewer()
                elif kind=='ok':
                    self.info.config(text='Activo · Los clics siguen siendo de prueba.')
                    if value:
                        text='Otro programa usa Num '+', '.join(value)
                        self.notice=(text,'Los demás números funcionan',time.monotonic()+6)
                        if self.tray:
                            self.tray.notify(text+'. Los demás números funcionan.')
                elif not stop.is_set():
                    key,mods=value
                    late=time.monotonic()-when[0]>LATE if when else False
                    # Un toque que esperó demasiado iría a otra ventana. Soltar teclas sí se atiende siempre.
                    if self.held or not mods and not late:
                        self.press(key,False,*when)
            self.watch_lock()
            self.watch_files()
            if not stop.is_set():
                self.remember()
            if self.returning:
                self.come_back()
            minutes=practice.finished()
            if minutes:
                self.notice=('Tiempo cumplido',f'Pasaron {minutes} minutos',time.monotonic()+8)
                if self.tray:
                    self.tray.notify(f'Tiempo cumplido: {minutes} minutos.')
            now=time.monotonic()
            if (self.layer or self.kept) and not self.returning:
                self.follow()
            if self.layer and now>=self.layer_until and not layers.pinned(self.layer):
                self.set_layer(None)
            elif self.layer in PAGES and not self.layer_sim:
                # El menú sigue a la ventana al frente aunque cambie con el menú abierto.
                app=front_place()
                if app!=self.layer_app:
                    self.layer_app=app
                    self.actions=layers.actions(self.layer,app)
            if self.pending and now>=self.pending[2]:
                self.flush()
            self.update_hud()
            if self.body and self.r.winfo_viewable() and pantalla.window(self.r.winfo_id())!=self.scale:
                # Pasó a un monitor con otra escala.
                self.build()
        except Exception as exc:
            self.failed(exc)
        # Con una capa abierta o un 0 en espera se responde antes. En reposo se consulta menos.
        self.r.after(25 if self.layer or self.pending or self.returning else 65,self.tick)
        try:
            self.update_viewer()
        except Exception as exc:
            self.failed(exc)

    def hide(self):
        """Cerrar la ventana deja la app en la bandeja. Sin bandeja, termina."""
        if self.tray and self.tray.window:
            self.r.withdraw()
        else:
            self.close()

    def close(self):
        self.disable()
        if self.tray:
            self.tray.stop()
        if getattr(self,'viewer',None):
            if not self.outbox.full():
                self.outbox.put_nowait(None)
        self.r.destroy()

def main():
    test,hidden='--prueba' in sys.argv,'--bandeja' in sys.argv
    if not test and not first_instance(not hidden,'--reiniciar' in sys.argv):
        return
    pantalla.declare()
    root=tk.Tk()
    app=App(root)
    if test:
        root.after(150,app.probe)
        root.mainloop()
        return
    app.tray=Tray()
    app.resize_hud()
    if not state['inicio']:
        # Solo la primera vez. Después manda la opción del menú.
        try:
            # Si se desactivó en Windows y se perdió estado.json, se respeta.
            allowed=not blocked()
            if allowed:
                set_autostart(True)
            state.set(inicio=True)
            app.tray.notify(('Se abrirá con Windows. ' if allowed else '')+'Clic en el ícono: apagar o activar. Clic derecho: opciones.')
        except OSError:
            app.tray.notify('No se pudo configurar el inicio con Windows.')
    update_autostart()
    if layers.error or layers.warning:
        # Si queda escondido, parece que las capas se borraron solas.
        app.tray.notify(layers.error or layers.warning)
    accepted=state['aceptado']
    if '--gemelo' in sys.argv or not app.tray.window or not (accepted or hidden):
        if '--mini' not in sys.argv:
            app.open_viewer()
    elif '--mini' not in sys.argv:
        root.withdraw()
    if accepted:
        # Arranca activo, pero solo si ya se aceptó una vez el aviso del micrófono.
        app.switch(confirmed=True)
        if not win32api.GetKeyState(144)&1:
            app.tray.notify('Bloq Num está apagado. Enciéndelo para usar el Mini Numpad.')
        elif not hidden:
            app.tray.notify(('Versión nueva en marcha. ' if first_instance.replaced else '')+
                            'Mini Numpad activo en segundo plano. Clic derecho en el ícono para abrir el gemelo.')
    root.mainloop()

if __name__=='__main__':
    if '--prueba' in sys.argv or not marca.relaunch(ROOT/'botonera.py',sys.argv[1:]):
        main()
