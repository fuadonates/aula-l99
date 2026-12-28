"""Acciones de capa que no son un solo atajo: enlaces, terminal, texto, pasos, reuniones y rutinas."""
import ctypes as ct
import os, re, shutil, subprocess, time, webbrowser
from ctypes import wintypes as w
from pathlib import Path

MODIFIERS={16,17,18,91,92,160,161,162,163,164,165}
BROWSERS=('chrome.exe','msedge.exe','brave.exe')
# Un texto queda escrito donde está el cursor. Un pedido además se envía, solo a una IA.
WRITES=('texto','pedido')
AI_APPS={'claude.exe':'Claude','chatgpt.exe':'ChatGPT','codex.exe':'Codex','antigravity.exe':'Antigravity'}
AI_SITES=('Claude','ChatGPT','Gemini','Google Gemini','DeepSeek','Perplexity','Copilot','Microsoft Copilot')
MEETINGS={'zoom.exe':'Zoom','ms-teams.exe':'Teams','teams.exe':'Teams'}

def valid_keys(keys):
    # Un número del numpad volvería a disparar los atajos de la botonera.
    return (isinstance(keys,list) and 1<=len(keys)<=4 and len(set(keys))==len(keys)
            and all(type(v) is int and 1<=v<=254 and not 96<=v<=105 for v in keys)
            and keys[-1] not in MODIFIERS and all(v in MODIFIERS for v in keys[:-1]))

def check(action):
    kind,value=action
    text=isinstance(value,str) and len(value)<=500 and value.isprintable()
    if not (kind=='enlace' and text and value.startswith(('https://','codex://','ms-settings:')) or
            kind=='acceso' and text and value and not set(value)&set('\\/:*?"<>|') or
            kind=='terminal' and text or
            kind in WRITES and text and value or
            kind=='rutina' and isinstance(value,list) and 1<=len(value)<=8 and all(isinstance(v,str) for v in value) or
            kind=='pasos' and isinstance(value,list) and 1<=len(value)<=5 and all(map(valid_keys,value)) or
            kind=='tempo' and type(value) is int and 0<abs(value)<=50 or
            kind=='tiempo' and type(value) is int and 0<=value<=180 or
            kind=='subida' and value in (0,2,4,8) or
            kind=='meta' and value in (20,40,60) or
            kind=='metronomo' and value in ('alternar','compas','marcar') or
            kind in ('hoja','parar') and value=='' or
            kind=='reunion' and isinstance(value,dict) and value and
            set(value)<={'Zoom','Teams','Meet'} and all(map(valid_keys,value.values()))):
        raise ValueError(f'{kind} {value}')

def meeting(app,title):
    # En otra pestaña del navegador, Ctrl + D guardaría un favorito.
    if app in BROWSERS and title.startswith('Meet'):
        return 'Meet'
    return MEETINGS.get(app)

def site(app,title,names):
    """Cuál de esos sitios web está al frente, o None. Se reconoce por el final del título de la pestaña."""
    title=re.sub(r' (y|and) \d+ (página|more page|pestaña|more tab).*?(?= - |$)','',title.replace('\u200b',''))
    parts=re.split(r'\s[-–—|\\]\s',title)
    # Con varios perfiles, el nombre del perfil puede ir después del navegador.
    for i in (-1,-2):
        if len(parts)>=-i and parts[i] in ('Google Chrome','Brave','Microsoft Edge'):
            del parts[i:]
            break
    # El sitio va al final. Edge agrega después el nombre del perfil.
    ends=parts[-2:] if app=='msedge.exe' else parts[-1:]
    return next((p for p in reversed(ends) if p in names),None)

def assistant(app,title):
    """Nombre de la IA que está al frente, o None."""
    return site(app,title,AI_SITES) if app in BROWSERS else AI_APPS.get(app)

