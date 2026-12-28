"""Hoja con todas las capas, para consultar o imprimir. Usa el mismo dibujo del aviso."""
from PIL import Image
import simbolos
from capas import APP2, MENU, MORE, PAGES, PLACES

WIDTH,HEIGHT,GAP,HEAD,COLUMNS,SCALE=380,362,24,54,5,2
TOUCHES={MENU:'00',MORE:'00 00'}

def opening(layers,page):
    """Toques que abren una página. Por app puede estar en cualquier tecla del menú."""
    if page in TOUCHES:
        return TOUCHES[page]
    return next((f'{TOUCHES[p]} {k}' for p in TOUCHES for k,v in layers.data[PAGES[p]].items() if v==page),'')

def groups(layers):
    """Título de cada grupo y sus capas, con los toques que abren cada una."""
    found,seen=[],set()
    for page,title in ((MENU,'Desde el menú'),(MORE,'Desde Más capas'),(PLACES,'Por app: trae la aplicación al frente y abre su capa')):
        placed=[(v,f'{opening(layers,page)} {k}') for k,v in layers.menu('',page).items() if v in layers.data['capas']]
        placed.sort(key=lambda v:'789456123'.index(v[1][-1]))
        found.append((title,[(page,opening(layers,page)),*placed]))
        seen|={v for v,_ in placed}
    rest=[(n,touches(layers,n)) for n in layers.data['capas'] if n not in seen]
    return found+([('Solo con su aplicación al frente',rest)] if rest else [])

def touches(layers,name):
    """Toques que abren la capa de una aplicación, con esa aplicación al frente."""
    for app in layers.apps(name):
        # Un sitio o una ventana especial se busca como lo informa la app: programa#lugar.
        app='app'+app if app[0]=='#' else app
        for page in PAGES:
            for key,value in layers.menu(app,page).items():
                if value==name:
                    return f'{opening(layers,page)} {key}'
    return ''

def build(layers):
    parts=groups(layers)
    rows=[-(-len(names)//COLUMNS) for _,names in parts]
    size=(GAP+COLUMNS*(WIDTH+GAP),GAP+len(parts)*HEAD+sum(rows)*(HEIGHT+GAP))
    sheet=Image.new('RGB',[v*SCALE for v in size],simbolos.SAND)
    top=GAP
    for (heading,names),count in zip(parts,rows):
        sheet.paste(simbolos.heading(size[0]-2*GAP,HEAD,heading,SCALE),(GAP*SCALE,top*SCALE))
        top+=HEAD
        for i,(name,how) in enumerate(names):
            image=page(layers,name,how)
            sheet.paste(image,[SCALE*v for v in (GAP+i%COLUMNS*(WIDTH+GAP),top+i//COLUMNS*(HEIGHT+GAP))])
        top+=count*(HEIGHT+GAP)
    return sheet

def page(layers,name,how):
    cells=layers.actions(name,'')
    looks=layers.looks(name,cells)
    icon,color=layers.look(name)
    if name==MENU:
        icon,looks['7']='layout-grid',dict(texto='App al frente')
    elif name==MORE:
        icon='layers'
        for key,value in layers.data['menu2'].items():
            if value==APP2:
                looks[key]=dict(texto='Segunda de la app')
    return simbolos.render((WIDTH,HEIGHT),name,how,icon,color,cells,None,looks,SCALE)

def save(layers,path):
    path.parent.mkdir(exist_ok=True)
    build(layers).save(path)
    return path
