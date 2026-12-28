"""Revisa qué encuentra la app en este PC. Solo mira: no abre programas ni envía atajos."""
import os, re, shutil
from pathlib import Path
import acciones, registro

ROOT=Path(__file__).resolve().parent

def protocol(name):
    """Windows tiene una app para los enlaces de ese tipo."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT,name) as key:
            winreg.QueryValueEx(key,'URL Protocol')
            return True
    except OSError:
        return False

def pedal(load):
    """La NUX aparece por USB. No abre el puerto."""
    try:
        return any('MG-50' in n.upper() or 'MG50' in n.upper() for n in load().MidiIn().get_ports())
    except Exception:
        return False

def collect(cfg,data,numlock,load,start):
    """Lista de (está bien, nombre, qué hacer si falta)."""
    items=[(numlock,'Bloq Num','Enciéndelo para usar el Mini Numpad'),
           (start,'Inicio con Windows','Actívalo con clic derecho en el ícono junto al reloj')]
    for name,path in cfg['programas'].items():
        items.append((Path(os.path.expandvars(path)).is_file(),name,'Revisa la ruta en perfiles.json'))
    for name,(kind,value) in data['acciones'].items():
        if kind=='acceso':
            items.append((bool(acciones.find_shortcut(value)),name,f'No hay un acceso llamado {value}'))
        elif kind=='enlace' and not value.startswith('https://'):
            items.append((protocol(value.split(':')[0]),name,'Windows no tiene una app para su enlace'))
    items.append((Path(data['carpeta']).is_dir(),'Carpeta de la capa Git','Revisa "carpeta" en capas.json'))
    items.append((bool(shutil.which('git')),'Git','No está instalado o no está en el PATH'))
    items.append((pedal(load),'NUX MG-50Li','Conéctala por USB y enciéndela'))
    return items

def version(root=ROOT):
    """Última versión anotada en CHANGELOG.md y commit en uso. No necesita Git instalado."""
    try:
        text=(root/'CHANGELOG.md').read_text(encoding='utf8')
        name=re.search(r'^## (\d[\d.]*)',text,re.M)[1]
        # Hay algo anotado que todavía no tiene número.
        if re.search(r'^- ',text[:text.index('## '+name)],re.M):
            name+=' y cambios posteriores'
    except (OSError,TypeError):
        name='desconocida'
    try:
        head=(root/'.git'/'HEAD').read_text(encoding='utf8').strip()
        if head.startswith('ref: '):
            ref=head[5:]
            path=root/'.git'/ref
            head=path.read_text(encoding='utf8').strip() if path.is_file() else next(
                line.split()[0] for line in (root/'.git'/'packed-refs').read_text(encoding='utf8').splitlines() if line.endswith(' '+ref))
        return f'{name} ({head[:7]})'
    except (OSError,StopIteration):
        return name

# Se lee al abrir: después de un git pull los archivos ya son de otra versión.
RUNNING=version()

def last_error():
    """Hora y motivo del último error anotado, sin las rutas del detalle."""
    try:
        entry=registro.PATH.read_text(encoding='utf8',errors='replace').strip().split('\n\n')[-1].splitlines()
        return f'{entry[0][:19]} · {entry[-1][:160]}'
    except (OSError,IndexError):
        return 'ninguno'

def report(items,active=None):
    bad=[(name,hint) for ok,name,hint in items if not ok]
    good=[name for ok,name,_ in items if ok]
    lines=['Todo en orden.' if not bad else f'Falta revisar {len(bad)} de {len(items)}:']
    lines+=[f'✗ {name}: {hint}' for name,hint in bad]
    if good:
        lines+=['','✓ '+', '.join(good)]
    if active is not None:
        lines+=['',f'Versión: {RUNNING}','Mini Numpad: '+('activo' if active else 'apagado'),f'Último error: {last_error()}']
    return '\n'.join(lines)
