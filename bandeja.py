"""Ícono junto al reloj, inicio con Windows y confirmación guardada del Mini Numpad."""
import json, os, queue, subprocess, sys, threading, time
from pathlib import Path
import psutil
import marca
from marca import NAME

ROOT=Path(__file__).resolve().parent
CLASS='AulaL99Bandeja'
RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'
APPROVED=r'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run'
OLD_NAME='AULA L99'
WM_TRAY,WM_SHOW,WM_NOTE,WM_OPEN,WM_EXIT=0x8001,0x8002,0x8003,0x8004,0x8005
MENU={1:'alternar',2:'abrir',3:'mini',4:'inicio',5:'salir',6:'revisar',7:'hoja',8:'grande',9:'reiniciar'}

class State:
    """estado.json queda fuera de Git. Si falta o está dañado, se vuelve a pedir la confirmación."""
    def __init__(self,path):
        self.path=path
        self.data=dict(aceptado=False,inicio=False,grande=False,capas=True,practica={})
        try:
            data=json.loads(path.read_text(encoding='utf8'))
            self.data.update({k:data[k] is True for k in ('aceptado','inicio','grande','capas') if k in data})
            if isinstance(data,dict) and isinstance(data.get('practica'),dict):
                self.data['practica']=data['practica']
        except (OSError,ValueError,TypeError):
            pass

    def __getitem__(self,key):
        return self.data[key]

    def set(self,**values):
        if all(self.data[k]==v for k,v in values.items()):
            return
        self.data.update(values)
        try:
            temp=self.path.with_suffix('.tmp')
            temp.write_text(json.dumps(self.data),encoding='utf8')
            os.replace(temp,self.path)
        except OSError:
            pass

def command():
    return subprocess.list2cmdline([str(marca.executable()),
                                    str(ROOT/'botonera.py'),'--bandeja'])