def open_terminal(folder,command):
    if not Path(folder).is_dir():
        raise ValueError('No existe la "carpeta" indicada en capas.json')
    args=[shutil.which('pwsh') or 'powershell.exe','-NoLogo','-NoExit']
    subprocess.Popen(args+(['-Command',command] if command else []),cwd=folder,creationflags=0x10)

def open_link(url):
    if url.startswith('https://'):
        webbrowser.open(url)
        return
    try:
        os.startfile(url)
    except OSError:
        raise ValueError('Windows no tiene una app para este enlace') from None

def shortcut_folders():
    # Escritorio personal y público, y menú Inicio personal y público. Windows resuelve OneDrive.
    for number,deep in ((0x10,False),(0x19,False),(0x02,True),(0x17,True)):
        path=ct.create_unicode_buffer(260)
        if ct.windll.shell32.SHGetFolderPathW(None,number,None,0,path)==0:
            yield Path(path.value),deep

def find_start_app(name):
    """Apps del menú Inicio sin acceso directo, como las de la Microsoft Store."""
    try:
        from win32com.client import Dispatch
        items=Dispatch('Shell.Application').NameSpace('shell:AppsFolder').Items()
        found=next((i.Path for i in items if i.Name.lower()==name.lower()),None)
    except Exception:
        return None
    return 'shell:AppsFolder\\'+found if found else None

def find_shortcut(name):
    """Acceso directo o app con ese nombre, o None. No abre nada."""
    for folder,deep in shortcut_folders():
        found=next((folder.rglob if deep else folder.glob)(name+'.lnk'),None)
        if found:
            return found
    return find_start_app(name)

def open_shortcut(name):
    found=find_shortcut(name)
    if not found:
        raise ValueError(f'No encontré el acceso {name}')
    os.startfile(found)

class Key(ct.Structure):
    _fields_=[('vk',w.WORD),('scan',w.WORD),('flags',w.DWORD),('time',w.DWORD),('extra',ct.c_size_t)]

class Mouse(ct.Structure):
    _fields_=[('dx',w.LONG),('dy',w.LONG),('data',w.DWORD),('flags',w.DWORD),('time',w.DWORD),('extra',ct.c_size_t)]

class Union(ct.Union):
    # Mouse es el miembro más grande y fija el tamaño que espera SendInput.
    _fields_=[('key',Key),('mouse',Mouse)]

class Input(ct.Structure):
    _fields_=[('kind',w.DWORD),('data',Union)]

def fill(text):
    """Cambia {fecha} y {hora} por las de este momento."""
    return text.replace('{fecha}',time.strftime('%d-%m-%Y')).replace('{hora}',time.strftime('%H:%M'))

def shielded(pid):
    """Ese programa corre como administrador y esta app no: Windows descarta las teclas que le enviamos."""
    import win32api, win32security, winerror
    if ct.windll.shell32.IsUserAnAdmin():
        return False
    try:
        # 0x1000 alcanza para consultar programas de otro nivel.
        process=win32api.OpenProcess(0x1000,False,pid)
        try:
            token=win32security.OpenProcessToken(process,8)
            try:
                return bool(win32security.GetTokenInformation(token,win32security.TokenElevation))
            finally:
                token.Close()
        finally:
            process.Close()
    except win32api.error as exc:
        # Windows tampoco deja mirar los que corren con más permisos.
        return exc.winerror==winerror.ERROR_ACCESS_DENIED

def type_text(text,api):
    """Escribe como teclado Unicode. No toca el portapapeles."""
    raw=text.encode('utf-16-le')
    units=[int.from_bytes(raw[i:i+2],'little') for i in range(0,len(raw),2)]
    inputs=(Input*(2*len(units)))()
    for i,unit in enumerate(units):
        for up in (0,1):
            inputs[2*i+up]=Input(1,Union(key=Key(0,unit,4|2*up,0,0)))
    if api.SendInput(len(inputs),inputs,ct.sizeof(Input))!=len(inputs):
        raise RuntimeError('Windows no aceptó el texto en esta app')
