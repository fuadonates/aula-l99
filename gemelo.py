"""Visor local. Solo recibe estado de la botonera y enumera dispositivos."""
import asyncio
import json
import logging
import sys
import threading
from pathlib import Path

ROOT=Path(__file__).resolve().parent
(ROOT/'preview').mkdir(exist_ok=True)

async def connection():
    import hid
    from serial.tools.list_ports import comports
    from winrt.windows.devices.bluetooth import BluetoothLEDevice, BluetoothConnectionStatus
    from winrt.windows.devices.enumeration import DeviceInformation
    selector=BluetoothLEDevice.get_device_selector_from_connection_status(BluetoothConnectionStatus.CONNECTED)
    names=[]
    try:
        devices=await asyncio.wait_for(DeviceInformation.find_all_async(selector,[]),4)
        names=sorted({d.name for d in devices if 'AULA L99' in d.name.upper()})
    except Exception:
        names=None
    usb=any(d['interface_number']==3 and 'L99' in (d['product_string'] or '').upper()
            for d in hid.enumerate(0x0c45,0x800a))
    ports=[p.device for p in comports() if (p.vid,p.pid)==(0xeeef,0x268a)]
    return dict(bt=names,usb=usb,ports=ports)

def symbols():
    """Fuente de íconos y logos para el editor. La página no puede leer la carpeta iconos."""
    import base64
    import simbolos as s
    def encode(path):
        try:
            return base64.b64encode(path.read_bytes()).decode()
        except OSError:
            return ''
    return dict(font=encode(s.FOLDER/'simbolos.ttf'),codes=s.CODES,actions=s.ACTIONS,layers=s.LAYERS,text=s.TEXT,
        logos=s.LOGOS,white=[*s.WHITE],files={n:encode(s.FOLDER/'logos'/n) for n in set(s.LOGOS.values())},default=s.DEFAULT)

def size():
    """Medida inicial de la ventana. En un portátil al 175 % la de siempre no cabía de alto."""
    import pantalla
    try:
        width,height=pantalla.room()
    except (AttributeError,OSError):
        return 1080,800
    return max(640,min(1080,width-16)),max(480,min(800,height-16))

def run():
    import webview
    class Controls:
        def command(self,cmd,arg=''):
            if isinstance(cmd,str) and isinstance(arg,str) and len(arg)<=2000:
                print('L99:'+json.dumps([cmd,arg]),flush=True)
    width,height=size()
    window=webview.create_window('Mini Numpad L99  |  Gemelo 3D',str(ROOT/'visor/index.html'),
        js_api=Controls(),width=width,height=height,min_size=(640,480),background_color='#e9dcc4')
    closed=threading.Event()
    window.events.closed+=closed.set

    def monitor():
        previous=None
        while not closed.is_set():
            try:
                data=asyncio.run(connection())
                if data!=previous:
                    window.evaluate_js('window.linkState('+json.dumps(data)+')')
                    previous=data
            except Exception:
                if closed.is_set():
                    return
                logging.exception('Conexión')
            closed.wait(4)

    def bridge():
        # La carga inicial de WebView2 en Windows puede tardar más de 20 s.
        while not window.events.loaded.wait(.25):
            if closed.is_set():
                return
        window.evaluate_js('window.symbols('+json.dumps(symbols())+')')
        threading.Thread(target=monitor,daemon=True).start()
        if '--demo' in sys.argv:
            return
        import msvcrt,win32pipe,pywintypes,os
        handle=msvcrt.get_osfhandle(0)
        msvcrt.setmode(0,os.O_BINARY)
        pending=b''
        while not closed.is_set():
            try:
                available=win32pipe.PeekNamedPipe(handle,0)[1]
            except pywintypes.error:
                break
            if not available:
                closed.wait(.04)
                continue
            block=os.read(0,available)
            if not block:
                break
            pending+=block
            while b'\n' in pending:
                line,pending=pending.split(b'\n',1)
                if line.strip()==b'focus':
                    window.restore()
                    window.show()
                else:
                    window.evaluate_js('window.panelState('+json.dumps(json.loads(line))+')')
        if not closed.is_set():
            window.destroy()
    webview.start(bridge,gui='edgechromium',private_mode=True)

if __name__=='__main__':
    logging.basicConfig(filename=ROOT/'preview/gemelo.log',level=logging.WARNING,encoding='utf8')
    try:
        run()
    except Exception:
        logging.exception('Visor')
        raise
