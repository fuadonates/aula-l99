"""Preset, escena y afinador de la NUX MG-50Li por USB MIDI. No guarda nada en la pedalera.

Protocolo: docs/PROTOCOL-MG50LI.md de fuadonates/nux-mg50li-mcp (firmware V1.1.1).
"""
import queue, struct, threading, time

ASK=[0xF0,0x00,0x21,0x7A,0x70,0x15,0x00,0xF7]
REPLY=bytes([0xF0,0x00,0x21,0x7A,0x70,0x15,0x02])
STORED=[0xF0,0x00,0x21,0x7A,0x70,0x0B]
SLOTS=297
IDLE=3
STAY=5 # Segundos en un preset para contarlo como usado y no de paso.

def label(slot):
    return f'{slot//3+1:02d}{"ABC"[slot%3]}'

def parse(name):
    if not (isinstance(name,str) and len(name)==3 and name[:2].isascii() and name[:2].isdigit()
            and name[:2]!='00' and name[2] in 'ABC'):
        raise ValueError(f'preset {name}')
    return (int(name[:2])-1)*3+'ABC'.index(name[2])

def check(action):
    kind,value=action
    if kind=='preset':
        parse(value)
    elif not (type(value) is int and (kind=='escena' and 1<=value<=3 or
              kind=='mover' and 0<abs(value)<SLOTS or kind in ('afinador','volver') and value==0)):
        raise ValueError(f'{kind} {value}')

def describe(state,name=''):
    return f'{label(state[0])} {name}'.strip()+f' · Escena {state[1]}'