def blocked():
    """Desactivada desde el Administrador de tareas o Configuración, aunque la entrada siga."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,APPROVED) as key:
            data=winreg.QueryValueEx(key,NAME)[0]
            # Windows guarda un primer byte par si está activa e impar si no.
            return bool(data) and bool(data[0]&1)
    except OSError:
        return False

def autostart():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN) as key:
            return winreg.QueryValueEx(key,NAME)[0]==command() and not blocked()
    except OSError:
        return False

def set_autostart(on):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN) as key:
        if on:
            winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,command())
            if blocked():
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,APPROVED,0,winreg.KEY_SET_VALUE) as choices:
                    winreg.DeleteValue(choices,NAME)
        else:
            try:
                winreg.DeleteValue(key,NAME)
            except FileNotFoundError:
                pass

def update_autostart():
    """Pasa la entrada anterior al nombre y al ejecutable actuales. Respeta lo elegido en Windows."""
    import winreg
    access=winreg.KEY_READ|winreg.KEY_SET_VALUE
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN,0,access) as key:
            for name in (OLD_NAME,NAME):
                try:
                    value=winreg.QueryValueEx(key,name)[0]
                except OSError:
                    continue
                if str(ROOT/'botonera.py').lower() not in str(value).lower():
                    continue
                if name==OLD_NAME:
                    try:
                        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,APPROVED,0,access) as choices:
                            data,kind=winreg.QueryValueEx(choices,name)
                            winreg.SetValueEx(choices,NAME,0,kind,data)
                    except OSError:
                        pass
                winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,command())
                if name==OLD_NAME:
                    winreg.DeleteValue(key,name)
    except OSError:
        pass

def take_turn():
    """Reserva el turno de única copia. Si ya hay otra, suelta el suyo para no retenerlo."""
    import win32api, win32event
    mutex=win32event.CreateMutex(None,False,CLASS)
    if win32api.GetLastError()==183:
        mutex.Close()
        return False
    first_instance.mutex=mutex
    return True

def app_files():
    yield from ROOT.glob('*.py')
    # perfiles.json no cuenta: la app lo guarda al cambiar de equipo.
    yield ROOT/'capas.json'
    for folder in ('visor','iconos'):
        yield from (p for p in (ROOT/folder).rglob('*') if p.is_file())

def outdated(started):
    """La copia abierta es anterior a los archivos, por ejemplo después de un git pull."""
    return any(p.stat().st_mtime>started for p in app_files() if p.exists())

def replace(window,process):
    """Cierra la copia anterior. Primero se lo pide, para que suelte las teclas."""
    import win32api, win32gui
    win32gui.PostMessage(window,WM_EXIT,0,0)
    try:
        process.wait(4)
    except psutil.TimeoutExpired:
        # Las versiones anteriores a este mensaje no lo entienden.
        if 'botonera.py' not in ' '.join(process.cmdline()):
            return False
        process.kill()
        process.wait(4)
        for vk in range(160,166):
            # Mayús, Ctrl y Alt: no deben quedar pulsadas si la voz estaba activa.
            win32api.keybd_event(vk,0,(1 if vk in (163,165) else 0)|2,0)
    for _ in range(20):
        if take_turn():
            return True
        time.sleep(.1)
    return False

def first_instance(show,force=False):
    """Dos copias pelearían por las mismas teclas. La segunda muestra la primera y termina.

    Si la primera quedó con una versión anterior de los archivos, o con force, la reemplaza.
    """
    import win32gui, win32process
    first_instance.replaced=False
    if take_turn():
        return True
    window=win32gui.FindWindow(CLASS,None)
    if not show or not window:
        return False
    try:
        process=psutil.Process(win32process.GetWindowThreadProcessId(window)[1])
        if force or outdated(process.create_time()):
            first_instance.replaced=replace(window,process)
            return first_instance.replaced
    except psutil.NoSuchProcess:
        # Se cerró mientras tanto.
        return take_turn()
    except (psutil.Error,OSError,ValueError):
        pass
    win32gui.PostMessage(window,WM_OPEN,0,0)
    return False
first_instance.replaced=False

class Tray:
    """Corre en su hilo. Deja las órdenes en clicks y la botonera las atiende en el suyo."""
    large=False
    def __init__(self):
        self.clicks=queue.Queue()
        self.active=False
        self.wanted=None
        self.shown=None
        self.start_on=False
        self.note=''
        self.window=None
        self.skip=False
        self.ready=threading.Event()
        threading.Thread(target=self.run,daemon=True).start()
        self.ready.wait(3)

    def run(self):
        import win32api, win32gui
        try:
            self.api,self.gui=win32api,win32gui
            wc=win32gui.WNDCLASS()
            wc.lpszClassName=CLASS
            wc.hInstance=win32api.GetModuleHandle(None)
            # Explorer avisa con TaskbarCreated cuando la barra aparece o se reinicia.
            wc.lpfnWndProc={WM_TRAY:self.on_tray,WM_SHOW:self.on_show,WM_NOTE:self.on_note,WM_OPEN:self.on_open,WM_EXIT:self.on_exit,
                0x10:self.on_close,2:self.on_destroy,
                win32gui.RegisterWindowMessage('TaskbarCreated'):self.on_restart}
            win32gui.RegisterClass(wc)
            self.icons=[win32gui.LoadImage(0,str(ROOT/'iconos'/f'{n}.ico'),1,0,0,0x10|0x40)
                        for n in ('apagado','activo')]
            self.window=win32gui.CreateWindow(CLASS,NAME,0,0,0,0,0,0,0,wc.hInstance,None)
        except Exception:
            self.window=None
        self.ready.set()
        if self.window:
            win32gui.PumpMessages()

    def show(self,active):
        """Se llama seguido. Reintenta hasta que la barra de tareas acepte el ícono."""
        self.wanted=active
        if self.window and self.shown!=active:
            self.gui.PostMessage(self.window,WM_SHOW,0,0)

    def notify(self,text):
        self.note=text
        if self.window:
            self.gui.PostMessage(self.window,WM_NOTE,0,0)

    def stop(self):
        if self.window:
            self.gui.PostMessage(self.window,0x10,0,0)

    def data(self,active,flags=7):
        return (self.window,1,flags,WM_TRAY,self.icons[bool(active)],
                NAME+' · '+('activo' if active else 'apagado'))

    def on_show(self,*args):
        active=self.wanted
        if active==self.shown:
            return 0
        try:
            self.gui.Shell_NotifyIcon(0 if self.shown is None else 1,self.data(active))
            self.shown=active
        except self.gui.error:
            self.shown=None
        return 0

    def on_note(self,*args):
        self.wanted=bool(self.wanted)
        self.on_show()
        try:
            self.gui.Shell_NotifyIcon(1,(*self.data(self.wanted,0x17),self.note,10,NAME))
        except self.gui.error:
            pass
        return 0

    def on_open(self,*args):
        self.clicks.put('abrir')
        return 0

    def on_exit(self,*args):
        self.clicks.put('salir')
        return 0

    def on_restart(self,*args):
        self.shown=None
        return self.on_show()

    def on_close(self,window,*args):
        # Windows espera un número. Sin él, cada cierre dejaba un TypeError en el registro.
        self.gui.DestroyWindow(window)
        return 0

    def on_destroy(self,*args):
        try:
            self.gui.Shell_NotifyIcon(2,(self.window,1))
        except self.gui.error:
            pass
        self.gui.PostQuitMessage(0)
        return 0

    def on_tray(self,window,message,wparam,event):
        if event==0x203:
            # El segundo clic de un doble clic no debe deshacer el primero.
            self.skip=True
        elif event==0x202:
            if not self.skip:
                self.clicks.put('alternar')
            self.skip=False
        elif event==0x205:
            self.menu()
        return 0

    def menu(self):
        # Pudo cambiar en Windows desde la última vez.
        self.start_on=autostart()
        menu=self.gui.CreatePopupMenu()
        for ident,text,flags in [
                (1,'Apagar Mini Numpad' if self.wanted else 'Activar Mini Numpad',0),(0,'',0x800),
                (2,'Abrir gemelo 3D',0),(3,'Abrir modo mini',0),
                (7,'Ver todas las capas',0),(6,'Revisar accesos',0),
                (8,'Aviso grande',8 if self.large else 0),(4,'Iniciar con Windows',8 if self.start_on else 0),(0,'',0x800),(9,'Reiniciar',0),(5,'Salir',0)]:
            self.gui.AppendMenu(menu,flags,ident,text)
        try:
            # Sin foco, el menú no se cierra al hacer clic afuera.
            self.gui.SetForegroundWindow(self.window)
        except self.gui.error:
            pass
        try:
            chosen=self.gui.TrackPopupMenu(menu,0x100|0x80|2,*self.gui.GetCursorPos(),0,self.window,None)
            self.gui.PostMessage(self.window,0,0,0)
        finally:
            self.gui.DestroyMenu(menu)
        if chosen in MENU:
            self.clicks.put(MENU[chosen])
