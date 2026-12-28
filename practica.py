"""Metrónomo y temporizador para practicar. Suenan en la salida de audio de Windows."""
import math, struct, tempfile, time, wave
from pathlib import Path

RATE=22050
LENGTH=60 # Segundos por archivo. Al terminar se repite: mientras más largo, menos uniones.
LOW,HIGH=30,240
BARS=(4,3,2,6)
STEP=5 # Cuánto sube el entrenador en cada tramo.

def click(freq,volume):
    """Golpe corto que se apaga solo."""
    n=RATE//25
    return b''.join(struct.pack('<h',round(32767*volume*math.exp(-6*i/n)*math.sin(2*math.pi*freq*i/RATE))) for i in range(n))

def track(bpm,beats):
    """Compases completos en PCM de 16 bits. Cada golpe se ubica desde el inicio, sin acumular error."""
    return ramp([(bpm,max(1,round(LENGTH*bpm/60/beats))*beats)],beats)

def seconds(parts):
    return sum(count*60/bpm for bpm,count in parts)

def ramp(parts,beats):
    """Tramos de (tempo, golpes) en un solo sonido: el cambio de tempo cae justo en el compás."""
    data=bytearray(2*round(seconds(parts)*RATE))
    strong,weak=click(1600,.7),click(1000,.45)
    for n,(bpm,count) in enumerate(parts):
        start=seconds(parts[:n])
        for i in range(count):
            at=2*round((start+i*60/bpm)*RATE)
            sound=weak if i%beats else strong
            data[at:at+len(sound)]=sound
    return bytes(data)

class Practice:
    def __init__(self,play=None):
        self.play=play or self.sound
        self.bpm,self.beats,self.on=90,4,False
        self.taps=[]
        self.ends=None
        self.minutes=0
        self.folder=None
        self.turn=0
        # Entrenador: compases por tramo (0 es tempo fijo) y cuánto sube en total.
        self.bars,self.goal=0,20
        # Si el próximo metrónomo sube solo. Lo decide la capa desde la que se inicia.
        self.rising=True
        self.since=0

    def saved(self):
        """Lo que conviene recordar al cerrar. El metrónomo y el tiempo parten detenidos."""
        return dict(tempo=self.bpm,compas=self.beats,tramo=self.bars,meta=self.goal)

    def restore(self,data):
        """Toma lo guardado. Un valor que no corresponde se ignora."""
        def pick(name,valid,default):
            value=data.get(name)
            return value if type(value) is int and value in valid else default
        self.bpm=pick('tempo',range(LOW,HIGH+1),self.bpm)
        self.beats=pick('compas',BARS,self.beats)
        self.bars=pick('tramo',(0,2,4,8),self.bars)
        self.goal=pick('meta',(20,40,60),self.goal)

    def sound(self,data):
        """Repite el sonido hasta el próximo. None lo corta."""
        import winsound
        winsound.PlaySound(None,0)
        if data is None:
            return
        self.folder=self.folder or tempfile.TemporaryDirectory(prefix='mini-numpad-',ignore_cleanup_errors=True)
        # Dos archivos por turno: Windows puede tardar en soltar el anterior.
        self.turn=1-self.turn
        path=Path(self.folder.name)/f'metronomo{self.turn}.wav'
        with wave.open(str(path),'wb') as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(data)
        winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_LOOP|winsound.SND_NODEFAULT)

    def refresh(self):
        if self.on:
            self.play(ramp(self.parts(),self.beats) if self.climbs() else track(self.bpm,self.beats))
            self.since=time.monotonic()

    def climbs(self):
        return bool(self.rising and self.bars)

    def top(self):
        return min(HIGH,self.bpm+self.goal)

    def parts(self):
        return [(v,self.bars*self.beats) for v in [*range(self.bpm,self.top(),STEP),self.top()]]

    def current(self):
        """Tempo que suena ahora. Al llegar arriba vuelve a empezar."""
        if not (self.on and self.climbs()):
            return self.bpm
        left=(time.monotonic()-self.since)%seconds(self.parts())
        for bpm,count in self.parts():
            left-=count*60/bpm
            if left<0:
                break
        return bpm

    def start(self):
        self.on=True
        try:
            self.refresh()
        except (OSError,RuntimeError):
            self.on=False
            raise

    def tempo(self,bpm):
        bpm=max(LOW,min(HIGH,bpm))
        if bpm!=self.bpm:
            self.bpm=bpm
            self.refresh()

    def stop(self):
        if self.on:
            self.on=False
            self.play(None)

    def tap(self,when):
        """Promedia los últimos toques. Una pausa de más de 2 segundos empieza de nuevo."""
        if self.taps and not 0<when-self.taps[-1]<=2:
            self.taps=[]
        self.taps=[*self.taps,when][-6:]
        if len(self.taps)>2:
            self.tempo(round(60*(len(self.taps)-1)/(self.taps[-1]-self.taps[0])))

    def run(self,kind,value,when):
        if kind=='parar':
            self.stop()
            self.ends=None
            return 'Detenido'
        if kind=='tempo':
            self.tempo(self.bpm+value)
        elif kind=='tiempo':
            self.minutes,self.ends=value,time.monotonic()+value*60 if value else None
        elif kind=='subida':
            self.bars,self.rising=value,True
            if value:
                self.start()
            else:
                self.refresh()
        elif kind=='meta':
            self.goal=value
            if self.climbs():
                self.refresh()
        elif value=='alternar':
            if self.on:
                self.stop()
            else:
                self.start()
        elif value=='compas':
            self.beats=BARS[(BARS.index(self.beats)+1)%len(BARS)]
            self.refresh()
        else:
            self.tap(when)
        return self.describe()

    def running(self):
        """Lo que está en marcha, para la tecla que lo detiene."""
        return 'Parar todo' if self.on and self.ends else 'Parar metrónomo' if self.on else 'Parar tiempo' if self.ends else ''

    def meter(self):
        return f'{self.beats}/{8 if self.beats==6 else 4}'

    def describe(self):
        rise=f' a {self.top()}' if self.climbs() else ''
        text=f'{self.current()}{rise} BPM · {self.meter()}'
        if self.ends:
            left=max(0,math.ceil(self.ends-time.monotonic()))
            text+=f' · {left//60}:{left%60:02d}'
        return text

    def finished(self):
        """Minutos cumplidos, una sola vez, o None."""
        if self.ends and time.monotonic()>=self.ends:
            self.ends=None
            return self.minutes
