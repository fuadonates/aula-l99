"""Escala de pantalla en Windows. Sin declararla, el sistema estira las ventanas y se ven borrosas."""
import ctypes as ct
from ctypes import wintypes as w

class Info(ct.Structure):
    _fields_=[('size',w.DWORD),('monitor',w.RECT),('work',w.RECT),('flags',w.DWORD)]

def declare():
    """Pide la resolución real de cada monitor. Va antes de crear la primera ventana."""
    # Windows 10 1703 o posterior, Windows 8.1 y versiones anteriores.
    for library,function,value in (('user32','SetProcessDpiAwarenessContext',ct.c_void_p(-4)),
                                   ('shcore','SetProcessDpiAwareness',2),('user32','SetProcessDPIAware',None)):
        try:
            result=getattr(ct.WinDLL(library),function)(*([] if value is None else [value]))
        except (AttributeError,OSError):
            continue
        # SetProcessDpiAwareness devuelve 0 si funcionó. Las otras dos, distinto de 0.
        if (result==0)==(library=='shcore'):
            return True
    return False

def scale(monitor):
    """1 al 100 %, 1.5 al 150 %."""
    x,y=ct.c_uint(96),ct.c_uint(96)
    try:
        if ct.WinDLL('shcore').GetDpiForMonitor(w.HMONITOR(monitor),0,ct.byref(x),ct.byref(y)):
            return 1
    except (AttributeError,OSError):
        return 1
    return x.value/96

def room():
    """Ancho y alto libres del monitor principal, sin la barra de tareas y en medidas al 100 %."""
    api,area=ct.WinDLL('user32'),w.RECT()
    if not api.SystemParametersInfoW(0x30,0,ct.byref(area),0):
        raise OSError('Sin medidas de pantalla')
    # Las dos medidas dependen de si este proceso declaró la escala: juntas siempre calzan.
    dpi=api.GetDpiForSystem()
    return (area.right-area.left)*96//dpi,(area.bottom-area.top)*96//dpi

def front():
    """Escala del monitor de la ventana al frente y sus bordes: izquierda, arriba, derecha y abajo."""
    api=ct.WinDLL('user32')
    api.GetForegroundWindow.restype=w.HWND
    api.MonitorFromWindow.restype=w.HMONITOR
    # Sin ventana al frente, o si no está en ninguno, usa el principal.
    monitor=api.MonitorFromWindow(w.HWND(api.GetForegroundWindow()),1)
    info=Info(ct.sizeof(Info))
    api.GetMonitorInfoW(w.HMONITOR(monitor),ct.byref(info))
    r=info.monitor
    return scale(monitor),(r.left,r.top,r.right,r.bottom)

def window(handle):
    """Escala del monitor donde está la mayor parte de una ventana."""
    api=ct.WinDLL('user32')
    api.MonitorFromWindow.restype=w.HMONITOR
    return scale(api.MonitorFromWindow(w.HWND(handle),2))
