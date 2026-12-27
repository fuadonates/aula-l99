"""Nombre propio en Windows. Sin esto, la bandeja y las notificaciones dicen "Python".

Windows toma ese nombre de la ficha del ejecutable. Acá se copia el pythonw.exe instalado
dentro de .venv, con otro nombre, ficha e ícono. No se descarga ni se instala nada.
"""
import os, shutil, struct, subprocess, sys
from pathlib import Path

NAME='Mini Numpad L99'
EXE='MiniNumpadL99.exe'
VERSION=1
ROOT=Path(__file__).resolve().parent
ICON=ROOT/'iconos'/'activo.ico'
LIBRARIES=('python3.dll','python311.dll','vcruntime140.dll','vcruntime140_1.dll')

def block(key,value=b'',kind=0,children=()):
    """Bloque de VERSIONINFO, alineado a 4 bytes."""
    pad=lambda b:b+b'\0'*(-len(b)%4)
    text=kind==1
    size=len(value)//2 if text else len(value)
    body=pad(struct.pack('<HHH',0,size,kind)+key.encode('utf-16le')+b'\0\0')+value
    for child in children:
        body=pad(body)+child
    return struct.pack('<H',len(body))+body[2:]

def version_info():
    strings={'FileDescription':NAME,'ProductName':NAME,'InternalName':NAME,'OriginalFilename':EXE,
             'FileVersion':f'{VERSION}.0','ProductVersion':f'{VERSION}.0',
             'Comments':'Copia local de pythonw.exe para la app AULA L99'}
    table=block('040904B0',kind=1,children=[block(k,(v+'\0').encode('utf-16le'),1) for k,v in strings.items()])
    fixed=struct.pack('<13I',0xFEEF04BD,0x10000,VERSION<<16,0,VERSION<<16,0,0x3F,0,0x40004,1,0,0,0)
    return block('VS_VERSION_INFO',fixed,0,[
        block('StringFileInfo',kind=1,children=[table]),
        block('VarFileInfo',kind=1,children=[block('Translation',struct.pack('<HH',0x409,1200))])])

def icon_group(data,first):
    """Convierte un .ico en su grupo de recursos y la lista de imágenes."""
    count=struct.unpack_from('<HHH',data)[2]
    group,images=struct.pack('<HHH',0,1,count),[]
    for i in range(count):
        head,size,offset=data[6+16*i:18+16*i][:8],*struct.unpack_from('<II',data,14+16*i)
        group+=head+struct.pack('<IH',size,first+i)
        images.append((first+i,data[offset:offset+size]))
    return group,images

def stamp(path):
    """Cambia la ficha y el ícono del ejecutable."""
    import win32api
    module=win32api.LoadLibraryEx(str(path),0,2)
    try:
        found={kind:[(name,lang) for name in win32api.EnumResourceNames(module,kind)
                     for lang in win32api.EnumResourceLanguages(module,kind,name)] for kind in (14,16)}
    finally:
        win32api.FreeLibrary(module)
    group,images=icon_group(ICON.read_bytes(),201)
    handle=win32api.BeginUpdateResource(str(path),False)
    try:
        for name,lang in found[16]:
            win32api.UpdateResource(handle,16,name,version_info(),lang)
        for ident,image in images:
            win32api.UpdateResource(handle,3,ident,image,0)
        for name,lang in found[14]:
            win32api.UpdateResource(handle,14,name,group,lang)
    except BaseException:
        win32api.EndUpdateResource(handle,True)
        raise
    win32api.EndUpdateResource(handle,False)

def running(path):
    try:
        with open(path,'r+b'):
            return False
    except OSError:
        return True

def build():
    """Devuelve el ejecutable propio. Lo crea si falta o si cambió Python o esta versión."""
    folder,base=Path(sys.prefix)/'Scripts',Path(sys.base_prefix)
    target,mark=folder/EXE,folder/(EXE+'.txt')
    source=base/'pythonw.exe'
    wanted=f'{VERSION} {sys.version_info[:3]} {source.stat().st_size} {ICON.stat().st_size}'
    if target.is_file() and mark.is_file() and mark.read_text(encoding='utf8')==wanted:
        return target
    if target.is_file() and running(target):
        # Una copia abierta no se puede reemplazar. Se actualiza en el próximo inicio.
        return target
    temp=folder/('nuevo-'+EXE)
    shutil.copyfile(source,temp)
    stamp(temp)
    # Junto a pyvenv.cfg, este Python usa los paquetes de .venv. Necesita sus bibliotecas al lado.
    for name in LIBRARIES:
        if (base/name).is_file():
            shutil.copyfile(base/name,folder/name)
    os.replace(temp,target)
    mark.write_text(wanted,encoding='utf8')
    return target

def executable():
    """Ejecutable para el inicio con Windows: el propio si ya existe."""
    own=Path(sys.prefix)/'Scripts'/EXE
    return own if own.is_file() else Path(sys.executable).with_name('pythonw.exe')

def relaunch(script,args):
    """Pasa la app al ejecutable propio. Si no se puede, sigue en este con el nombre Python."""
    if '--propio' in args or Path(sys.executable).name.lower()==EXE.lower() or sys.prefix==sys.base_prefix:
        return False
    # El pythonw.exe de .venv deja esta variable y el hijo creería ser ese programa.
    env={k:v for k,v in os.environ.items() if k.upper()!='__PYVENV_LAUNCHER__'}
    try:
        process=subprocess.Popen([str(build()),str(script),*args,'--propio'],cwd=ROOT,env=env)
    except Exception:
        return False
    try:
        return process.wait(3)==0
    except subprocess.TimeoutExpired:
        return True
