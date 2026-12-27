import asyncio, os, queue, sys, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch, Mock, call
from PIL import Image
import server as s
import botonera as b
import datos
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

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
            with patch.dict(os.environ,L99_FLASH='0',L99_RTC='0'):
                self.assertRaises(PermissionError,s.mostrar_texto,'Test',enviar=True)
                self.assertRaises(PermissionError,s.sync_hora,True)
        self.assertRaises(ValueError,s.set_stats,101)

    def test_datos_gpu(self):
        self.assertIsNone(datos.carga_gpu({}))
        self.assertEqual(datos.carga_gpu({'pid_1_luid_0_eng_0_engtype_3D':20.4,'pid_22_luid_0_eng_0_engtype_3D':30,
                                          'pid_1_luid_0_eng_1_engtype_Copy':40}),50)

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
