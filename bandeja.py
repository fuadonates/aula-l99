"""Ícono junto al reloj, inicio con Windows y estado recordado del Mini Numpad."""
import json, os, queue, subprocess, sys, threading
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CLASS='AulaL99Bandeja'
RUN=r'Software\Microsoft\Windows\CurrentVersion\Run'
NAME='AULA L99'
WM_TRAY,WM_SHOW,WM_NOTE,WM_OPEN=0x8001,0x8002,0x8003,0x8004
MENU={1:'alternar',2:'abrir',3:'mini',4:'inicio',5:'salir'}

class State:
    """estado.json queda fuera de Git. Si falta o está dañado, el modo real arranca apagado."""
    def __init__(self,path):
        self.path=path
        self.data=dict(aceptado=False,activo=False,inicio=False)
        try:
            data=json.loads(path.read_text(encoding='utf8'))
            self.data.update({k:data[k] is True for k in self.data if k in data})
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
    return subprocess.list2cmdline([str(Path(sys.executable).with_name('pythonw.exe')),
                                    str(ROOT/'botonera.py'),'--bandeja'])

def autostart():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUN) as key:
            return winreg.QueryValueEx(key,NAME)[0]==command()
    except OSError:
        return False

def set_autostart(on):
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,RUN) as key:
        if on:
            winreg.SetValueEx(key,NAME,0,winreg.REG_SZ,command())
        else:
            try:
                winreg.DeleteValue(key,NAME)
            except FileNotFoundError:
                pass

def first_instance(show):
    """Dos copias pelearían por las mismas teclas. La segunda muestra la primera y termina."""
    import win32api, win32event, win32gui
    first_instance.mutex=win32event.CreateMutex(None,False,CLASS)
    if win32api.GetLastError()!=183:
        return True
    window=win32gui.FindWindow(CLASS,None)
    if show and window:
        win32gui.PostMessage(window,WM_OPEN,0,0)
    return False

class Tray:
    """Corre en su hilo. Deja las órdenes en clicks y la botonera las atiende en el suyo."""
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
            wc.lpfnWndProc={WM_TRAY:self.on_tray,WM_SHOW:self.on_show,WM_NOTE:self.on_note,WM_OPEN:self.on_open,
                0x10:lambda h,*a:win32gui.DestroyWindow(h),2:self.on_destroy,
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
                'AULA L99 · Mini Numpad '+('activo' if active else 'apagado'))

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

    def on_restart(self,*args):
        self.shown=None
        return self.on_show()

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
        menu=self.gui.CreatePopupMenu()
        for ident,text,flags in [
                (1,'Apagar Mini Numpad' if self.wanted else 'Activar Mini Numpad',0),(0,'',0x800),
                (2,'Abrir gemelo 3D',0),(3,'Abrir modo mini',0),
                (4,'Iniciar con Windows',8 if self.start_on else 0),(0,'',0x800),(5,'Salir',0)]:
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
