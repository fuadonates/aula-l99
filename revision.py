"""Revisa qué encuentra la app en este PC. Solo mira: no abre programas ni envía atajos."""
import os, shutil
from pathlib import Path
import acciones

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

def report(items):
    bad=[(name,hint) for ok,name,hint in items if not ok]
    good=[name for ok,name,_ in items if ok]
    lines=['Todo en orden.' if not bad else f'Falta revisar {len(bad)} de {len(items)}:']
    lines+=[f'✗ {name}: {hint}' for name,hint in bad]
    if good:
        lines+=['','✓ '+', '.join(good)]
    return '\n'.join(lines)
