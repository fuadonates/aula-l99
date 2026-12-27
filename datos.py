"""Datos en vivo para Real-time Data. Sin --enviar solo simula."""
import argparse, json, queue, re, threading, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import httpx, psutil
from PIL import Image, ImageDraw, ImageFont
import server
import rtc_protocol as rtc

AJUSTES=Path(__file__).resolve().parent/'datos.local.json'
GEO='https://geocoding-api.open-meteo.com/v1/search'
CLIMA='https://api.open-meteo.com/v1/forecast'
DIAS='lunes martes miércoles jueves viernes sábado domingo'.split()

def carga_gpu(instancias):
    """Suma los procesos de cada motor y devuelve el motor más ocupado, como el Administrador de tareas."""
    motores=defaultdict(float)
    for nombre,valor in instancias.items():
        motores[re.sub(r'^pid_\d+_','',nombre)]+=valor
    return min(100,round(max(motores.values()))) if motores else None

def leer_gpu():
    """Uso de GPU según Windows, o None si no está disponible. Tarda 1 s."""
    try:
        import win32pdh as pdh
        consulta=pdh.OpenQuery()
        try:
            contador=pdh.AddEnglishCounter(consulta,r'\GPU Engine(*)\Utilization Percentage')
            pdh.CollectQueryData(consulta)
            time.sleep(1)
            pdh.CollectQueryData(consulta)
            return carga_gpu(pdh.GetFormattedCounterArray(contador,pdh.PDH_FMT_DOUBLE))
        finally:
            pdh.CloseQuery(consulta)
    except Exception:
        return None

def pedir(url,**params):
    r=httpx.get(url,params=params,timeout=8)
    r.raise_for_status()
    return r.json()

def buscar_ciudad(nombre):
    lugares=pedir(GEO,name=nombre,count=1,language='es').get('results')
    if not lugares:
        raise ValueError(f'No se encontró la ciudad {nombre}')
    l=lugares[0]
    return dict(ciudad=', '.join(filter(None,(l['name'],l.get('admin1'),l.get('country')))),
                lat=l['latitude'],lon=l['longitude'])

def leer_clima(lugar):
    actual=pedir(CLIMA,latitude=lugar['lat'],longitude=lugar['lon'],
                 current='temperature_2m,relative_humidity_2m')['current']
    return round(actual['temperature_2m']),round(actual['relative_humidity_2m'])

class Lector:
    """Reúne los datos. El clima se renueva cada 15 min y, si falla, se reintenta al minuto."""
    def __init__(self,lugar=None):
        self.lugar,self.clima,self.vence,self.medido=lugar,None,0,False

    def leer(self):
        gpu=leer_gpu()
        # psutil guarda la lectura anterior por hilo. La primera mide 1 s en este mismo hilo.
        cpu=psutil.cpu_percent(None if self.medido else 1)
        self.medido=True
        if self.lugar and time.monotonic()>=self.vence:
            try:
                self.clima=leer_clima(self.lugar)
                self.vence=time.monotonic()+900
            except (httpx.HTTPError,KeyError,TypeError,ValueError):
                self.clima=None
                self.vence=time.monotonic()+60
        temp,humedad=self.clima or (None,None)
        return dict(cpu=round(cpu),gpu=gpu,temp=temp,humedad=humedad)

def monitor(d):
    """La pantalla no admite un dato vacío: lo que falta viaja como cero."""
    return rtc.MonitorData(cpu_load=d['cpu'],gpu_load=d['gpu'] or 0,
                           air_temp=d['temp'] or 0,humidity=d['humedad'] or 0)

def fuente(n):
    try:
        return ImageFont.truetype('segoeuib.ttf',n)
    except OSError:
        return ImageFont.load_default(n)

def dibujar(d,ahora):
    """Vista aproximada. No es una copia del diseño de fábrica."""
    im=Image.new('RGB',server.size,'#101c28')
    p=ImageDraw.Draw(im)
    def caja(x,y,x2,y2,titulo,valor,color):
        p.rounded_rectangle((x,y,x2,y2),14,fill=color)
        p.text(((x+x2)/2,y+24),titulo,anchor='mm',font=fuente(17),fill='#d7e3f2')
        p.text(((x+x2)/2,(y+y2)/2+14),valor,anchor='mm',font=fuente(34),fill='white')
    def dato(v,unidad):
        return 'sin dato' if v is None else f'{v}{unidad}'
    p.rounded_rectangle((16,20,304,170),14,fill='#1746c4')
    p.text((160,78),f'{ahora:%H:%M:%S}',anchor='mm',font=fuente(54),fill='white')
    p.text((160,136),f'{DIAS[ahora.weekday()]} {ahora:%d/%m/%Y}',anchor='mm',font=fuente(20),fill='white')
    caja(16,186,154,306,'Exterior',dato(d['temp'],' °C'),'#24506b')
    caja(166,186,304,306,'Humedad',dato(d['humedad'],' %'),'#24506b')
    caja(16,322,154,442,'CPU',dato(d['cpu'],' %'),'#22364f')
    caja(166,322,304,442,'GPU',dato(d['gpu'],' %'),'#22364f')
    return im

