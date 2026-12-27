"""Biblioteca local de gemelos y proyectos de Windows."""
from pathlib import Path
from threading import Lock
from uuid import uuid4
import ctypes, json, os, subprocess, sys
import webview

ROOT=Path(__file__).resolve().parent
AULA=ROOT.parent
CAT=ROOT/'biblioteca.json'
lock=Lock()
EXT={'.exe','.lnk','.cmd','.bat','.html','.htm'}
def read():
    return json.loads(CAT.read_text(encoding='utf-8-sig'))

def save(items):
    tmp=CAT.with_suffix('.tmp')
    tmp.write_text(json.dumps(items,indent=2,ensure_ascii=False),encoding='utf8')
    tmp.replace(CAT)

def find(items,uid):
    return next(i for i in items if i['id']==uid)

def path_for(item):
    p=Path(item['path'])
    return p if p.is_absolute() else (ROOT/p).resolve()

def existing(title):
    import win32gui,win32con
    handle=win32gui.FindWindow(None,title)
    if not handle:
        return False
    win32gui.ShowWindow(handle,win32con.SW_RESTORE)
    try:
        win32gui.SetForegroundWindow(handle)
    except Exception:
        win32gui.FlashWindow(handle,True)
    return True

class Library:
    def list_items(self):
        result=[]
        for item in read():
            p=path_for(item)
            result.append(dict(item,ready=p.exists(),path=str(p)))
        return result

    def choose(self,folder=False):
        kind=webview.FOLDER_DIALOG if folder else webview.OPEN_DIALOG
        files=window.create_file_dialog(kind,allow_multiple=False,
            file_types=() if folder else ('Aplicaciones y visores (*.exe;*.lnk;*.cmd;*.bat;*.html;*.htm)',))
        if not files:
            return None
        p=Path(files[0])
        if not p.is_dir() and p.suffix.lower() not in EXT:
            raise ValueError('Elegí una carpeta o un lanzador compatible.')
        with lock:
            items=read()
            if any(path_for(i)==p for i in items):
                raise ValueError('Este proyecto ya está en la biblioteca.')
            item=dict(id=uuid4().hex,name=p.name if p.is_dir() else p.stem,
                      kind='folder' if p.is_dir() else 'app',path=str(p))
            items.append(item)
            save(items)
            return item['id']

    def change(self,uid,name,kind,remove=False):
        with lock:
            items=read()
            item=find(items,uid)
            if remove:
                items.remove(item)
            else:
                if not name.strip() or len(name)>60 or kind not in ('twin','folder','app'):
                    raise ValueError('Revisá el nombre o la categoría.')
                item.update(name=name.strip(),kind=kind)
            save(items)

    def launch(self,uid,action='open'):
        item=find(read(),uid)
        p=path_for(item)
        if action=='folder':
            p=Path(item['folder']) if 'folder' in item else (p if p.is_dir() else p.parent)
        if not p.exists():
            raise FileNotFoundError('No se encontró el archivo o la carpeta.')
        if action=='open' and uid=='aula':
            if existing('AULA L99  |  Gemelo 3D') or existing('AULA L99  |  Mini 1.2'):
                return
            subprocess.Popen([str(AULA/'.venv/Scripts/pythonw.exe'),str(p),'--gemelo'],cwd=AULA)
        elif action=='open' and uid=='scarlett':
            subprocess.Popen([str(AULA/'.venv/Scripts/pythonw.exe'),str(p.parent/'solo.py')],cwd=p.parent)
        elif action=='open' and uid=='nux':
            script=Path(item['folder'])/'mcp/scripts/visor_app.ps1'
            if not script.is_file():
                raise FileNotFoundError('Falta el lanzador del visor NUX.')
            subprocess.Popen([str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),
                '-NoProfile','-WindowStyle','Hidden','-File',str(script),'-SoloLectura'],
                cwd=script.parent,creationflags=subprocess.CREATE_NO_WINDOW)
        elif p.is_dir() or p.suffix.lower() in EXT:
            os.startfile(str(p),cwd=str(p.parent))
        else:
            raise ValueError('El archivo no es un lanzador compatible.')

if __name__=='__main__':
    if '--aula' in sys.argv:
        Library().launch('aula')
    elif not existing('Gemelos digitales  |  Biblioteca'):
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Fuad.Gemelos.Biblioteca')
        window=webview.create_window('Gemelos digitales  |  Biblioteca',
            html=(ROOT/'index.html').read_text(encoding='utf8'),js_api=Library(),
            background_color='#10151d',width=808,height=536,min_size=(540,420))
        webview.start(gui='edgechromium',icon=str(ROOT/'gemelos.ico'))
