"""AULA L99 para Windows. MCP local por stdio."""
import os, time, textwrap
from datetime import datetime
from pathlib import Path
from threading import Lock
from typing import Literal
import hid, serial, psutil
from serial.tools.list_ports import comports
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageSequence
from mcp.server.fastmcp import FastMCP
import panel_protocol as panel
import rtc_protocol as rtc

ROOT = Path(__file__).resolve().parent
MEDIA, OUT = ROOT/'media', ROOT/'preview'
for folder in MEDIA, OUT:
    folder.mkdir(exist_ok=True)
mcp = FastMCP('AULA L99')
lock = Lock()
slots = {'foto':panel.PHOTO_FRAME_FLASH_BASE, 'fondo':panel.BACKGROUND_FLASH_BASE,
         'gif':panel.GIF_FLASH_BASE}
size = (320,480)

def ports():
    return [p.device for p in comports() if (p.vid,p.pid)==(0xeeef,0x268a)]

def keyboards():
    return [d['path'] for d in hid.enumerate(0xc45,0x800a)
            if d['interface_number']==3 and d['usage_page']==0xff13
            and 'L99' in (d['product_string'] or '').upper()]

def receptores():
    """Receptor 2.4G. Por Bluetooth el teclado usa el mismo VID y PID, y 05AC:024F no es exclusivo del L99."""
    return [d['path'] for d in hid.enumerate(0x5ac,0x24f)
            if d.get('bus_type')!=2 and d['interface_number']==3 and (d['usage_page'],d['usage'])==(0xff60,0x61)
            and '2.4G' in (d['product_string'] or '').upper()]

class SinRespuesta(IOError):
    """El teclado no contestó a la consulta previa. No se escribió la hora ni los datos."""

def guard(kind):
    if os.getenv('L99_'+kind) != '1':
        raise PermissionError(f'Envío desactivado. Revisá L99_{kind} en docs/GUIA.md')

@mcp.tool()
def estado() -> dict:
    """Identifica panel, teclado por cable y permisos sin abrir dispositivos."""
    return dict(panel=ports(),teclados_usb=len(keyboards()),receptores_24g=len(receptores()),
                flash=os.getenv('L99_FLASH')=='1',rtc=os.getenv('L99_RTC')=='1',
                carpeta=str(MEDIA),cpu=psutil.cpu_percent(.15),ram=psutil.virtual_memory().percent)

def source(name):
    path=(MEDIA/name).resolve()
    if path.parent!=MEDIA.resolve() or name!=path.name or ':' in name or not path.is_file():
        raise ValueError('Usá un nombre de archivo de la carpeta media')
    if path.stat().st_size>25_000_000:
        raise ValueError('Máximo 25 MB')
    return path

def upload(data,slot,enviar,preview):
    packets=panel.build_upload(data,slots[slot])
    result=dict(destino=slot,bytes=len(data),paquetes=len(packets),enviado=False,preview=str(preview))
    if not enviar:
        return result
    guard('FLASH')
    with lock:
        devices=ports()
        if len(devices)!=1 or len(keyboards())!=1:
            raise RuntimeError('Conectá un único L99 por USB')
        with serial.Serial(devices[0],115200,timeout=.5,write_timeout=3) as port:
            port.reset_input_buffer()
            for i,msg in enumerate(packets,1):
                if port.write(msg)!=len(msg):
                    raise IOError(f'Escritura incompleta en paquete {i}')
                port.flush()
                reply=port.read(panel.REPLY_MIN)
                deadline=time.monotonic()+.6
                while not panel.is_ack(msg[4],reply):
                    if time.monotonic()>deadline or len(reply)>=256:
                        raise IOError(f'Sin confirmación en paquete {i}. Revisá el panel antes de continuar.')
                    reply+=port.read(max(1,port.in_waiting))
    return dict(result,enviado=True)

def still(im,destino,enviar):
    if destino not in ('foto','fondo'):
        raise ValueError('Destino inválido')
    out=OUT/(destino+'.png')
    im.save(out)
    return upload(panel.build_image_file(im.tobytes()),destino,enviar,out)

def resize(im,modo):
    if modo=='ajustar':
        return ImageOps.pad(im,size,color='black')
    return ImageOps.fit(im,size)

@mcp.tool()
def mostrar_imagen(archivo:str,destino:Literal['foto','fondo']='foto',enviar:bool=False,modo:Literal['ajustar','rellenar']='rellenar')->dict:
    """Prepara una imagen de media a 320x480. Enviar reemplaza el slot flash elegido."""
    with Image.open(source(archivo),formats=['PNG','JPEG','WEBP']) as im:
        return still(resize(ImageOps.exif_transpose(im).convert('RGB'),modo),destino,enviar)

@mcp.tool()
def mostrar_texto(texto:str,titulo:str='AULA L99',destino:Literal['foto','fondo']='foto',enviar:bool=False)->dict:
    """Crea una tarjeta local. Enviar reemplaza el slot flash elegido."""
    im=Image.new('RGB',size,'#101c28')
    d=ImageDraw.Draw(im)
    def font(n):
        return ImageFont.truetype('segoeuib.ttf',n)
    if not texto.strip() or len(texto)>300 or len(titulo)>24:
        raise ValueError('Usá un título de hasta 24 caracteres y entre 1 y 300 caracteres de texto')
    d.rounded_rectangle((22,26,40,44),5,fill='#62efc8')
    d.text((51,35),titulo,anchor='lm',font=font(16),fill='#62efc8')
    if d.textlength(titulo,font=font(16))>248:
        raise ValueError('Acortá el título')
    for n in range(36,13,-1):
        lines=[]
        for line in texto.splitlines():
            lines+=textwrap.wrap(line,width=max(8,int(470/n))) or ['']
        body='\n'.join(lines)
        box=d.multiline_textbbox((0,0),body,font=font(n),spacing=6)
        if box[2]<=276 and box[3]<=320:
            break
    else:
        raise ValueError('El texto no cabe en pantalla')
    d.multiline_text((22,75),body,fill='#f4f7ff',font=font(n),spacing=6)
    d.line((22,417,298,417),fill='#395163')
    d.text((22,432),datetime.now().strftime('%d / %m     %H:%M'),font=font(17),fill='#abc3da')
    return still(im,destino,enviar)

