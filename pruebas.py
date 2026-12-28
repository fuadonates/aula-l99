import asyncio, gc, json, os, queue, sys, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch, MagicMock, Mock, call
from PIL import Image
import acciones
import server as s
import botonera as b
import datos
import capas as c
import bandeja
import marca
import nux
import pantalla
import practica
import registro
import revision
import hoja
import simbolos

# Las pruebas no deben tocar lo que recuerda la app instalada.
b.state=bandeja.State(Path(tempfile.mkdtemp())/'estado.json')
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

def setUpModule():
    """Ninguna prueba teclea, abre programas, suena ni cambia Windows. Si una lo intenta, falla."""
    import importlib, subprocess, webbrowser
    def block(name):
        def stop(*args,**kw):
            # La app atrapa algunos errores: se anota para fallar igual al final.
            import traceback
            tried.append(name+' en '+next((f.name for f in traceback.extract_stack() if f.name.startswith('test_')),'?'))
            raise AssertionError('Una prueba intentó usar '+name)
        return stop
    tried=[]
    popen=subprocess.Popen
    class Launch(popen):
        def __init__(self,args,*rest,**kw):
            if 'server.py' not in str(args):
                block('Popen '+str(args)[:80])()
            super().__init__(args,*rest,**kw)
    targets=[(os,'startfile'),(webbrowser,'open')]
    for module,names in (('win32api',['keybd_event','mouse_event']),('win32gui',['SetForegroundWindow','Shell_NotifyIcon']),
            ('winsound',['PlaySound','Beep']),('rtmidi',['MidiIn','MidiOut']),('winreg',['CreateKey','SetValueEx','DeleteValue'])):
        try:
            module=importlib.import_module(module)
        except ImportError:
            continue
        targets+=[(module,name) for name in names]
    targets+=[(b.user,name) for name in ('RegisterHotKey','SendInput','MessageBoxW','keybd_event')]
    def verdict():
        if tried:
            raise AssertionError('Las pruebas intentaron usar: '+', '.join(sorted(set(tried))))
    unittest.addModuleCleanup(verdict)
    guards=[patch.object(subprocess,'Popen',Launch)]+[patch.object(o,n,block(n),create=True) for o,n in targets]
    for guard in guards:
        guard.start()
        unittest.addModuleCleanup(guard.stop)

