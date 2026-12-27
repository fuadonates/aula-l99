"""Hoja con todas las capas, para consultar o imprimir. Usa el mismo dibujo del aviso."""
from PIL import Image
import simbolos
from capas import APP2, MENU, MORE

WIDTH,HEIGHT,GAP,COLUMNS,SCALE=380,362,24,4,2

def pages(layers):
    """Primero las dos páginas del menú y después las capas en su orden: por número y luego las de cada app."""
    placed=[v for page in (MENU,MORE) for v in layers.menu('',page).values() if v in layers.data['capas']]
    return [MENU,MORE,*placed,*(n for n in layers.data['capas'] if n not in placed)]

def build(layers):
    names=pages(layers)
    rows=-(-len(names)//COLUMNS)
    size=[GAP+COLUMNS*(WIDTH+GAP),GAP+rows*(HEIGHT+GAP)]
    sheet=Image.new('RGB',[v*SCALE for v in size],'white')
    for i,name in enumerate(names):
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
        title={MENU:'Menú  ·  00',MORE:'Más capas  ·  00 00'}.get(name,name)
        image=simbolos.render((WIDTH,HEIGHT),title,'',icon,color,cells,None,looks,SCALE)
        sheet.paste(image,[SCALE*(GAP+v) for v in (i%COLUMNS*(WIDTH+GAP),i//COLUMNS*(HEIGHT+GAP))])
    return sheet

def save(layers,path):
    path.parent.mkdir(exist_ok=True)
    build(layers).save(path)
    return path