@mcp.tool()
def subir_gif(archivo:str,intervalo_ms:int=100,enviar:bool=False,modo:Literal['ajustar','rellenar']='rellenar')->dict:
    """Prepara GIF de media con intervalo uniforme. Enviar reemplaza la animación de la flash."""
    if not 10<=intervalo_ms<=2500:
        raise ValueError('Intervalo de 10 a 2500 ms')
    frames=[]
    with Image.open(source(archivo),formats=['GIF']) as im:
        if im.width*im.height>4000000:
            raise ValueError('Reducí la resolución del GIF')
        for frame in ImageSequence.Iterator(im):
            if len(frames)>=panel.MAX_GIF_FRAMES:
                raise ValueError('Usá hasta 200 cuadros')
            frames.append(resize(frame.convert('RGB'),modo))
    if len(frames)<2:
        raise ValueError('Se requieren dos cuadros como mínimo')
    data=panel.build_gif_blob([f.tobytes() for f in frames],*size,delay=[round(intervalo_ms/10)]*len(frames),dither=True)
    if len(data)>panel.VENDOR_MAX_GIF_BLOB_BYTES:
        raise ValueError('Animación demasiado grande')
    out=OUT/'animacion.gif'
    frames[0].save(out,save_all=True,append_images=frames[1:],duration=intervalo_ms,loop=0)
    return upload(data,'gif',enviar,out)

def enviar_24g(sequence):
    """Dos consultas de solo lectura y, si responde un L99, el paquete de hora y datos."""
    paths=receptores()
    if len(paths)!=1:
        raise RuntimeError('No se encontró un único receptor 2.4G del L99')
    dev=hid.device()
    dev.open_path(paths[0])
    try:
        for _ in range(16):
            if not dev.read(rtc.DONGLE_PACKET_SIZE,timeout_ms=1):
                break
        for tx in sequence:
            if dev.write(bytes([rtc.REPORT_ID])+tx.outgoing)<=rtc.DONGLE_PACKET_SIZE:
                raise IOError('Escritura incompleta en '+tx.name)
            reply=bytes(dev.read(rtc.DONGLE_PACKET_SIZE,timeout_ms=1000))
            if not reply and tx.name!='rtc-set':
                raise SinRespuesta('El teclado no responde por 2.4G. Puede estar en reposo o en otro modo.')
            if not rtc.dongle_replies_match(reply,tx.expected_reply):
                raise IOError('Respuesta inesperada en '+tx.name)
    finally:
        dev.close()

def clock(monitor,enviar,via='cable'):
    now=datetime.now()
    if via=='2.4g':
        sequence=rtc.build_dongle_rtc_transfer(now,monitor)
        if enviar:
            guard('RTC')
            with lock:
                enviar_24g(sequence)
        return dict(hora=now.isoformat(timespec='seconds'),paquetes=len(sequence),enviado=enviar)
    sequence=rtc.build_rtc_transfer(now,monitor)
    if enviar:
        guard('RTC')
        with lock:
            paths=keyboards()
            if len(paths)!=1:
                raise RuntimeError('Se requiere un AULA L99 por cable')
            dev=hid.device()
            dev.open_path(paths[0])
            try:
                for tx in sequence:
                    msg=bytes([rtc.REPORT_ID])+tx.outgoing
                    if dev.send_feature_report(msg)!=len(msg):
                        raise IOError(tx.name)
                    time.sleep(rtc.PACKET_GAP_SECONDS)
                    if tx.expect_reply:
                        reply=dev.get_feature_report(rtc.REPORT_ID,rtc.PACKET_SIZE+1)[1:]
                        if len(reply)!=rtc.PACKET_SIZE or reply[:2]!=list(tx.outgoing[:2]) or not reply[rtc.ACK_OFFSET]&rtc.ACK_FLAG:
                            raise IOError('Respuesta inesperada en '+tx.name)
                        time.sleep(rtc.PACKET_GAP_SECONDS)
            finally:
                dev.close()
    return dict(hora=now.isoformat(timespec='seconds'),paquetes=len(sequence),enviado=enviar)

@mcp.tool()
def sync_hora(enviar:bool=False)->dict:
    """Prepara la hora local. Enviar actualiza el reloj por USB y puede limpiar los contadores."""
    return clock(None,enviar)

@mcp.tool()
def set_stats(cpu:int|None=None,gpu:int=0,temp_cpu:int=0,temp_gpu:int=0,ambiente:int=0,
              humedad:int=0,clima:int=0,enviar:bool=False)->dict:
    """Prepara reloj y estadísticas. CPU automática si se omite. Los otros valores son manuales."""
    if cpu is None:
        cpu=round(psutil.cpu_percent(.25))
    if any(not 0<=v<=100 for v in (cpu,gpu,humedad)):
        raise ValueError('Porcentajes entre 0 y 100')
    monitor=rtc.MonitorData(cpu_load=cpu,gpu_load=gpu,cpu_temp=temp_cpu,gpu_temp=temp_gpu,
                            air_temp=ambiente,humidity=humedad,condition=clima)
    return dict(clock(monitor,enviar),cpu=cpu,gpu=gpu,humedad=humedad)

if __name__=='__main__':
    mcp.run(transport='stdio')