def pack(data):
    """Bytes de 8 bits a bytes MIDI de 7, desde el bit menos significativo."""
    total=int.from_bytes(data,'little')
    return [total>>7*i&127 for i in range((len(data)*8+6)//7)]

def unpack(data):
    total=sum(v<<7*i for i,v in enumerate(data))
    return total.to_bytes(len(data)*7//8+1,'little')[:len(data)*7//8]

def name_header(slot):
    # Preset, escena 1, tercer bloque de la escena (desde el byte 272 de 343). Ahí está el nombre.
    return struct.pack('<HBBII',slot,0,0,272,343)

class Port:
    """Windows entrega el puerto MIDI a un solo programa. Se abre solo mientras se usa."""
    def __init__(self,midi):
        self.input,self.output=midi.MidiIn(),midi.MidiOut()
        try:
            for side in (self.input,self.output):
                found=[i for i,n in enumerate(side.get_ports()) if 'MG-50' in n.upper() or 'MG50' in n.upper()]
                if not found:
                    raise RuntimeError('No encuentro la NUX. Conéctala por USB y enciéndela.')
                if side is self.input:
                    side.ignore_types(sysex=False,timing=True,active_sense=True)
                try:
                    side.open_port(found[0])
                except Exception as exc:
                    raise RuntimeError('La NUX está ocupada. Cierra NUX Audio u otro programa que la use.') from exc
        except BaseException:
            self.close()
            raise

    def close(self):
        for side in (self.input,self.output):
            try:
                side.close_port()
            except Exception:
                # Si se desconectó el USB, Windows puede rechazar el cierre. El puerto ya no existe.
                pass

    def state(self,timeout=.6):
        """Preset (0 a 296) y escena (1 a 3), o None si la pedalera no responde."""
        while self.input.get_message() is not None:
            pass
        self.output.send_message(ASK)
        limit=time.monotonic()+timeout
        while time.monotonic()<limit:
            event=self.input.get_message()
            if event is None:
                time.sleep(.004)
                continue
            data=bytes(event[0])
            if len(data)==16 and data.startswith(REPLY):
                slot,scene=data[8]|data[9]<<7,data[10]
                if slot<SLOTS and scene<3:
                    return slot,scene+1
        return None

    def name(self,slot,timeout=.6):
        """Nombre guardado del preset, o '' si no llega. Solo lee."""
        while self.input.get_message() is not None:
            pass
        header=name_header(slot)
        self.output.send_message([*STORED,0,*pack(header),0xF7])
        limit=time.monotonic()+timeout
        while time.monotonic()<limit:
            event=self.input.get_message()
            if event is None:
                time.sleep(.004)
                continue
            data=bytes(event[0])
            if data.startswith(bytes([*STORED,2])) and data[-1]==0xF7:
                body=unpack(data[7:-1])
                if body[:12]==header and len(body)>=82:
                    text=body[58:82].split(b'\0')[0].decode('ascii','ignore')
                    return ''.join(c for c in text if c.isprintable()).strip()
        return ''

    def run(self,kind,value):
        """Envía una acción y devuelve (texto, estado leído)."""
        if kind=='afinador':
            # La pedalera no informa si el afinador quedó abierto.
            self.output.send_message([0xB0,6,37])
            return 'Afinador enviado',None
        before=self.state()
        if kind=='leer':
            return (describe(before) if before else 'La NUX no responde'),before
        if kind=='escena':
            slot,scene=(before[0] if before else None),value
            self.output.send_message([0xBF,93,value-1])
        else:
            if kind=='mover' and not before:
                raise RuntimeError('La NUX no informa su preset. No envié nada.')
            slot,scene=((before[0]+value)%SLOTS if kind=='mover' else parse(value)),None
            self.output.send_message([0xBF,84,slot//3])
            self.output.send_message([0xBF,85,slot%3])
        limit=time.monotonic()+1.5
        while time.monotonic()<limit:
            time.sleep(.05)
            now=self.state(.3)
            if now and slot in (None,now[0]) and scene in (None,now[1]):
                return describe(now),now
        return 'Enviado, sin confirmación de la pedalera',None

class Pedal:
    """Atiende las acciones en otro hilo para no frenar el numpad."""
    def __init__(self,report,load=None,named=None):
        self.report=report
        self.named=named
        self.load=load or self.library
        self.jobs=queue.Queue()
        self.thread=None
        self.slot=None
        self.since=0
        self.used=[]

    def note(self,slot):
        """Recuerda los presets usados, del más nuevo al más viejo. Los de paso no cuentan."""
        now=time.monotonic()
        if slot==self.slot:
            return
        if self.slot is not None and now-self.since>=STAY:
            self.used=[self.slot,*(s for s in self.used if s!=self.slot)][:8]
        self.slot,self.since=slot,now

    def last(self):
        """Preset al que vuelve, o None si todavía no hay otro."""
        return next((s for s in self.used if s!=self.slot),None)

    def target(self,port):
        """Lee el preset actual, que pudo cambiar con los pulsadores, y elige el anterior."""
        now=port.state()
        if not now:
            raise RuntimeError('La NUX no informa su preset. No envié nada.')
        self.note(now[0])
        if self.last() is None:
            raise LookupError('Todavía no hay un preset anterior')
        return 'preset',label(self.last())

    @staticmethod
    def library():
        try:
            import rtmidi
        except ImportError as exc:
            raise RuntimeError('Falta python-rtmidi. Abre la app con Iniciar.cmd para instalarlo.') from exc
        return rtmidi

    def send(self,kind,value=0):
        self.jobs.put((kind,value))
        if not (self.thread and self.thread.is_alive()):
            self.thread=threading.Thread(target=self.work,daemon=True)
            self.thread.start()

    def clear(self):
        while True:
            try:
                self.jobs.get_nowait()
            except queue.Empty:
                return

    def work(self):
        port=None
        while True:
            try:
                job=self.jobs.get(timeout=IDLE if port else None)
            except queue.Empty:
                port.close()
                port=None
                continue
            try:
                port=port or Port(self.load())
                if job[0]=='volver':
                    job=self.target(port)
                text,now=port.run(*job)
                if now:
                    self.note(now[0])
                self.report(text,now)
                if now and self.named and self.jobs.empty():
                    # Después del cambio, para no demorar los toques seguidos.
                    self.named(now[0],port.name(now[0]))
            except LookupError as exc:
                self.report(str(exc),None)
            except Exception as exc:
                # Tras un fallo, los toques en espera ya no parten del preset esperado.
                self.clear()
                if port:
                    port.close()
                    port=None
                self.report(str(exc),None)