class Test(unittest.TestCase):
    def app(self):
        a=b.App.__new__(b.App)
        a.held=[]
        a.worker=None
        a.buttons={}
        a.team,a.mode,a.info,a.heading,a.toggle,a.r=[Mock() for _ in range(6)]
        a.team.get.return_value='Vivobook'
        a.mode.get.return_value='Auto'
        a.redraw('Trabajo')
        return a

    @patch.object(b,'foreground',side_effect=['reaper.exe','code.exe'])
    def test_auto(self,fg):
        a=self.app()
        a.tick()
        self.assertEqual(a.actions['2'],'Anterior')
        a.tick()
        self.assertEqual(a.actions['2'],'Calculadora')

    @patch.object(b.App,'reserve_home')
    @patch.object(b,'keyevent')
    def test_voice(self,send,reserve):
        for key,keys in [('7',[163,161]),('4',[163])]:
            for end in ['repeat','disable','close','timeout']:
                with self.subTest(key=key,end=end):
                    a=self.app()
                    send.reset_mock()
                    a.act(key)
                    self.assertEqual(a.held,keys)
                    if end=='repeat':
                        a.act(key)
                    elif end=='timeout':
                        with patch.object(b.time,'monotonic',return_value=a.until):
                            a.tick()
                    else:
                        getattr(a,end)()
                    self.assertFalse(a.held)
                    self.assertEqual(send.call_args_list,[call(v) for v in keys]+[call(v,True) for v in reversed(keys)])

    def test_home_conflict(self):
        api=Mock()
        api.RegisterHotKey.side_effect=[True,False]
        ids={}
        with self.assertRaises(RuntimeError):
            b.home_keys(ids,True,api)
        self.assertEqual(ids,{})
        api.UnregisterHotKey.assert_called_once_with(None,802)

    @patch.object(b,'keyevent')
    def test_home_release(self,send):
        for mod in (2,6):
            api=Mock()
            ids={}
            a=self.app()
            a.reserve_home=lambda enable:b.home_keys(ids,enable,api)
            b.stop.clear()
            try:
                send.reset_mock()
                a.act('7')
                api.RegisterHotKey.assert_any_call(None,800+mod,0x4000|mod,36)
                b.events.put(('key',ids[800+mod]))
                a.tick()
                self.assertEqual(send.call_args_list,[call(163),call(161),call(161,True),call(163,True)])
                self.assertFalse(ids)
                self.assertFalse(a.held)
            finally:
                b.stop.set()

    @patch.object(b,'keyevent')
    def test_shortcuts(self,send):
        a=self.app()
        for key,keys in [('8',[18,32]),('9',[17,18,32])]:
            send.reset_mock()
            a.act(key,True)
            send.assert_not_called()
            a.act(key)
            self.assertEqual(send.call_args_list,[call(v) for v in keys]+[call(v,True) for v in reversed(keys)])

    @patch.object(s.serial,'Serial')
    @patch.object(s.hid,'device')
    def test_preview_only(self,hid,serial):
        with tempfile.TemporaryDirectory() as folder, patch.object(s,'OUT',Path(folder)):
            for result in (s.sync_hora(),s.set_stats(42),s.mostrar_texto('Trabajo')):
                self.assertFalse(result['enviado'])
        hid.assert_not_called()
        serial.assert_not_called()

    def layered(self,app='reaper.exe',number=None):
        a=self.app()
        fg=patch.object(b,'foreground',return_value=app)
        send=patch.object(b,'keyevent')
        self.fg,self.send=fg.start(),send.start()
        self.addCleanup(send.stop)
        self.addCleanup(fg.stop)
        a.press('0')
        a.press('0')
        if number:
            a.press(number)
        return a

    def test_zero_keeps_profile(self):
        a=self.app()
        with patch.object(b,'foreground',return_value=''),patch.object(b.time,'monotonic') as now:
            now.return_value=10
            a.press('0')
            a.tick()
            a.mode.set.assert_not_called()
            now.return_value=10.45
            a.tick()
            a.mode.set.assert_called_once_with('Música')
            self.assertIsNone(a.layer)

    def test_double_zero_processed_late(self):
        a=self.app()
        b.stop.clear()
        try:
            with patch.object(b,'foreground',return_value=''),patch.object(b.time,'monotonic',return_value=10) as now:
                a.press('0',False,10)
                now.return_value=12
                b.events.put(('key',('0',0),10.3))
                a.tick()
                self.assertEqual(a.layer,c.MENU)
                a.set_layer(None)
                a.press('0',False,12)
                a.press('0',False,12.6)
                self.assertIsNone(a.layer)
                a.mode.set.assert_called_once()
        finally:
            b.stop.set()

    def test_viewer_double_click(self):
        a=self.app()
        with patch.object(b.time,'monotonic',return_value=10) as now:
            a.handle_view('tap','["0",5000]')
            now.return_value=10.6
            a.handle_view('tap','["0",5200.5]')
        self.assertEqual(a.layer,c.MENU)

    @patch.object(b,'keyevent')
    def test_zero_then_key(self,send):
        a=self.app()
        with patch.object(b,'foreground',return_value=''):
            a.press('0')
            a.press('5')
        a.mode.set.assert_called_once_with('Música')
        self.assertEqual(send.call_args_list,[call(179),call(179,True)])

    def test_layer_by_app(self):
        a=self.layered()
        self.assertEqual(a.layer,c.MENU)
        self.assertEqual([a.actions[k] for k in '7894561230'],
                         ['REAPER','Windows','Ventanas','IA','Multimedia','Reuniones','Git','NUX','Apps','Salir'])
        a.press('7')
        self.assertEqual(a.layer,'REAPER')
        a.press('0')
        self.assertEqual(a.layer,c.MENU)
        a.press('0')
        self.assertIsNone(a.layer)
        a=self.layered('notepad.exe')
        self.assertEqual(a.actions['7'],c.FREE)
        a.press('7')
        self.assertEqual(a.layer,c.MENU)
        self.assertEqual(a.notice[1],'Al frente: Bloc de notas (notepad.exe)')
        a.press('8')
        self.assertIsNone(a.notice)
        self.assertEqual(a.layer,'Windows')
        self.send.assert_not_called()
        for browser in ('chrome.exe','msedge.exe','brave.exe'):
            self.assertEqual(self.layered(browser,'7').layer,'Navegador')
        a=self.layered('notepad.exe')
        self.fg.return_value='claude.exe'
        a.tick()
        self.assertEqual(a.actions['7'],'Claude')

    def test_menu_back_to_app(self):
        with patch.object(b,'front_window',return_value=1) as front,patch.object(b,'is_open',return_value=True) as opened,\
                patch.object(b,'raise_window') as lift:
            b.stop.clear()
            self.addCleanup(b.stop.set)
            a=self.layered('claude.exe')
            a.hud=Mock()
            a.tick()
            self.assertEqual(a.last_app,('Claude',1))
            def leave():
                front.return_value,self.fg.return_value=2,'notepad.exe'
                a.set_layer(c.MENU)
                a.tick()
            leave()
            self.assertEqual(a.last_app,('Claude',1))
            self.assertEqual(a.hud.show.call_args.args[2]['7'],'Claude')
            self.assertEqual(a.hud.show.call_args.args[7]['7']['texto'],'Ir a Claude')
            # Mientras la ventana no llega al frente, el menú sigue y no se envía nada.
            a.press('7')
            lift.assert_called_once_with(1)
            self.assertEqual(a.layer,c.MENU)
            front.return_value,self.fg.return_value=1,'claude.exe'
            a.tick()
            self.assertEqual(a.layer,'Claude')
            # Windows no la trajo: avisa.
            leave()
            a.press('7')
            with patch.object(b.time,'monotonic',return_value=a.returning[1]):
                a.tick()
            self.assertEqual((a.layer,a.returning),(c.MENU,None))
            self.assertIn('No se pudo volver a Claude',a.notice[0])
            # Otra tecla cancela la vuelta.
            a.press('7')
            a.press('8')
            self.assertEqual((a.layer,a.returning),('Windows',None))
            # La ventana se cerró: queda el nombre del programa.
            opened.return_value=False
            leave()
            a.notice=None
            a.update_hud()
            self.assertEqual(a.hud.show.call_args.args[7]['7'],{'texto':'Bloc de notas'})
            self.assertIsNone(a.last_app)
            self.send.assert_not_called()

    def test_places(self):
        with patch.object(b,'find_window') as find,patch.object(b,'raise_window') as lift:
            a=self.layered('notepad.exe')
            a.hud=Mock()
            for key in '00':
                a.press(key)
            self.assertEqual(a.layer,c.MORE)
            a.press('2')
            self.assertEqual(a.layer,c.PLACES)
            # Están todas las capas de app, menos Claude, que no cabe.
            self.assertEqual({v for k,v in a.actions.items() if k!='0'},{n for n in b.layers.data['capas'] if b.layers.apps(n)}-{'Claude'})
            # Cerrada: avisa, no la abre y el menú sigue.
            find.return_value=None
            a.press('8')
            self.assertEqual((a.layer,a.notice[0]),(c.PLACES,'VS Code · Sin ventana abierta'))
            a.press('6')
            self.assertIn('pestaña',a.notice[1])
            lift.assert_not_called()
            # Abierta: la trae y abre la capa solo cuando ya está al frente.
            find.return_value=5
            a.press('8')
            lift.assert_called_once_with(5)
            self.assertEqual(a.layer,c.PLACES)
            self.assertTrue(find.call_args.args[0]('code.exe'))
            self.assertFalse(find.call_args.args[0]('chrome.exe'))
            self.fg.return_value='code.exe'
            a.tick()
            self.assertEqual(a.layer,'Código')
            # Ya al frente: entra directo.
            a.set_layer(c.PLACES)
            a.press('7')
            self.assertEqual(a.layer,'VS Code')
            lift.assert_called_once()
            self.send.assert_not_called()

    def test_find_window(self):
        names={1:'code.exe',2:'code.exe',3:'explorer.exe',4:'explorer.exe',5:'chrome.exe',6:'chrome.exe',7:'Code.exe'}
        titles={1:'',2:'Oculta',3:'Barra',4:'Proyectos',5:'Correo - Google Chrome',6:'Solo - YouTube - Google Chrome',7:'server.py'}
        gui=b.win32gui
        with patch.object(gui,'EnumWindows',side_effect=lambda f,x:[f(w,x) for w in names]), \
                patch.object(gui,'GetWindowText',side_effect=titles.get),patch.object(gui,'IsWindowVisible',side_effect=lambda w:w!=2), \
                patch.object(gui,'GetWindow',return_value=0) as owner, \
                patch.object(gui,'GetClassName',side_effect=lambda w:'CabinetWClass' if w==4 else 'Otra'), \
                patch.object(b.win32process,'GetWindowThreadProcessId',side_effect=lambda w:(0,w)), \
                patch.object(b.psutil,'Process',side_effect=lambda pid:Mock(**{'name.return_value':names[pid]})):
            found={n:b.find_window(lambda app,n=n:n in b.layers.available(app)) for n in ('VS Code','Código','Carpetas','YouTube','Navegador','REAPER')}
            self.assertEqual(found,{'VS Code':7,'Código':7,'Carpetas':4,'YouTube':6,'Navegador':5,'REAPER':None})
            owner.return_value=9
            self.assertIsNone(b.find_window(lambda app:True))

    def test_second_app_layer(self):
        for app,first,second in [('code.exe','VS Code','Código'),('reaper.exe','REAPER','Edición'),
                ('claude.exe','Claude',c.FREE),('notepad.exe',c.FREE,c.FREE),('explorer.exe',c.FREE,c.FREE),
                ('explorer.exe#carpeta','Carpetas',c.FREE),('chrome.exe','Navegador',c.FREE),('chrome.exe#youtube','YouTube','Navegador')]:
            self.assertEqual((b.layers.menu(app)['7'],b.layers.menu(app,c.MORE)['4']),(first,second),app)
        self.assertEqual(b.layers.menu(None,c.MORE)['4'],'Código')
        self.assertEqual(c.program_name('explorer.exe#carpeta'),'Explorador')
        a=self.layered('code.exe')
        a.press('0')
        a.press('0')
        a.press('4')
        self.assertEqual(a.layer,'Código')
        a.press('4')
        self.assertEqual(self.send.call_args_list,[call(17),call(75),call(75,True),call(17,True),call(17),call(67),call(67,True),call(17,True)])

    def test_sibling(self):
        l=b.layers
        self.assertEqual(l.sibling('VS Code','code.exe'),'000 4 · Código')
        self.assertEqual(l.sibling('Código','code.exe'),'0 7 · VS Code')
        self.assertEqual(l.sibling('Navegador','chrome.exe#youtube'),'0 7 · YouTube')
        for name,app in (('Claude','claude.exe'),('Windows','code.exe'),('VS Code',None),(c.MENU,'code.exe'),('Práctica','')):
            self.assertEqual(l.sibling(name,app),'',name)
        # Los toques que se muestran llevan de verdad a la otra capa.
        with patch.object(b,'front_place',return_value='code.exe'),patch.object(b.time,'monotonic',return_value=10) as now:
            a=self.layered('code.exe')
            a.layer_app='code.exe'
            a.set_layer('VS Code')
            for name in ('Código','VS Code'):
                for key in l.sibling(a.layer,'code.exe').split(' · ')[0].replace(' ',''):
                    now.return_value+=.1
                    a.press(key)
                self.assertEqual(a.layer,name)

    def test_stop_key(self):
        with patch.object(b,'practice',practica.Practice(Mock())) as practice:
            a=self.layered('')
            a.hud=Mock()
            b.stop.clear()
            self.addCleanup(b.stop.set)
            def shown():
                a.set_layer(c.MORE)
                a.update_hud()
                args=a.hud.show.call_args.args
                return args[2]['1'],args[7]['1']['texto']
            self.assertEqual(shown(),(c.FREE,''))
            a.press('1')
            self.assertEqual(a.layer,c.MORE)
            practice.run('metronomo','alternar',0)
            self.assertEqual(shown(),('Parar','Parar metrónomo'))
            practice.run('tiempo',5,0)
            self.assertEqual(shown(),('Parar','Parar todo'))
            a.press('1')
            self.assertEqual((a.layer,practice.on,practice.ends),(None,False,None))
            practice.play.assert_called_with(None)

    def test_admin_window(self):
        a=self.layered('')
        a.set_layer(None)
        with patch.object(b.win32gui,'GetForegroundWindow',return_value=5) as front, \
                patch.object(acciones,'shielded',return_value=True) as look:
            b.shielded.last=None,False
            self.addCleanup(setattr,b.shielded,'last',(None,False))
            for action,warned in (('Recorte',True),('Fecha',True),('GitHub',False),('5 min',False)):
                with patch.object(a,'run_action',return_value=''):
                    a.act('1',False,action)
                self.assertEqual(bool(a.notice),warned,action)
            look.assert_called_once()
            front.return_value,look.side_effect=6,OSError
            a.act('1',False,'Recorte')
            self.assertIsNone(a.notice)

    def test_viewer_deck_memory(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'estado.json'
            state=bandeja.State(path)
            self.assertTrue(state['capas'])
            with patch.object(b,'state',state):
                a=self.app()
                a.handle_view('vista','teclado')
                self.assertFalse(bandeja.State(path)['capas'])
                a.handle_view('vista','capas')
                self.assertTrue(bandeja.State(path)['capas'])

    def test_practice_memory(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'estado.json'
            state=bandeja.State(path)
            with patch.object(b,'state',state),patch.object(b,'practice',practica.Practice(Mock())):
                a=self.app()
                for kind,value in (('tempo',5),('metronomo','compas'),('subida',4),('meta',40)):
                    a.run_action(kind,value)
            p=practica.Practice(Mock())
            p.restore(bandeja.State(path)['practica'])
            self.assertEqual((p.bpm,p.beats,p.bars,p.goal,p.on),(95,3,4,40,False))
            for bad in ({'tempo':9999,'compas':'4','tramo':True,'meta':None},{}):
                p=practica.Practice(Mock())
                p.restore(bad)
                self.assertEqual(p.saved(),practica.Practice(Mock()).saved())
            path.write_text('{"aceptado":true,"practica":[1]}')
            self.assertEqual((bandeja.State(path)['practica'],bandeja.State(path)['aceptado']),({},True))

    def test_rescue(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'capas.json'
            path.write_bytes((b.ROOT/'capas.json').read_bytes())
            own=path.with_name('capas.propias.json')
            own.write_text(json.dumps({
                'capas':{'Textos':{'teclas':{'7':'Saludo','8':'Ya no existe'}},'Mía':{'app':'','teclas':{'7':'Recorte'}},'NUX':{'fija':True}},
                'acciones':{'Saludo':['texto','Hola']},'estilo':{'NUX':{'color':'#ffffff'},'Vieja':{'icono':'star'}}}),encoding='utf8')
            l=c.Layers(path,b.cfg)
            self.assertIsNone(l.error)
            self.assertEqual((l.actions('Textos')['7'],l.actions('Textos')['8']),('Saludo',c.FREE))
            self.assertEqual((l.actions('Mía')['7'],l.pinned('NUX'),l.look('NUX')[1]),('Recorte',True,'#ffffff'))
            self.assertIn('Textos teclas 8, Vieja icono',l.warning)
            # Archivo ilegible: vale la copia más nueva que se pueda leer.
            own.write_bytes(b'\0'*40)
            path.with_name('capas.propias.2026-12-25.json').write_text('{"capas":{"NUX":{"fija":true}}}')
            path.with_name('capas.propias.2026-12-26.json').write_text('{')
            l=c.Layers(path,b.cfg)
            self.assertTrue(l.pinned('NUX'))
            self.assertIn('copia 2026-12-25',l.warning)
            path.with_name('capas.propias.2026-12-25.json').unlink()
            l=c.Layers(path,b.cfg)
            self.assertIn('ni sus copias',l.error)
            self.assertEqual(l.menu()['8'],'Windows')
            self.assertRaises(ValueError,l.hold,'NUX',0)

    def test_nux_unplugged(self):
        midi,out=self.pedalera(),b.queue.Queue()
        midi.MidiIn().close_port.side_effect=OSError('sin USB')
        pedal=nux.Pedal(lambda *a:out.put(a),lambda:midi)
        with patch.object(nux,'IDLE',.05):
            pedal.send('leer')
            out.get(timeout=5)
            nux.time.sleep(.3)
            self.assertTrue(pedal.thread.is_alive())
            pedal.send('leer')
            self.assertTrue(out.get(timeout=5)[1])

    def test_restart(self):
        a=self.app()
        a.tray=Mock(clicks=b.queue.Queue())
        with patch.object(b,'outdated',side_effect=[False,True]) as look,patch.object(b.time,'monotonic',return_value=100) as now:
            for value in (100,130,161,300):
                now.return_value=value
                a.watch_files()
            self.assertEqual(look.call_count,2)
            a.tray.notify.assert_called_once()
        with patch.object(b.subprocess,'Popen') as run:
            a.tray_command('reiniciar')
            self.assertEqual(run.call_args.args[0][-1],'--reiniciar')
            run.side_effect=OSError('no')
            with patch.object(b.registro,'write'):
                a.tray_command('reiniciar')
            self.assertIn('Iniciar.cmd',a.tray.notify.call_args.args[0])
        with patch.object(bandeja,'take_turn',return_value=False),patch.object(bandeja,'outdated',return_value=False), \
                patch.object(bandeja,'replace',return_value=True) as replace,patch.object(bandeja.psutil,'Process'), \
                patch.dict(sys.modules,win32gui=Mock(),win32process=Mock()):
            sys.modules['win32process'].GetWindowThreadProcessId.return_value=(1,77)
            self.assertFalse(bandeja.first_instance(True))
            replace.assert_not_called()
            self.assertTrue(bandeja.first_instance(True,True))

    def test_taken_key(self):
        def run(busy):
            held=set()
            def register(window,ident,mods,vk):
                if (vk-96,mods&6) in busy:
                    return False
                held.add(ident)
                return True
            with patch.object(b,'user') as user,patch.object(b.ct,'windll'):
                user.RegisterHotKey.side_effect=register
                user.UnregisterHotKey.side_effect=lambda window,ident:held.remove(ident)
                user.PeekMessageW.return_value=0
                user.MsgWaitForMultipleObjects.side_effect=lambda *_:(registered.append(len(held)),b.stop.set())
                registered=[]
                b.stop.clear()
                try:
                    b.listen(list('0123456789'),b.queue.Queue())
                finally:
                    b.stop.set()
            self.assertFalse(held)
            return b.events.get_nowait(),registered
        self.assertEqual(run(set()),(('ok',[]),[30]))
        self.assertEqual(run({(4,0),(7,6)}),(('ok',['4','7']),[24]))
        self.assertEqual(run({(0,0)}),(('error','Otro programa usa Num 0'),[]))
        a=self.app()
        a.tray,a.next_look=Mock(clicks=b.queue.Queue()),float('inf')
        b.events.put(('ok',['4']))
        a.tick()
        self.assertEqual(a.notice[0],'Otro programa usa Num 4')
        a.tray.notify.assert_called_once()

    def test_late_press(self):
        a=self.app()
        b.stop.clear()
        self.addCleanup(b.stop.set)
        a.press,a.r.after=Mock(),Mock()
        now=b.time.monotonic()
        for wait in (0,1,3):
            b.events.put(('key',('4',0),now-wait))
        a.tick()
        self.assertEqual([v.args[2] for v in a.press.call_args_list],[now,now-1])
        # Soltar las teclas de la voz no se descarta nunca.
        a.press.reset_mock()
        a.held,a.until=[17],now+45
        b.events.put(('key',('7',0),now-3))
        a.tick()
        a.press.assert_called_once()
        a.held=[]
        a.tray=Mock()
        a.tray.clicks=b.queue.Queue()
        a.tray.clicks.put('revisar')
        a.tray_command=Mock()
        a.tick()
        a.tray_command.assert_not_called()
        a.r.after.assert_any_call(1,a.tray_command,'revisar')

    def test_num_lock(self):
        a=self.app()
        b.stop.clear()
        self.addCleanup(b.stop.set)
        with patch.object(b.win32api,'GetKeyState') as lock:
            def read(value):
                lock.return_value,a.notice=value,None
                a.watch_lock()
                return bool(a.notice)
            # Apagado desde el principio ya lo avisa el arranque.
            self.assertEqual([read(v) for v in (0,1,1,0,0,1,-127,-128)],[False,False,False,True,False,False,False,True])
            b.stop.set()
            self.assertEqual([read(1),read(0)],[False,False])

    def test_sheet_key(self):
        a=self.layered('')
        a.open_sheet=Mock()
        a.set_layer(c.MORE)
        with patch.object(b.threading,'Thread',side_effect=lambda target,daemon:Mock(start=target)):
            a.press('3')
        a.open_sheet.assert_called_once_with()
        self.assertIsNone(a.layer)

    def test_system_layer(self):
        with patch.object(acciones.os,'startfile',create=True) as start:
            a=self.layered('')
            for key in '0058':
                a.press(key)
            self.assertEqual(self.send.call_args_list,[call(17),call(91),call(86),call(86,True),call(91,True),call(17,True)])
            a.set_layer('Sistema')
            a.press('9')
            start.assert_called_once_with('ms-settings:bluetooth')

    def test_places(self):
        with patch.object(b,'front_title') as title,patch.object(b.win32gui,'GetClassName',create=True) as kind:
            title.return_value='(2) Blues en La - YouTube - Google Chrome'
            a=self.layered('chrome.exe','7')
            self.assertEqual(a.layer,'YouTube')
            a.press('7')
            self.assertEqual(self.send.call_args_list,[call(16),call(188),call(188,True),call(16,True)])
            # En otra pestaña las letras sueltas no se envían.
            self.send.reset_mock()
            title.return_value='Correo - Google Chrome'
            a.press('8')
            self.send.assert_not_called()
            self.assertIsNone(a.layer)
            for text in ('Cómo usar YouTube - Blog - Google Chrome','YouTube Music - Google Chrome'):
                title.return_value=text
                self.assertEqual(b.front_place(),'chrome.exe')
            self.fg.return_value='explorer.exe'
            for name,place in (('CabinetWClass','explorer.exe#carpeta'),('Progman','explorer.exe'),('Shell_TrayWnd','explorer.exe')):
                kind.return_value=name
                self.assertEqual(b.front_place(),place)

    def test_menu_shortcut(self):
        a=self.layered('')
        with patch.object(b.acciones,'open_shortcut') as shortcut:
            a.set_layer(c.MORE)
            self.assertEqual((a.actions['7'],a.actions['8']),('Textos','Hub'))
            a.press('8')
            shortcut.assert_called_once_with('Hub Trabajo Compartido')
        self.assertIsNone(a.layer)
        data=json.loads(json.dumps(b.layers.data))
        for bad in ('Enviar','Estado','Nada','Claude'):
            data['menu2']['9']=bad
            self.assertRaises(ValueError,b.layers.check,data)

    def test_pinned_layer(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'capas.json'
            path.write_text(b.layers.path.read_text(encoding='utf8'),encoding='utf8')
            l=c.Layers(path,b.cfg)
            l.hold('REAPER',0)
            l.hold('NUX',40)
            self.assertEqual((l.pinned('REAPER'),l.pinned('NUX'),l.seconds('NUX')),(True,False,40))
            self.assertEqual(json.loads(l.own_path.read_text(encoding='utf8'))['capas'],{'REAPER':{'fija':True},'NUX':{'fija':False,'cierre_s':40}})
            for bad in (('Nada',0),('REAPER',1),('REAPER','6'),('REAPER',True)):
                self.assertRaises(ValueError,l.hold,*bad)
            b.stop.clear()
            self.addCleanup(b.stop.set)
            with patch.object(b,'layers',l),patch.object(b,'front_window',return_value=0):
                a=self.layered('reaper.exe','7')
                a.hud=Mock()
                a.press('8')
                self.assertEqual((a.layer,self.send.call_args_list),('REAPER',[call(32),call(32,True)]))
                a.update_hud()
                self.assertEqual(a.hud.show.call_args.args,('REAPER','Play / Stop'))
                with patch.object(b.time,'monotonic',return_value=a.layer_until+999):
                    a.tick()
                self.assertEqual(a.layer,'REAPER')
                self.assertEqual(a.hud.show.call_args.args,('REAPER','Fija · El 0 vuelve al menú'))
                # En otra app suelta las teclas y al volver sigue.
                self.send.reset_mock()
                self.fg.return_value='notepad.exe'
                a.tick()
                self.assertIsNone(a.layer)
                self.fg.return_value='reaper.exe'
                a.tick()
                self.assertEqual(a.layer,'REAPER')
                # Con el 0 sale de verdad.
                a.press('0')
                a.press('0')
                a.tick()
                self.assertEqual((a.layer,a.kept),(None,None))
                self.send.assert_not_called()
            l.restore('REAPER')
            self.assertFalse(l.pinned('REAPER'))

    def test_undo_and_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'capas.json'
            path.write_text(b.layers.path.read_text(encoding='utf8'),encoding='utf8')
            for day in range(1,10):
                (path.parent/f'capas.propias.2026-01-0{day}.json').write_text('{}')
            l=c.Layers(path,b.cfg)
            self.assertRaises(ValueError,l.undo)
            l.assign('REAPER','1','Buscar')
            first=l.own_path.read_text(encoding='utf8')
            l.place(c.MENU,'1','Apps')
            l.place(c.MENU,'1','Apps')
            l.undo()
            self.assertEqual((l.menu()['1'],l.own_path.read_text(encoding='utf8')),('Git',first))
            with patch.object(b,'layers',l):
                a=self.app()
                a.handle_view('deshacer','')
                self.assertEqual(l.actions('REAPER')['1'],'Deshacer')
                a.handle_view('deshacer','')
                a.info.config.assert_called_with(text='Sin guardar. No hay cambios para deshacer')
            copies=sorted(path.parent.glob('capas.propias.????-??-??.json'))
            self.assertEqual(len(copies),7)
            self.assertEqual(copies[-1].read_text(encoding='utf8'),first)

    def test_large_notice(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'estado.json'
            with patch.object(b,'state',b.State(path)):
                a=self.app()
                a.hud,a.tray=Mock(size=1),Mock()
                a.tray_command('grande')
                self.assertEqual((a.hud.size,a.tray.large,b.State(path)['grande']),(1.3,True,True))
                a.tray_command('grande')
                self.assertEqual((a.hud.size,b.State(path)['grande']),(1,False))
        hud=c.Hud.__new__(c.Hud)
        hud.api,hud.size=True,1.3
        for scale,height,expected in ((1.75,1920,2.275),(1.75,1200,2.21),(1.5,700,1.5)):
            with patch.object(pantalla,'front',return_value=(scale,(0,0,1920,height))):
                self.assertAlmostEqual(hud.place()[0],expected,delta=.01)

    def test_text_fields(self):
        with patch.object(acciones.time,'strftime',side_effect=lambda f:{'%d-%m-%Y':'27-12-2026','%H:%M':'16:05'}[f]), \
                patch.object(acciones,'type_text') as text:
            self.assertEqual(acciones.fill('Reunión {fecha} a las {hora} {otro}'),'Reunión 27-12-2026 a las 16:05 {otro}')
            a=self.app()
            a.run_action(*b.layers.data['acciones']['Fecha'])
            self.assertEqual(text.call_args.args[0],'27-12-2026')

    def test_sheet(self):
        how=[v for _,part in hoja.groups(b.layers) for v in part]
        names=[n for n,_ in how]
        self.assertEqual(sorted(names),sorted([*c.PAGES,*b.layers.data['capas']]))
        how=dict(how)
        self.assertEqual([how[n] for n in (c.MENU,'Windows','Práctica','VS Code','Código','YouTube','Carpetas')],
                         ['00','00 8','00 00 9','00 00 2 7','00 00 2 8','00 00 2 6','00 00 2 3'])
        with tempfile.TemporaryDirectory() as folder,patch.object(b,'ROOT',Path(folder)), \
                patch.object(b.os,'startfile',create=True) as start:
            self.app().open_sheet()
            path=start.call_args.args[0]
            self.assertGreater(path.stat().st_size,50000)

    def test_review_status(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            self.assertEqual(revision.version(root),'desconocida')
            log=root/'CHANGELOG.md'
            log.write_text('# Cambios\n\n## Sin publicar\n\n## 1.0.2 (hoy)\n\n- Algo\n',encoding='utf8')
            self.assertEqual(revision.version(root),'1.0.2')
            log.write_text('# Cambios\n\n## Sin publicar\n\n- Nuevo\n\n## 1.0.2 (hoy)\n\n- Algo\n',encoding='utf8')
            (root/'.git').mkdir()
            (root/'.git'/'HEAD').write_text('ref: refs/heads/main\n')
            (root/'.git'/'packed-refs').write_text('# pack\nabcdef0123456789 refs/heads/main\n')
            self.assertEqual(revision.version(root),'1.0.2 y cambios posteriores (abcdef0)')
            (root/'.git'/'refs'/'heads').mkdir(parents=True)
            (root/'.git'/'refs'/'heads'/'main').write_text('1234567890\n')
            self.assertIn('(1234567)',revision.version(root))
            with patch.object(revision.registro,'PATH',root/'botonera.log'):
                self.assertEqual(revision.last_error(),'ninguno')
                for text in ('uno','dos'):
                    try:
                        raise ValueError(text)
                    except ValueError as exc:
                        revision.registro.write(exc)
                self.assertRegex(revision.last_error(),r'^\d\d-\d\d-\d{4} \d\d:\d\d:\d\d · ValueError: dos$')
                self.assertTrue(revision.report([(True,'Git','')],True).splitlines()[-2].endswith('activo'))

    def test_review(self):
        load=Mock()
        load().MidiIn().get_ports.return_value=['NUX MG-50Li MIDI 1']
        with patch.object(acciones,'find_shortcut',side_effect=lambda n:n!='DeepSeek Harness'), \
                patch.object(revision,'protocol',return_value=False),patch.object(revision.Path,'is_file',return_value=True), \
                patch.object(revision.Path,'is_dir',return_value=True),patch.object(revision.shutil,'which',return_value='git'), \
                patch.object(acciones.os,'startfile',create=True) as start:
            items=revision.collect(b.cfg,b.layers.data,True,load,True)
            text=revision.report(items)
            self.assertEqual([n for ok,n,_ in items if not ok],['DSH','Codex','Bluetooth'])
            self.assertIn('✗ DSH: No hay un acceso llamado DeepSeek Harness',text)
            self.assertIn('NUX MG-50Li',text.splitlines()[-1])
            with patch.object(b.messagebox,'showinfo') as show:
                with patch.object(b,'autostart',return_value=True),patch.object(b.pedal,'load',load):
                    self.app().tray_command('revisar')
            self.assertIn('Falta revisar',show.call_args.args[1])
            start.assert_not_called()
        load().MidiIn().open_port.assert_not_called()
        self.assertTrue(revision.report([(True,'Git','')]).startswith('Todo en orden.'))

    def test_practice(self):
        sound=Mock()
        p=practica.Practice(sound)
        # Los golpes caen en su lugar, con el primero de cada compás más fuerte.
        for bpm,beats in ((90,4),(133,3),(240,6)):
            data=memoryview(practica.track(bpm,beats)).cast('h')
            count=round(len(data)/practica.RATE*bpm/60)
            self.assertEqual(count%beats,0)
            for i in (0,1,beats,count-1):
                at=round(i*60/bpm*practica.RATE)
                self.assertEqual(max(data[at-9:at],default=0) if i else 0,0)
                self.assertEqual(max(data[at:at+40])>18000,i%beats==0)
        self.assertEqual(p.run('tempo',5,0),'95 BPM · 4/4')
        sound.assert_not_called()
        p.run('metronomo','alternar',0)
        self.assertEqual(p.run('metronomo','compas',0),'95 BPM · 3/4')
        self.assertEqual(sound.call_count,2)
        for when in (10,10.5,11,11.5):
            p.run('metronomo','marcar',when)
        self.assertEqual(p.bpm,120)
        # Un toque aislado, después de una pausa, no cambia el tempo.
        p.run('metronomo','marcar',20)
        self.assertEqual(p.bpm,120)
        p.stop()
        sound.assert_called_with(None)
        p.tempo(999)
        self.assertEqual(p.bpm,240)
        with patch.object(practica.time,'monotonic',return_value=100) as now:
            self.assertEqual(p.run('tiempo',5,0),'240 BPM · 3/4 · 5:00')
            now.return_value=399
            self.assertIsNone(p.finished())
            now.return_value=400
            self.assertEqual((p.finished(),p.finished()),(5,None))
        sound.side_effect=RuntimeError
        self.assertRaises(RuntimeError,p.run,'metronomo','alternar',0)
        self.assertFalse(p.on)

    def test_trainer(self):
        # El cambio de tempo cae en el primer golpe de su compás.
        data=memoryview(practica.ramp([(60,4),(120,4)],4)).cast('h')
        self.assertEqual(len(data),6*practica.RATE)
        for second,strong in ((0,True),(3,False),(4,True),(4.5,False),(5.5,False)):
            at=round(second*practica.RATE)
            self.assertEqual(max(data[at:at+40])>18000,strong,second)
        sound=Mock()
        p=practica.Practice(sound)
        with patch.object(practica.time,'monotonic',return_value=100) as now:
            self.assertEqual(p.run('subida',2,0),'90 a 110 BPM · 4/4')
            self.assertTrue(p.on)
            self.assertEqual([v for v,_ in p.parts()],[90,95,100,105,110])
            now.return_value=100+8*60/90+.01
            self.assertEqual(p.current(),95)
            now.return_value=100+practica.seconds(p.parts())+.01
            self.assertEqual(p.current(),90)
            self.assertEqual(p.run('meta',40,0),'90 a 130 BPM · 4/4')
            self.assertEqual(p.run('subida',0,0),'90 BPM · 4/4')
        p.tempo(238)
        p.bars=2
        self.assertEqual([v for v,_ in p.parts()],[238,240])
        p.tempo(240)
        self.assertEqual([v for v,_ in p.parts()],[240])
        with patch.object(b,'practice',practica.Practice(Mock())):
            a=self.layered('')
            a.hud=Mock()
            a.set_layer('Entrenador')
            a.press('5')
            b.stop.clear()
            self.addCleanup(b.stop.set)
            a.update_hud()
            looks=a.hud.show.call_args.args[7]
            self.assertEqual([k for k,v in looks.items() if v.get('marcada')],['5','1'])

    def test_viewer_fits(self):
        import gemelo
        for room,size in (((1097,637),(1080,621)),((1920,1040),(1080,800)),((600,400),(640,480))):
            with patch.object(pantalla,'room',return_value=room):
                self.assertEqual(gemelo.size(),size)
        with patch.object(pantalla,'room',side_effect=OSError):
            self.assertEqual(gemelo.size(),(1080,800))

    def test_steady_and_rising(self):
        """Práctica suena siempre a tempo fijo, aunque Entrenador recuerde una subida."""
        with patch.object(b,'practice',practica.Practice(Mock())) as p,patch.object(b,'state',Mock()):
            p.restore({'tramo':4})
            a=self.layered('')
            a.set_layer('Práctica')
            a.press('8')
            self.assertEqual((p.on,p.climbs(),p.describe()),(True,False,'90 BPM · 4/4'))
            # Mirar otra capa no cambia lo que suena.
            a.set_layer('Entrenador')
            self.assertFalse(p.climbs())
            a.press('8')
            a.press('8')
            self.assertEqual((p.on,p.climbs()),(True,True))
            a.set_layer('Práctica')
            self.assertTrue(p.climbs())
            a.press('8')
            a.press('8')
            self.assertEqual((p.on,p.climbs(),p.bars),(True,False,4))

    def test_rescue_order(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'capas.json'
            path.write_bytes((b.ROOT/'capas.json').read_bytes())
            path.with_name('capas.propias.json').write_text(json.dumps({
                'acciones':{'Mi rutina':['rutina',['Mi web']],'Mi web':['enlace','https://example.com']},
                'capas':{'Textos':{'teclas':{'7':'Mi rutina','8':'Ya no existe'}}}}),encoding='utf8')
            l=c.Layers(path,b.cfg)
            self.assertEqual(l.actions('Textos')['7'],'Mi rutina')
            self.assertIn('No se pudo usar: Textos teclas 8.',l.warning)

    def test_window_gone(self):
        with patch.object(b,'foreground',return_value='explorer.exe'), \
                patch.object(b.win32gui,'GetClassName',create=True,side_effect=b.win32gui.error):
            self.assertEqual(b.front_place(),'explorer.exe')
        for title in ('Tema - YouTube - Google Chrome – Fuad','Tema - YouTube - Google Chrome','YouTube - Google Chrome'):
            self.assertEqual(acciones.site('chrome.exe',title,('YouTube',)),'YouTube')
        self.assertIsNone(acciones.site('chrome.exe','YouTube - Wikipedia - Google Chrome',('YouTube',)))

    def test_practice_layer(self):
        with patch.object(b,'practice',practica.Practice(Mock())) as p:
            a=self.layered('')
            a.hud=Mock()
            a.set_layer('Práctica')
            for key in '989':
                a.press(key)
            self.assertEqual((a.layer,p.on,p.bpm),('Práctica',True,100))
            a.hud.reset_mock()
            a.flash=None
            b.stop.clear()
            self.addCleanup(b.stop.set)
            a.update_hud()
            self.assertEqual(a.hud.show.call_args.args[0],'100 BPM · 4/4')
            self.assertEqual(a.hud.show.call_args.args[7]['4']['cifra'],'4/4')
            self.assertEqual(a.hud.show.call_args.args[3],'8')
            a.set_layer(None)
            self.assertTrue(p.on)
            p.minutes,p.ends=5,.01
            with patch.object(b,'front_window',return_value=0):
                a.tick()
            self.assertEqual(a.notice[0],'Tiempo cumplido')
            a.disable()
            self.assertFalse(p.on)
            self.send.assert_not_called()

    def test_terminal_layer(self):
        self.assertEqual(c.program_name('miapp.exe'),'Miapp')
        a=self.layered('windowsterminal.exe','7')
        self.assertEqual(a.layer,'Terminal')
        a.press('4')
        self.assertEqual(self.send.call_args_list,[call(38),call(38,True)])
        self.assertEqual(a.layer,'Terminal')
        # Ninguna tecla ejecuta un comando ni interrumpe el que está en marcha.
        for name in b.layers.data['capas']['Terminal']['teclas'].values():
            self.assertNotEqual(b.layers.data['atajos'][name][-1],13)
            self.assertNotEqual(b.layers.data['atajos'][name],[17,67])

    def test_layer_action(self):
        a=self.layered(number='7')
        a.press('7')
        self.assertEqual(self.send.call_args_list,[call(17),call(82),call(82,True),call(17,True)])
        self.assertIsNone(a.layer)
        self.assertEqual(a.actions['7'],'Claude voz')

    def test_layer_repeat_and_timeout(self):
        a=self.layered('',number='8')
        a.press('3')
        a.press('3')
        self.assertEqual(self.send.call_args_list,[call(175),call(175,True)]*2)
        self.assertEqual(a.layer,'Windows')
        with patch.object(b.time,'monotonic',return_value=a.layer_until):
            a.tick()
        self.assertIsNone(a.layer)

    def test_layer_other_app(self):
        a=self.layered(number='7')
        self.fg.return_value='chrome.exe'
        a.press('7')
        self.send.assert_not_called()
        self.assertIsNone(a.layer)

    def test_layer_simulated(self):
        with patch.object(b,'keyevent') as send:
            a=self.app()
            a.press('0',True)
            a.press('0',True)
            a.press('7',True)
            self.assertEqual(a.layer,'VS Code')
            a.press('1',True)
            send.assert_not_called()

    @patch.object(b.App,'reserve_home')
    def test_voice_before_layers(self,reserve):
        with patch.object(b,'keyevent'),patch.object(b,'foreground',return_value=''):
            a=self.app()
            a.press('7')
            self.assertEqual(a.held,[163,161])
            a.press('0')
            self.assertFalse(a.held)
            self.assertIsNone(a.pending)

    def pedalera(self,slot=0,scene=0,mute=False,busy=False):
        """Puertos MIDI falsos que responden como la MG-50Li."""
        replies,sent,state=[],[],dict(slot=slot,scene=scene,bank=0)
        def send(data):
            sent.append(list(data))
            if data[:7]==[*nux.STORED,0] and not mute:
                body=nux.unpack(data[7:-1])
                block=bytearray(71)
                block[46:57]=b'Clean Suave'
                replies.append(([*nux.STORED,2,*nux.pack(body+bytes(block)),0xF7],0))
            elif data==nux.ASK and not mute:
                replies.append(([*nux.REPLY,2,state['slot']&127,state['slot']>>7,state['scene'],0,0,0,0,0xF7],0))
            elif data[:2]==[0xBF,84]:
                state['bank']=data[2]
            elif data[:2]==[0xBF,85]:
                state['slot']=state['bank']*3+data[2]
            elif data[:2]==[0xBF,93]:
                state['scene']=data[2]
        midi=Mock()
        for side in (midi.MidiIn(),midi.MidiOut()):
            side.get_ports.return_value=['Otro','MG-50Li MIDI 1']
        midi.MidiIn().get_message.side_effect=lambda:replies.pop(0) if replies else None
        midi.MidiOut().send_message.side_effect=send
        if busy:
            midi.MidiOut().open_port.side_effect=SystemError('ocupado')
        midi.sent=sent
        return midi

    def test_nux_actions(self):
        for start,job,sent,text in [
            ((0,0),('mover',-1),[[0xBF,84,98],[0xBF,85,2]],'99C · Escena 1'),
            ((296,0),('mover',3),[[0xBF,84,0],[0xBF,85,2]],'01C · Escena 1'),
            ((291,1),('mover',1),[[0xBF,84,97],[0xBF,85,1]],'98B · Escena 2'),
            ((0,0),('preset','90A'),[[0xBF,84,89],[0xBF,85,0]],'90A · Escena 1'),
            ((291,0),('escena',3),[[0xBF,93,2]],'98A · Escena 3'),
            ((0,0),('afinador',0),[[0xB0,6,37]],'Afinador enviado'),
            ((291,0),('leer',0),[],'98A · Escena 1')]:
            with self.subTest(job=job):
                midi=self.pedalera(*start)
                self.assertEqual(nux.Port(midi).run(*job)[0],text)
                self.assertEqual([m for m in midi.sent if m!=nux.ASK],sent)

    def test_nux_name(self):
        # Mismo pedido que arma preset_request(3,1,272) en nux-mg50li-mcp.
        self.assertEqual(nux.unpack(nux.pack(nux.name_header(3)))[:12],nux.name_header(3))
        midi=self.pedalera()
        self.assertEqual(nux.Port(midi).name(291),'Clean Suave')
        self.assertEqual([m[5:7] for m in midi.sent],[[0x0B,0]])
        self.assertEqual(nux.Port(self.pedalera(mute=True)).name(291,.02),'')
        out,names=queue.Queue(),queue.Queue()
        pedal=nux.Pedal(lambda *a:out.put(a),lambda:self.pedalera(268),lambda *a:names.put(a))
        pedal.send('leer')
        self.assertEqual(names.get(timeout=5),(268,'Clean Suave'))
        self.assertEqual(out.get(timeout=5)[1],(268,1))
        self.assertEqual(nux.describe((268,1),'Clean Suave'),'90B Clean Suave · Escena 1')

    def test_claude_layer(self):
        self.assertEqual(b.layers.menu('claude.exe')['7'],'Claude')
        self.assertEqual(b.layers.menu('antigravity.exe')['7'],'Antigravity')
        self.assertEqual(b.layers.menu('notepad.exe')['7'],b.FREE)

    def test_routines(self):
        with patch.object(b.App,'launch') as launch,patch.object(b.acciones,'open_shortcut') as shortcut, \
                patch.object(b.acciones,'open_terminal') as terminal:
            a=self.app()
            actions=b.layers.data['acciones']
            self.assertEqual(a.run_action(*actions['Programar']),'Rutina lista')
            launch.assert_called_once_with('VS Code')
            terminal.assert_not_called()
            shortcut.assert_not_called()
            # Si algo falla, abre lo demás y lo dice.
            launch.side_effect=ValueError('ruta')
            with self.assertRaisesRegex(ValueError,'No abrió: REAPER$'):
                a.run_action(*actions['Tocar guitarra'])
            shortcut.assert_called_with('Focusrite Control 2')
        for step in ('Enviar','Resumir','Programar','No existe'):
            data=json.loads(json.dumps(b.layers.data))
            data['acciones']['Prueba']=['rutina',[step]]
            self.assertRaises(ValueError,b.layers.check,data)

    def test_own_name(self):
        info=marca.version_info()
        self.assertEqual(int.from_bytes(info[:2],'little'),len(info))
        for text in ('FileDescription','Mini Numpad L99'):
            self.assertIn(text.encode('utf-16le'),info)
        group,images=marca.icon_group(marca.ICON.read_bytes(),201)
        self.assertEqual(len(group),6+14*len(images))
        with patch.object(marca.sys,'prefix','a'),patch.object(marca.sys,'base_prefix','b'), \
                patch.object(marca,'build',return_value='x.exe') as build,patch.object(marca.subprocess,'Popen') as popen:
            popen.return_value.wait.side_effect=marca.subprocess.TimeoutExpired('x',3)
            self.assertTrue(marca.relaunch('botonera.py',['--mini']))
            self.assertEqual(popen.call_args[0][0],['x.exe','botonera.py','--mini','--propio'])
            self.assertFalse(marca.relaunch('botonera.py',['--propio']))
            # Si el ejecutable no parte o no se puede crear, sigue con Python.
            popen.return_value.wait.side_effect=[1]
            self.assertFalse(marca.relaunch('botonera.py',[]))
            build.side_effect=OSError
            self.assertFalse(marca.relaunch('botonera.py',[]))

    def test_nux_failures(self):
        midi=self.pedalera(mute=True)
        with patch.object(nux.time,'sleep'):
            self.assertRaises(RuntimeError,nux.Port(midi).run,'mover',1)
        self.assertEqual(midi.sent,[nux.ASK])
        midi=self.pedalera(busy=True)
        self.assertRaisesRegex(RuntimeError,'ocupada',nux.Port,midi)
        midi.MidiIn().close_port.assert_called()
        midi=self.pedalera()
        midi.MidiOut().get_ports.return_value=['Otro']
        self.assertRaisesRegex(RuntimeError,'No encuentro',nux.Port,midi)
        for bad in (['preset','00A'],['preset','9A'],['preset',5],['escena',4],['mover',0],['mover',True],['otro',1]):
            self.assertRaises(ValueError,nux.check,bad)

    def test_nux_back(self):
        pedal=nux.Pedal(None)
        with patch.object(nux.time,'monotonic') as now:
            # Usa 41B, pasa rápido por otros y se queda en 45A. Vuelve a 41B, no al de paso.
            for at,slot in ((0,121),(10,122),(11,123),(12,132)):
                now.return_value=at
                pedal.note(slot)
            self.assertEqual(nux.label(pedal.last()),'41B')
            # Alterna entre los dos, aunque la vuelta sea inmediata.
            for at,slot,back in ((20,121,132),(21,132,121),(30,121,132)):
                now.return_value=at
                pedal.note(slot)
                self.assertEqual(pedal.last(),back)
        midi,out=self.pedalera(121),queue.Queue()
        pedal=nux.Pedal(lambda *a:out.put(a),lambda:midi)
        with patch.object(nux,'STAY',0):
            pedal.send('volver')
            self.assertEqual(out.get(timeout=5),('Todavía no hay un preset anterior',None))
            self.assertEqual([m for m in midi.sent if m!=nux.ASK],[])
            pedal.send('mover',5)
            pedal.send('volver')
            self.assertEqual([out.get(timeout=5)[1] for _ in range(2)],[(126,1),(121,1)])

    def test_nux_thread(self):
        midi,out=self.pedalera(),queue.Queue()
        pedal=nux.Pedal(lambda *a:out.put(a),lambda:midi)
        with patch.object(nux,'IDLE',.1):
            for _ in range(3):
                pedal.send('mover',1)
            self.assertEqual([out.get(timeout=5)[1] for _ in range(3)],[(1,1),(2,1),(3,1)])
            nux.time.sleep(.4)
        midi.MidiIn().open_port.assert_called_once()
        midi.MidiOut().close_port.assert_called_once()

    @patch.object(b,'pedal')
    @patch.object(b,'keyevent')
    def test_nux_layer(self,send,pedal):
        with patch.object(b,'foreground',return_value='notepad.exe'):
            a=self.app()
            for simulate in (True,False):
                for key in '002':
                    a.press(key,simulate)
                self.assertEqual(a.layer,'NUX')
                a.press('8',simulate)
                a.press('6',simulate)
                self.assertEqual(a.layer,'NUX')
                if simulate:
                    pedal.send.assert_not_called()
                    a.press('0',True)
                    a.press('0',True)
                    self.assertIsNone(a.layer)
            self.assertEqual(pedal.send.call_args_list,[call('leer'),call('escena',2),call('mover',1)])
            self.assertGreater(a.layer_until,b.time.monotonic()+15)
            b.events.put(('nux',('98A · Escena 2',(291,2))))
            a.tick()
            self.assertEqual(a.pedal_state,(291,2))
            a.disable()
            pedal.clear.assert_called_once()
        send.assert_not_called()

    def test_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'preview'/'botonera.log'
            with patch.object(registro,'PATH',path):
                a=self.app()
                a.tray=None
                a.hud=Mock()
                b.stop.clear()
                try:
                    # Un error que se repite se anota y se avisa una vez, y la app sigue.
                    with patch.object(a,'remember',side_effect=RuntimeError('fallo raro')),patch.object(b,'foreground',return_value='code.exe'):
                        for _ in range(3):
                            a.tick()
                    self.assertEqual(path.read_text(encoding='utf8').count('RuntimeError: fallo raro'),1)
                    self.assertEqual(a.notice[:2],('Algo falló','fallo raro'))
                    a.notice=None
                    # Un programa sin instalar se ve en el aviso.
                    with patch.object(a,'launch',side_effect=ValueError('Revisa la ruta')):
                        a.act('5',False,'REAPER')
                    self.assertEqual(a.notice[0],'REAPER · No abrió')
                finally:
                    b.stop.set()
                path.write_bytes(b'x'*(registro.LIMIT+1))
                # Sin esto, en Windows se abriría la ventana de verdad y la prueba quedaría esperando.
                with patch.object(registro,'ct') as ct,patch.object(registro.sys,'stderr',None):
                    box=ct.windll.user32.MessageBoxW
                    registro.fatal(ImportError,ImportError('x',name='psutil'),None)
                    self.assertLess(path.stat().st_size,registro.LIMIT)
                    self.assertIn('Iniciar.cmd',box.call_args.args[1])
                    try:
                        json.loads('{\n"a":')
                    except ValueError as exc:
                        registro.fatal(type(exc),exc,None)
                    self.assertIn('línea 2',box.call_args.args[1])
            self.assertEqual(registro.explain(ValueError('normal')),'normal')

    def test_state(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'estado.json'
            for text in ('','{','[]','{"aceptado":"sí"}'):
                path.write_text(text,encoding='utf8')
                self.assertFalse(bandeja.State(path)['aceptado'])
            bandeja.State(path).set(aceptado=True)
            self.assertTrue(bandeja.State(path)['aceptado'])

    @patch.object(b.threading,'Thread')
    @patch.object(b,'foreground',return_value='')
    @patch.object(b.messagebox,'askokcancel',return_value=False)
    def test_tray_toggle(self,ask,fg,thread):
        a=self.app()
        a.tray=Mock(clicks=queue.Queue())
        with tempfile.TemporaryDirectory() as folder, patch.object(b,'state',bandeja.State(Path(folder)/'e.json')):
            a.tray.clicks.put('alternar')
            a.tick()
            ask.assert_called_once()
            self.assertTrue(b.stop.is_set())
            a.switch(confirmed=True)
            for active in (False,True):
                a.tray.clicks.put('alternar')
                a.tick()
                self.assertEqual(b.stop.is_set(),not active)
                a.tray.show.assert_called_with(active)
            ask.assert_called_once()
            a.hide()
            a.r.withdraw.assert_called_once()
            self.assertFalse(b.stop.is_set())
            a.tray.clicks.put('salir')
            a.tick()
            self.assertTrue(b.stop.is_set())
            self.assertTrue(b.state['aceptado'])
            a.r.destroy.assert_called_once()

    def test_windows_startup(self):
        store={bandeja.RUN:{},bandeja.APPROVED:{}}
        reg=Mock(REG_SZ=1)
        for opener in ('OpenKey','CreateKey'):
            getattr(reg,opener).side_effect=lambda root,path,*a:MagicMock(__enter__=lambda self:store[path],__exit__=lambda *a:False)
        def read(key,name):
            if name not in key:
                raise FileNotFoundError
            return key[name],1
        reg.QueryValueEx.side_effect=read
        reg.SetValueEx.side_effect=lambda key,name,_,kind,value:key.update({name:value})
        reg.DeleteValue.side_effect=lambda key,name:key.pop(name)
        with patch.dict(sys.modules,winreg=reg),patch.object(bandeja,'command',return_value='app'):
            self.assertFalse(bandeja.autostart())
            bandeja.set_autostart(True)
            self.assertTrue(bandeja.autostart())
            # Desactivada en el Administrador de tareas: la entrada sigue, pero no abre.
            store[bandeja.APPROVED][bandeja.NAME]=bytes([3]+[0]*11)
            self.assertFalse(bandeja.autostart())
            bandeja.set_autostart(True)
            self.assertTrue(bandeja.autostart())
            store[bandeja.APPROVED][bandeja.NAME]=bytes([2]+[0]*11)
            self.assertTrue(bandeja.autostart())
            bandeja.set_autostart(False)
            self.assertFalse(bandeja.autostart())
        a=self.app()
        a.tray=Mock()
        for before,after,text in ((False,True,'Se abrirá'),(True,False,'Ya no'),(False,False,'no permitió')):
            with patch.object(b,'autostart',side_effect=[before,after]),patch.object(b,'set_autostart') as change:
                a.tray_command('inicio')
                change.assert_called_once_with(not before)
                self.assertIn(text,a.tray.notify.call_args.args[0])

    def test_start(self):
        for argv,accepted,first,viewer in [([],False,True,True),([],True,False,False),(['--gemelo'],True,False,True),
                (['--bandeja'],True,False,False),(['--bandeja'],False,False,False),(['--mini'],True,False,False)]:
            with self.subTest(argv=argv,accepted=accepted), tempfile.TemporaryDirectory() as folder:
                state=bandeja.State(Path(folder)/'e.json')
                state.set(aceptado=accepted,inicio=not first)
                with patch.object(b,'state',state),patch.object(sys,'argv',['botonera.py',*argv]), \
                        patch.object(b,'first_instance',return_value=True),patch.object(b,'blocked',return_value=False),patch.object(b,'set_autostart') as auto, \
                        patch.object(b.win32api,'GetKeyState',return_value=1),patch.object(b,'autostart'),patch.object(b,'update_autostart'), \
                        patch.object(b,'Tray'),patch.object(b.tk,'Tk') as Tk,patch.object(b,'App') as App:
                    b.main()
                self.assertEqual(auto.called,first)
                self.assertEqual(App().open_viewer.called,viewer)
                self.assertEqual(Tk().withdraw.called,not viewer and argv!=['--mini'])
                self.assertEqual(App().switch.called,accepted)
        with patch.object(sys,'argv',['botonera.py']),patch.object(b,'first_instance',return_value=False),patch.object(b.tk,'Tk') as Tk:
            b.main()
            Tk.assert_not_called()

    def test_replace_old_copy(self):
        api,gui,event,proc=Mock(),Mock(),Mock(),Mock()
        proc.GetWindowThreadProcessId.return_value=(1,77)
        old=Mock()
        old.create_time.return_value=100
        old.cmdline.return_value=['pythonw.exe','botonera.py']
        timeout=bandeja.psutil.TimeoutExpired(4)
        with patch.dict(sys.modules,win32api=api,win32gui=gui,win32event=event,win32process=proc), \
                patch.object(bandeja.psutil,'Process',return_value=old),patch.object(bandeja.time,'sleep'), \
                patch.object(bandeja,'outdated') as outdated:
            def run(show,stale,errors,wait=None,name='botonera.py'):
                gui.reset_mock()
                old.kill.reset_mock()
                api.keybd_event.reset_mock()
                api.GetLastError.side_effect=errors
                outdated.return_value=stale
                old.wait.side_effect=wait
                old.cmdline.return_value=['pythonw.exe',name]
                return bandeja.first_instance(show),[c[0][1] for c in gui.PostMessage.call_args_list],old.kill.called
            self.assertEqual(run(True,True,[0]),(True,[],False))
            self.assertEqual(run(True,False,[183]),(False,[bandeja.WM_OPEN],False))
            self.assertEqual(run(False,True,[183]),(False,[],False))
            self.assertEqual(run(True,True,[183,183,0]),(True,[bandeja.WM_EXIT],False))
            self.assertTrue(bandeja.first_instance.replaced)
            api.keybd_event.assert_not_called()
            self.assertEqual(run(True,True,[183,0],[timeout,None]),(True,[bandeja.WM_EXIT],True))
            self.assertTrue(all(c[0][2]&2 for c in api.keybd_event.call_args_list))
            self.assertEqual(run(True,True,[183],[timeout],'otra.py')[::2],(False,False))
        newest=max(p.stat().st_mtime for p in bandeja.app_files())
        self.assertTrue(bandeja.outdated(newest-1))
        self.assertFalse(bandeja.outdated(newest))
        t=bandeja.Tray.__new__(bandeja.Tray)
        t.clicks=queue.Queue()
        t.on_exit()
        t.gui=Mock()
        t.gui.DestroyWindow.return_value=None
        self.assertEqual(t.on_close(7,0x10,0,0),0)
        t.gui.DestroyWindow.assert_called_once_with(7)
        self.assertEqual(t.clicks.get(),'salir')

    def test_tray_icon(self):
        t=bandeja.Tray.__new__(bandeja.Tray)
        t.clicks,t.gui,t.window,t.icons=queue.Queue(),Mock(error=OSError),5,[10,11]
        t.shown,t.wanted,t.skip,t.start_on=None,True,False,True
        notify=t.gui.Shell_NotifyIcon
        notify.side_effect=OSError
        t.on_show()
        self.assertIsNone(t.shown)
        notify.side_effect=None
        t.on_restart()
        self.assertEqual((notify.call_args[0][0],notify.call_args[0][1][4]),(0,11))
        t.wanted=False
        t.on_show()
        self.assertEqual((notify.call_args[0][0],notify.call_args[0][1][4]),(1,10))
        for event in (0x202,0x203,0x202):
            t.on_tray(5,0,0,event)
        self.assertEqual(t.clicks.qsize(),1)
        t.clicks.get()
        t.gui.GetCursorPos.return_value=(1,2)
        for chosen,expected in [(5,['salir']),(6,['revisar']),(0,[])]:
            t.gui.TrackPopupMenu.return_value=chosen
            with patch.object(bandeja,'autostart',return_value=False):
                t.on_tray(5,0,0,0x205)
            # La marca se lee al abrir el menú: pudo cambiar en Windows.
            self.assertFalse(t.start_on)
            self.assertEqual([t.clicks.get() for _ in range(t.clicks.qsize())],expected)

    def test_layer_actions(self):
        with (patch.object(b.acciones,'open_link') as link,patch.object(b.acciones,'open_terminal') as terminal,
              patch.object(b.acciones,'type_text') as text,patch.object(b.time,'sleep')):
            a=self.app()
            for key in '00490':
                a.press(key,True)
            link.assert_not_called()
            a=self.layered('claude.exe','4')
            a.press('5')
            self.assertEqual(self.send.call_args_list,[call(17),call(86),call(86,True),call(17,True),call(13),call(13,True)])
            with patch.dict(a.actions,{'1':'Resumir'}):
                a.press('1')
            self.assertTrue(text.call_args[0][0].startswith('Resume'))
            self.assertEqual(a.layer,'IA')
            a.press('9')
            link.assert_called_once_with('https://claude.ai/new')
            self.assertIsNone(a.layer)
            terminal.side_effect=ValueError('No existe la carpeta')
            self.layered('',number='1').press('7')
            terminal.assert_called_once_with(b.layers.data['carpeta'],'git status')

    def test_prompts(self):
        for app,title,name in [('claude.exe','','Claude'),('code.exe','Claude','' ),('windowsterminal.exe','Claude Code',''),
                ('chrome.exe','Plan de estudio - Claude - Google Chrome','Claude'),('brave.exe','ChatGPT - Brave','ChatGPT'),
                ('msedge.exe','Ideas - Claude y 3 páginas más - Personal - Microsoft\u200b Edge','Claude'),
                ('chrome.exe','Claude - Wikipedia - Google Chrome',''),('chrome.exe','Claude y sus límites - Blog - Google Chrome',''),
                ('chrome.exe','','')]:
            self.assertEqual(acciones.assistant(app,title) or '',name,(app,title))
        with patch.object(b,'front_title',return_value=''),patch.object(b,'front_window',return_value=1) as window, \
                patch.object(b.time,'sleep'),patch.object(acciones,'type_text') as text:
            a=self.layered('claude.exe','4')
            a.press('1')
            self.assertTrue(text.call_args.args[0].startswith('Continúa'))
            self.assertEqual(self.send.call_args_list,[call(13),call(13,True)])
            # Sin una IA al frente no escribe nada.
            text.reset_mock()
            a=self.layered('notepad.exe','4')
            a.press('3')
            text.assert_not_called()
            self.send.assert_not_called()
            self.assertIn('al frente',a.notice[1])
            # Si cambia la ventana después de escribir, no pulsa Enter.
            a=self.layered('claude.exe','4')
            window.side_effect=[1,2]
            a.press('2')
            text.assert_called_once()
            self.send.assert_not_called()
            self.assertIn('sin Enter',a.notice[1])
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'capas.json'
            path.write_text((b.ROOT/'capas.json').read_text(encoding='utf8'),encoding='utf8')
            path.with_name('capas.propias.json').write_text('{"capas":{"IA":{"teclas":{"2":"Corregir"}}}}',encoding='utf8')
            l=c.Layers(path,b.cfg)
            # Una tecla ya personalizada se respeta, y un pedido editado sigue enviándose.
            self.assertEqual([l.actions('IA')[k] for k in '123'],['Continuar','Corregir','Iterar'])
            l.phrase('Iterar','Sigue','IA','3')
            self.assertEqual(l.data['acciones']['Iterar'],['pedido','Sigue'])

    def test_meeting(self):
        with patch.object(b,'front_title') as title:
            for app,name,key,keys in [('zoom.exe','Zoom Meeting','7',[18,65]),('ms-teams.exe','Reunión','8',[17,16,79]),
                                      ('chrome.exe','Meet - abc','7',[17,68]),('chrome.exe','Correo','7',[]),
                                      ('chrome.exe','Meet - abc','9',[]),('notepad.exe','Zoom','7',[])]:
                title.return_value=name
                a=self.layered(app,'6')
                a.press(key)
                self.assertEqual(self.send.call_args_list,[call(v) for v in keys]+[call(v,True) for v in reversed(keys)],(app,key))
                self.assertEqual(a.layer,'Reuniones')
                self.assertEqual(bool(a.notice),not keys)

    def test_shortcuts_by_name(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(acciones.os,'startfile',create=True) as start:
            desk,menu=Path(folder)/'desk',Path(folder)/'menu'
            (menu/'sub').mkdir(parents=True)
            desk.mkdir()
            (desk/'Antigravity.lnk').touch()
            (menu/'sub'/'DeepSeek Harness.lnk').touch()
            with patch.object(acciones,'shortcut_folders',return_value=[(desk,False),(menu,True)]):
                self.layered('',number='3').press('8')
                self.assertEqual(start.call_args,call(desk/'Antigravity.lnk'))
                self.layered('',number='3').press('4')
                self.assertEqual(start.call_args,call(menu/'sub'/'DeepSeek Harness.lnk'))
                self.assertRaises(ValueError,acciones.open_shortcut,'Nada')
            start.side_effect=OSError
            a=self.layered('',number='3')
            a.press('9')
            start.assert_called_with('codex://threads/new')
            self.assertTrue(a.notice)
        for bad in ('','..\\x','c:x'):
            self.assertRaises(ValueError,acciones.check,['acceso',bad])

    def test_missing_document(self):
        a=self.app()
        with tempfile.TemporaryDirectory() as folder,patch.object(b,'ROOT',Path(folder)),\
                patch.object(b.os,'startfile',create=True) as start:
            a.open_document('Manual')
            start.assert_not_called()
            self.assertIn('docs/AULA_L99_Manual.pdf',a.notice[1])
            (Path(folder)/'docs').mkdir()
            (Path(folder)/'docs/AULA_L99_Manual.pdf').touch()
            a.open_document('Manual')
            start.assert_called_once_with(Path(folder)/'docs/AULA_L99_Manual.pdf')

    def test_action_details(self):
        api=Mock()
        api.SendInput.side_effect=lambda n,inputs,size:n
        acciones.type_text('añ',api)
        n,inputs,_=api.SendInput.call_args[0]
        self.assertEqual([(i.data.key.vk,i.data.key.scan,i.data.key.flags) for i in inputs],
                         [(0,97,4),(0,97,6),(0,241,4),(0,241,6)])
        api.SendInput.side_effect=lambda *_:0
        self.assertRaises(RuntimeError,acciones.type_text,'a',api)
        with tempfile.TemporaryDirectory() as folder,patch.object(acciones.subprocess,'Popen') as run:
            acciones.open_terminal(folder,'git status')
            self.assertEqual(run.call_args[0][0][-2:],['-Command','git status'])
            self.assertEqual(run.call_args[1]['cwd'],folder)
            self.assertRaises(ValueError,acciones.open_terminal,folder+'/nada','git status')
        for bad in (['enlace','http://x.com'],['enlace','file:///c:/x'],['texto','a\nb'],['texto',''],
                    ['pasos',[[17]]],['reunion',{'Skype':[65]}],['otro','x']):
            self.assertRaises(ValueError,acciones.check,bad)

    def test_symbols(self):
        names={*b.layers.options(),*b.cfg['mantener'],'Menú','Salir'}-set(simbolos.TEXT)
        self.assertEqual(names-set(simbolos.ACTIONS),set())
        self.assertEqual({*b.layers.data['capas'],*c.PAGES}-set(simbolos.LAYERS),set())
        used={*simbolos.ACTIONS.values(),*[v[0] for v in simbolos.LAYERS.values()],simbolos.DEFAULT,'triangle-alert'}
        self.assertEqual(used-set(simbolos.CODES),set())
        self.assertTrue((simbolos.FOLDER/'simbolos.ttf').is_file())
        for name in simbolos.LOGOS.values():
            self.assertTrue(simbolos.logo(Image.new('RGB',(99,99)),16,16,name,26))
        self.assertFalse(simbolos.logo(Image.new('RGB',(99,99)),16,16,'nada.png',26))
        cells=b.layers.actions('IA')
        plain,on=[simbolos.render((380,366),'Capa IA',cells=cells|{'7':'Atajo propio'},active=k) for k in (None,'8')]
        self.assertEqual(plain.size,(380,366))
        self.assertNotEqual(plain.tobytes(),on.tobytes())
        self.assertEqual(simbolos.render((380,76),'Aviso','Detalle').size,(380,76))
        # Al 150 % se dibuja con más puntos, sin estirar la imagen del 100 %.
        self.assertEqual(simbolos.render((380,366),'Capa IA',cells=cells,scale=1.5).size,(570,549))
        for name in (simbolos.TEXTFONT,simbolos.BOLD):
            self.assertTrue((simbolos.FONTS/name).is_file())

    def test_deep_colors(self):
        # Todos los colores de capa deben leerse sobre la tecla crema.
        def light(color):
            parts=[int(color[i:i+2],16)/255 for i in (1,3,5)]
            return sum(k*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for k,v in zip((.2126,.7152,.0722),parts))
        for _,color in simbolos.LAYERS.values():
            self.assertGreater((light('#f0e0c4')+.05)/(light(simbolos.deep(color))+.05),4)

    def test_notice_scale(self):
        # Tk debe liberarse en este hilo: si lo hace otro, Python se cierra.
        self.addCleanup(gc.collect)
        root=b.tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        hud=c.Hud(root,None)
        hud.api=Mock()
        cells=b.layers.actions('IA')
        # Un monitor al 150 %, otro al 100 % y otro a la izquierda del principal, con el mismo contenido.
        for scale,edges,box in [(1.5,(0,0,2560,1440),(570,543,1954,783)),(1,(0,0,1920,1080),(380,362,1516,642)),(1,(-1920,-200,0,880),(380,362,-404,442))]:
            with patch.object(pantalla,'front',return_value=(scale,edges)):
                hud.show('IA','',cells,left=.5)
            root.update()
            top=hud.top
            self.assertEqual((top.winfo_width(),top.winfo_height(),top.winfo_x(),top.winfo_y()),box)
            photo=list(hud.photos.values())[-1]
            self.assertEqual((photo.width(),photo.height()),box[:2])
            self.assertEqual(hud.canvas.coords('left')[2],round((simbolos.BAR+170)*scale))
        # Volver a un aviso reciente no lo dibuja otra vez, y no se guardan sin límite.
        with patch.object(simbolos,'render',wraps=simbolos.render) as draw, \
                patch.object(pantalla,'front',return_value=(1,(0,0,1920,1080))):
            for title in ('IA','Git','IA','Git'):
                hud.show(title,'',cells)
            self.assertEqual(draw.call_count,1)
            for i in range(20):
                hud.show(f'Aviso {i}')
            self.assertEqual(len(hud.photos),c.Hud.KEEP)

    def test_front_app(self):
        b.foreground.last=None,''
        with patch.object(b.win32gui,'GetForegroundWindow',side_effect=[1,1,2,2,3,1]), \
                patch.object(b.win32process,'GetWindowThreadProcessId',side_effect=[(0,5),(0,5),(0,6),(0,6),(0,-551746320),(0,5)]), \
                patch.object(b.psutil,'Process') as process:
            process.return_value.name.side_effect=['Code.exe',b.psutil.AccessDenied(6),'reaper.exe','Code.exe']
            process.side_effect=lambda pid:process.return_value if pid>0 else (_ for _ in ()).throw(ValueError('pid must be a positive integer'))
            # Se busca al cambiar de ventana. Un fallo no queda guardado.
            self.assertEqual([b.foreground() for _ in range(6)],['code.exe','code.exe','','reaper.exe','','code.exe'])
            self.assertEqual(process.call_count,5)
        b.foreground.last=None,''

    def test_mini_scale(self):
        # Tk debe liberarse en este hilo: si lo hace otro, Python se cierra.
        self.addCleanup(gc.collect)
        root=b.tk.Tk()
        self.addCleanup(root.destroy)
        with patch.object(b.App,'tick'),patch.object(pantalla,'window',return_value=1):
            a=b.App(root)
        root.update()
        width=root.winfo_reqwidth()
        a.info.config(text='Se conserva')
        with patch.object(pantalla,'window',return_value=1.5):
            a.build()
        root.update()
        self.assertAlmostEqual(root.winfo_reqwidth()/width,1.5,delta=.03)
        self.assertEqual(a.info.cget('text'),'Se conserva')
        self.assertEqual(len(a.buttons),10)

    def test_layer_editor(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'capas.json'
            path.write_text((b.ROOT/'capas.json').read_text(encoding='utf8'),encoding='utf8')
            l=c.Layers(path,b.cfg)
            self.assertIsNone(l.error)
            l.add('Zoom',[17,187])
            l.assign('Windows','7','Zoom')
            self.assertEqual(c.Layers(path,b.cfg).actions('Windows')['7'],'Zoom')
            before=path.read_text(encoding='utf8')
            for bad in ([],[17],[17,103],[65,17],[True],[17,17,65]):
                self.assertRaises(ValueError,l.add,'Otro',bad)
            for args in [('Windows','0','Zoom'),('Windows','7','Claude voz'),('Nada','7','Zoom')]:
                self.assertRaises(ValueError,l.assign,*args)
            self.assertRaises(ValueError,l.add,'Pausa',[65])
            self.assertRaises(ValueError,l.add,'Pull requests',[65])
            self.assertEqual(path.read_text(encoding='utf8'),before)
            path.write_text('{',encoding='utf8')
            broken=c.Layers(path,b.cfg)
            self.assertFalse(broken.available())
            self.assertRaises(ValueError,broken.add,'Otro',[65])
            self.assertEqual(path.read_text(encoding='utf8'),'{')

    def test_visual_editor(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'capas.json'
            original=(b.ROOT/'capas.json').read_text(encoding='utf8')
            path.write_text(original,encoding='utf8')
            l=c.Layers(path,b.cfg)
            l.style('Apps','2','music','#c9a4ff')
            l.style('Claude','','star')
            l.place(c.MENU,'8','Git')
            l.routine('Programar',['VS Code'])
            l=c.Layers(path,b.cfg)
            self.assertEqual(l.looks('Apps',{}),{'2':dict(icono='music',color='#c9a4ff')})
            self.assertEqual((l.menu()['8'],l.menu()['1']),('Git','Windows'))
            self.assertEqual(l.look('Claude'),('star',simbolos.LAYERS['Claude'][1]))
            self.assertEqual(l.look('REAPER')[0],None)
            self.assertEqual(l.looks(c.MENU,l.actions(c.MENU))['8']['color'],simbolos.LAYERS['Git'][1])
            self.assertEqual(l.data['acciones']['Programar'][1],['VS Code'])
            simbolos.render((380,366),'Capa Apps','',*l.look('Apps'),l.actions('Apps'),None,l.looks('Apps',{}))
            # Lo propio va aparte: un git pull no choca con capas.json.
            self.assertEqual(path.read_text(encoding='utf8'),original)
            # Al cambiar la acción, el ícono anterior ya no corresponde.
            l.assign('Apps','2','Buscar')
            self.assertEqual(l.looks('Apps',{}),{})
            l.restore('Apps','2')
            self.assertEqual(l.actions('Apps')['2'],'Tocar guitarra')
            l.restore('Claude')
            l.restore(c.MENU)
            self.assertEqual((l.look('Claude')[0],l.menu()['8']),(None,'Windows'))
            for bad in ((l.style,'Apps','2','../x'),(l.style,'Apps','2',None,'red'),(l.style,'Nada'),(l.place,c.MENU,'8','Nada'),
                    (l.routine,'Programar',[]),(l.routine,'Programar',['Enviar']),(l.routine,'Codex',['VS Code'])):
                self.assertRaises(ValueError,*bad)
            own=l.own_path
            own.write_text('{"menu":{"8":"Nada"}}',encoding='utf8')
            broken=c.Layers(path,b.cfg)
            self.assertIn('No se pudo usar: 8.',broken.warning)
            self.assertEqual(broken.menu()['8'],'Windows')
            # Mirar no cambia el archivo, y al editar queda el anterior aparte.
            self.assertIn('Nada',own.read_text(encoding='utf8'))
            broken.style('Apps','2','star')
            self.assertIn('Nada',own.with_name('capas.propias.con-error.json').read_text(encoding='utf8'))
            self.assertFalse(c.Layers(path,b.cfg).warning)

    def test_second_page(self):
        with patch.object(b,'foreground',return_value='notepad.exe'),patch.object(b.time,'monotonic',return_value=10) as now, \
                patch.dict(b.layers.data['capas']['Textos'],teclas={}):
            a=self.app()
            def tap(key,after=.1):
                now.return_value+=after
                a.press(key)
                return a.layer
            self.assertEqual([tap('0'),tap('0'),tap('0'),tap('0')],[None,c.MENU,None,c.MORE])
            self.assertEqual((a.actions['7'],a.actions['0']),('Textos',c.MENU))
            self.assertEqual(tap('7',1),'Textos')
            self.assertIn('vacía',a.notice[0])
            self.assertEqual(tap('0',1),c.MENU)
            # Un 0 suelto sigue cerrando el menú, y uno tardío vuelve a ser simple.
            self.assertIsNone(tap('0',1))
            self.assertIsNone(tap('0',1))
            self.assertTrue(a.pending)

    def test_phrases(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'capas.json'
            path.write_text((b.ROOT/'capas.json').read_text(encoding='utf8'),encoding='utf8')
            l=c.Layers(path,b.cfg)
            l.phrase('Saludo ','Hola, ¿cómo estás?','Textos','7')
            l.phrase('Resumir','En tres puntos: ','IA','1')
            l=c.Layers(path,b.cfg)
            self.assertEqual(l.actions('Textos')['7'],'Saludo')
            self.assertEqual(l.data['acciones']['Saludo'],['texto','Hola, ¿cómo estás?'])
            self.assertEqual(l.data['acciones']['Resumir'][1],'En tres puntos: ')
            self.assertEqual(l.looks('Textos',l.actions('Textos')),{'7':dict(icono='file-text')})
            for bad in (('Pausa','x','Textos','8'),('Otra',' ','Textos','8'),('Otra','a\nb','Textos','8'),
                    ('Otra','x'*501,'Textos','8'),('','x','Textos','8'),('Otra','x','Nada','8')):
                self.assertRaises(ValueError,l.phrase,*bad)
            self.assertRaises(ValueError,l.forget,'Resumir')
            l.restore('IA','1')
            self.assertEqual(l.data['acciones']['Resumir'],l.base['acciones']['Resumir'])
            l.forget('Saludo')
            self.assertEqual(l.actions('Textos')['7'],c.FREE)
            self.assertNotIn('Saludo',l.options())
            # Una capa puede pasar de una página a otra.
            l.place(c.MORE,'2','Git')
            self.assertEqual((l.menu()['1'],l.menu(None,c.MORE)['2']),(c.PLACES,'Git'))
            l.place(c.MENU,'1','Textos')
            self.assertEqual((l.menu()['1'],l.menu(None,c.MORE)['7']),('Textos',c.PLACES))
            self.assertEqual(dict(hoja.groups(l)[2][1])['REAPER'],'00 00 7 4')
            self.assertRaises(ValueError,l.place,c.PLACES,'1','Windows')
            l.restore(c.MORE)
            self.assertEqual((l.menu()['1'],l.data['menu2']),('Git',l.base['menu2']))

    def test_profiles(self):
        self.assertNotEqual(b.mapping("Vivobook","Trabajo")["1"],b.mapping("Escritorio","Trabajo")["1"])
        self.assertEqual(b.mapping("Vivobook","Música")["2"],"Anterior")
        self.assertTrue(b.stop.is_set())

    def test_media(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(s,'MEDIA',Path(folder)), patch.object(s,'OUT',Path(folder)):
            a=Image.new('RGB',(40,40),'red')
            a.save(s.MEDIA/'test.png')
            a.save(s.MEDIA/'test.gif',save_all=True,append_images=[Image.new('RGB',(40,40),'blue')],duration=100)
            self.assertFalse(s.mostrar_imagen('test.png')['enviado'])
            self.assertFalse(s.subir_gif('test.gif')['enviado'])
            self.assertRaises(ValueError,s.source,'../server.py')
            # Windows puede nombrar la misma carpeta de otra forma, como RUNNER~1.
            (s.MEDIA/'sub').mkdir()
            with patch.object(s,'MEDIA',s.MEDIA/'sub'/'..'):
                self.assertEqual(s.source('test.png').name,'test.png')
                self.assertRaises(ValueError,s.source,'../server.py')
            with patch.dict(os.environ,L99_FLASH='0',L99_RTC='0'):
                self.assertRaises(PermissionError,s.mostrar_texto,'Test',enviar=True)
                self.assertRaises(PermissionError,s.sync_hora,True)
        self.assertRaises(ValueError,s.set_stats,101)

    def test_datos_gpu(self):
        self.assertIsNone(datos.carga_gpu({}))
        self.assertEqual(datos.carga_gpu({'pid_1_luid_0_eng_0_engtype_3D':20.4,'pid_22_luid_0_eng_0_engtype_3D':30,
                                          'pid_1_luid_0_eng_1_engtype_Copy':40}),50)

    @patch.object(datos.psutil,'cpu_percent',return_value=50)
    @patch.object(datos,'leer_gpu',return_value=None)
    def test_datos_cpu(self,gpu,cpu):
        lector=datos.Lector()
        cpu.assert_not_called()
        self.assertEqual([lector.leer()['cpu'] for _ in range(3)],[50]*3)
        self.assertEqual(cpu.call_args_list,[call(1),call(None),call(None)])

    def test_datos_una_vez(self):
        for extra,enviar in ([],False),(['--enviar'],True):
            with patch.dict(os.environ,L99_RTC='1'), patch.object(datos,'elegir_lugar',return_value=None), \
                    patch.object(datos,'leer_gpu',return_value=7), patch.object(datos,'ventana') as ventana, \
                    patch.object(s,'clock',return_value=dict(hora='',enviado=enviar)) as envio, \
                    patch.object(sys,'argv',['datos.py','--una-vez',*extra]):
                datos.main()
            envio.assert_called_once()
            self.assertIs(envio.call_args.args[1],enviar)
            ventana.assert_not_called()

    def receptor(self,respuestas):
        """Receptor simulado: comprueba cada paquete y contesta lo indicado."""
        dev,cola,escrito=Mock(),[b''],[]
        def write(msg):
            self.assertEqual((len(msg),msg[0],msg[32]),(33,0,sum(msg[1:32])&255))
            escrito.append(msg[1:])
            cola.append(respuestas[len(escrito)-1])
            return 33
        dev.write.side_effect=write
        dev.read.side_effect=lambda n,timeout_ms:list(cola.pop(0))
        return dev,escrito

    def test_24g_envio(self):
        r=s.rtc
        def cambiar(paquete,i,valor):
            return r.finalize_dongle_packet(paquete[:i]+bytes([valor])+paquete[i+1:31])
        bien=[cambiar(r.SESSION_INIT_IN,11,0x31),cambiar(r.SESSION_QUERY_IN,3,80),r.RTC_SET_ACK]
        m=r.MonitorData(cpu_load=42,gpu_load=11,air_temp=-3,humidity=31)
        for respuestas,error,paquetes in [(bien,None,3),([b'']*3,s.SinRespuesta,1),([bien[0],b''],s.SinRespuesta,2),
                                          ([bytes(32)]*3,IOError,1),([bien[0],bien[1],b''],IOError,3)]:
            dev,escrito=self.receptor(respuestas)
            with patch.object(s,'receptores',return_value=[b'x']), patch.object(s.hid,'device',return_value=dev), \
                    patch.dict(os.environ,L99_RTC='1'):
                if error:
                    with self.assertRaises(error) as e:
                        s.clock(m,True,'2.4g')
                    self.assertIs(type(e.exception),OSError if error is IOError else error)
                else:
                    self.assertTrue(s.clock(m,True,'2.4g')['enviado'])
                    p=escrito[2]
                    self.assertEqual((p[:3],p[5],p[16],p[18],p[20],p[24],p[25:27]),
                                     (b'\x0c\x10\x00',0x5a,42,11,253,31,b'\xaa\x55'))
            self.assertEqual(len(escrito),paquetes)
            dev.close.assert_called_once()

    def test_24g_simulacion(self):
        with patch.object(s.hid,'device') as dev, patch.object(s.hid,'enumerate') as lista:
            self.assertEqual(s.clock(s.rtc.MonitorData(cpu_load=1),False,'2.4g')['paquetes'],3)
            with patch.dict(os.environ,L99_RTC='0'):
                self.assertRaises(PermissionError,s.clock,None,True,'2.4g')
            lista.assert_not_called()
            dev.assert_not_called()

    def test_24g_deteccion(self):
        bien=dict(path=b'r',bus_type=1,interface_number=3,usage_page=0xff60,usage=0x61,product_string='2.4G Dongle')
        otros=[dict(bien,bus_type=2),dict(bien,usage_page=1),dict(bien,product_string='Model_Number'),
               dict(bien,interface_number=1)]
        with patch.object(s.hid,'enumerate',return_value=[*otros,bien]):
            self.assertEqual(s.receptores(),[b'r'])

    def test_datos_reposo(self):
        salida,parar=queue.Queue(),threading.Event()
        lector=Mock()
        lector.leer.side_effect=lambda:dict(cpu=1,gpu=1,temp=1,humedad=1)
        with patch.object(s,'clock',side_effect=[s.SinRespuesta('reposo'),{}]) as envio, \
                patch.object(parar,'wait',side_effect=lambda t:envio.call_count==2 and parar.set()):
            datos.ciclo(lector,True,5,salida,parar,'2.4g')
        self.assertEqual(salida.get_nowait()['aviso'],'reposo')
        self.assertNotIn('aviso',salida.get_nowait())

    def test_datos_clima(self):
        reloj=Mock(return_value=1000)
        with patch.object(datos,'leer_gpu',return_value=None), patch.object(datos.time,'monotonic',reloj), \
                patch.object(datos,'leer_clima',side_effect=[(-3,80),datos.httpx.ConnectError('x'),(5,70)]) as clima:
            lector=datos.Lector({'lat':0,'lon':0})
            self.assertEqual(lector.leer()['temp'],-3)
            lector.leer()
            self.assertEqual(clima.call_count,1)
            reloj.return_value+=900
            self.assertIsNone(lector.leer()['temp'])
            reloj.return_value+=60
            self.assertEqual(lector.leer()['humedad'],70)

    @patch.object(s.serial,'Serial')
    @patch.object(s.hid,'device')
    def test_datos_simulacion(self,hid,serial):
        d=dict(cpu=42,gpu=None,temp=-3,humedad=80)
        self.assertEqual(datos.dibujar(d,s.datetime(2026,12,27,9,5)).size,(320,480))
        bloque=datos.rtc.build_rtc_blocks(s.datetime(2026,12,27),datos.monitor(d))[0]
        self.assertEqual((bloque[13],bloque[15],bloque[17],bloque[21]),(42,0,253,80))
        parar,salida=threading.Event(),queue.Queue()
        lector=Mock()
        lector.leer.side_effect=[d]
        with patch.object(parar,'wait',side_effect=lambda t:parar.set()):
            datos.ciclo(lector,False,5,salida,parar)
        self.assertEqual(salida.get_nowait(),d)
        hid.assert_not_called()
        serial.assert_not_called()

    def test_datos_fallo(self):
        salida,lector=queue.Queue(),Mock()
        lector.leer.return_value=dict(cpu=1,gpu=1,temp=1,humedad=1)
        with patch.object(s,'clock',side_effect=IOError('cable')) as envio:
            datos.ciclo(lector,True,5,salida,threading.Event())
        self.assertIsInstance(salida.get_nowait(),IOError)
        envio.assert_called_once()
        with patch.dict(os.environ,L99_RTC='0'), patch.object(sys,'argv',['datos.py','--enviar']):
            self.assertRaises(PermissionError,datos.main)

    def test_mcp(self):
        async def run():
            params=StdioServerParameters(command=sys.executable,args=[str(s.ROOT/'server.py')])
            async with stdio_client(params) as streams, ClientSession(*streams) as session:
                await session.initialize()
                self.assertEqual(len((await session.list_tools()).tools),6)
                for name,args in [('estado',{}),('sync_hora',{}),('set_stats',{'cpu':42})]:
                    result=await session.call_tool(name,args)
                    self.assertFalse(result.isError,result.content)
                    print(result.content[0].text)
        asyncio.run(run())

if __name__=='__main__':
    unittest.main()
