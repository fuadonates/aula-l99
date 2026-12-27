"""Registro local de errores. Sin consola, un fallo de la app no se vería en ninguna parte."""
import ctypes as ct
import json, sys, threading, time, traceback
from pathlib import Path

PATH=Path(__file__).resolve().parent/'preview'/'botonera.log'
LIMIT=200_000

def write(error):
    """Agrega el error con su hora. Al pasar el límite, conserva la mitad más nueva."""
    try:
        PATH.parent.mkdir(exist_ok=True)
        old=PATH.read_bytes() if PATH.exists() else b''
        text=time.strftime('%d-%m-%Y %H:%M:%S ')+''.join(traceback.format_exception(error)).strip()+'\n\n'
        PATH.write_bytes((old[-LIMIT//2:] if len(old)>LIMIT else old)+text.encode('utf8','replace'))
    except OSError:
        pass

def explain(error):
    """Qué pasó y qué hacer, en una frase."""
    if isinstance(error,ImportError):
        return f'Falta un componente ({error.name}). Abre la app con Iniciar.cmd para instalarlo.'
    return str(error) or type(error).__name__

def fatal(kind,error,trace):
    if issubclass(kind,KeyboardInterrupt):
        return
    write(error)
    text=explain(error)
    if isinstance(error,json.JSONDecodeError):
        # Al abrir, el único archivo que se lee sin alternativa es perfiles.json.
        text=f'perfiles.json está dañado en la línea {error.lineno}. Corrígelo o recupéralo desde Git.'
    if sys.stderr:
        traceback.print_exception(error)
    ct.windll.user32.MessageBoxW(None,f'{text}\n\nDetalle en {PATH}','Mini Numpad L99 no pudo abrir',0x10)

def install():
    """Va antes de cargar el resto, para avisar también si falta una biblioteca."""
    sys.excepthook=fatal
    threading.excepthook=lambda args:args.exc_value and write(args.exc_value)