def ciclo(lector,enviar,cada,salida,parar,via='cable'):
    """Publica cada lectura. Un fallo de envío termina el ciclo. Si el teclado está en reposo espera a la próxima."""
    while not parar.is_set():
        inicio=time.monotonic()
        try:
            d=lector.leer()
            if parar.is_set():
                return
            try:
                server.clock(monitor(d),enviar,via)
            except server.SinRespuesta as e:
                d['aviso']=str(e)
        except Exception as e:
            salida.put(e)
            return
        salida.put(d)
        parar.wait(max(0,cada-(time.monotonic()-inicio)))

def ventana(lector,enviar,cada,via):
    import tkinter as tk
    from PIL import ImageTk
    raiz=tk.Tk()
    raiz.title('AULA L99  |  Datos en vivo')
    raiz.resizable(False,False)
    raiz.configure(bg='#10161e')
    estado=f'Enviando al teclado por {via}' if enviar else 'Simulación. No se envía nada al teclado.'
    aviso=tk.Label(raiz,text='Leyendo datos...',bg='#10161e',fg='#62efc8',wraplength=300,pady=8)
    aviso.pack()
    foto=tk.Label(raiz,bd=0)
    foto.pack()
    salida,parar=queue.Queue(),threading.Event()
    hilo=threading.Thread(target=ciclo,args=(lector,enviar,cada,salida,parar,via))
    datos=None
    def refrescar():
        nonlocal datos
        while not salida.empty():
            nuevo=salida.get()
            if isinstance(nuevo,Exception):
                aviso.configure(text=f'Detenido: {nuevo}',fg='#ff9b8a')
                return
            datos=nuevo
            aviso.configure(text=datos.get('aviso',estado))
        if datos:
            foto.imagen=ImageTk.PhotoImage(dibujar(datos,datetime.now()))
            foto.configure(image=foto.imagen)
        raiz.after(500,refrescar)
    hilo.start()
    refrescar()
    try:
        raiz.mainloop()
    finally:
        # Se espera al hilo para no cortar un envío a la mitad.
        parar.set()
        hilo.join()

def elegir_lugar(ciudad):
    if ciudad is None and AJUSTES.exists():
        return json.loads(AJUSTES.read_text('utf8'))
    if ciudad is None:
        ciudad=input('Ciudad para el clima (Enter para omitir): ')
    if not ciudad.strip():
        return None
    lugar=buscar_ciudad(ciudad.strip())
    AJUSTES.write_text(json.dumps(lugar,ensure_ascii=False),'utf8')
    return lugar

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--ciudad',help='Ciudad del clima. Se guarda en datos.local.json')
    a.add_argument('--cada',type=int,default=5,help='Segundos entre lecturas, de 2 a 60')
    a.add_argument('--enviar',action='store_true',help='Envía al teclado. Requiere L99_RTC=1')
    a.add_argument('--via',choices=('cable','2.4g'),default='cable',help='Conexión del teclado para el envío')
    a.add_argument('--una-vez',action='store_true',help='Hace una sola lectura, sin ventana, y termina')
    o=a.parse_args()
    if not 2<=o.cada<=60:
        a.error('Usá entre 2 y 60 segundos')
    if o.enviar:
        server.guard('RTC')
    try:
        lugar=elegir_lugar(o.ciudad)
    except (httpx.HTTPError,ValueError,KeyError) as e:
        print(f'Sin clima: {e}')
        lugar=None
    if lugar:
        print('Clima de',lugar['ciudad'])
    if o.una_vez:
        d=Lector(lugar).leer()
        print(d)
        r=server.clock(monitor(d),o.enviar,o.via)
        print(f"Enviado al teclado por {o.via} a las {r['hora']}" if r['enviado'] else f'Simulación por {o.via}. No se envió nada.')
        return
    ventana(Lector(lugar),o.enviar,o.cada,o.via)

if __name__=='__main__':
    main()
