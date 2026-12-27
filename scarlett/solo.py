"""Scarlett Solo 4th Gen. Monitor de Windows sin escritura en el dispositivo."""
import ctypes as ct
import json
import logging
import os
from pathlib import Path
import threading
import time

ROOT=Path(__file__).resolve().parent
TITLE='Scarlett Solo 4th Gen  |  Gemelo 3D'
USB_ID='USB\\VID_1235&PID_8218\\'

def present():
    cfg=ct.WinDLL('cfgmgr32')
    count=ct.c_ulong()
    flags=0x100|1  # PRESENT | ENUMERATOR
    if cfg.CM_Get_Device_ID_List_SizeW(ct.byref(count),'USB',flags):
        return None
    buf=ct.create_unicode_buffer(count.value)
    if cfg.CM_Get_Device_ID_ListW('USB',buf,count,flags):
        return None
    return any(s.upper().startswith(USB_ID) for s in buf[:].split('\0'))

def endpoints():
    from pycaw.pycaw import AudioUtilities
    items=[]
    for flow in (0,1):
        devices=AudioUtilities.GetAllDevices(flow,1)
        items.append([d for d in devices if 'focusrite usb audio' in (d.FriendlyName or '').lower()])
    return items

def get_meter(outputs):
    from pycaw.pycaw import IAudioMeterInformation
    from comtypes import CLSCTX_ALL
    if len(outputs)!=1:
        return None
    obj=outputs[0]._dev.Activate(IAudioMeterInformation._iid_,CLSCTX_ALL,None)
    return obj.QueryInterface(IAudioMeterInformation)

def snapshot():
    state=dict(usb=present(),input=[],output=[],peak=None)
    meter=None
    if state['usb']:
        outputs,inputs=endpoints()
        state.update(input=[d.FriendlyName for d in inputs],output=[d.FriendlyName for d in outputs])
        try:
            meter=get_meter(outputs)
        except Exception:
            logging.exception('Medidor no disponible')
    return state,meter

def monitor(window,closed):
    import comtypes
    comtypes.CoInitialize()
    try:
        while not window.events.loaded.wait(.3):
            if closed.is_set():
                return
        previous=None
        while not closed.is_set():
            try:
                state,meter=snapshot()
            except Exception:
                logging.exception('Enumeración')
                state,meter=dict(usb=present(),input=[],output=[],peak=None),None
            deadline=time.monotonic()+4
            while not closed.is_set() and time.monotonic()<deadline:
                if meter is not None:
                    try:
                        state['peak']=round(float(meter.GetPeakValue()),5)
                    except Exception:
                        state['peak']=None
                        meter=None
                payload=json.dumps(state)
                if payload!=previous:
                    window.evaluate_js('window.updateSolo('+payload+')')
                    previous=payload
                closed.wait(.12 if meter is not None else .75)
            meter=None
    finally:
        comtypes.CoUninitialize()

def main():
    import webview,win32gui,win32con
    hwnd=win32gui.FindWindow(None,TITLE)
    if hwnd:
        win32gui.ShowWindow(hwnd,win32con.SW_RESTORE)
        try:
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            win32gui.FlashWindow(hwnd,True)
        return
    class Local:
        def manual(self):
            os.startfile(str(ROOT/'Manual.pdf'))
    window=webview.create_window(TITLE,str(ROOT/'visor/index.html'),js_api=Local(),
        width=960,height=620,min_size=(650,490),background_color='#101217')
    closed=threading.Event()
    window.events.closed+=closed.set
    webview.start(monitor,(window,closed),gui='edgechromium',private_mode=True,icon=str(ROOT/'solo.ico'))

if __name__=='__main__':
    logging.basicConfig(filename=ROOT/'solo.log',level=logging.WARNING,encoding='utf8')
    try:
        main()
    except Exception:
        logging.exception('Inicio')
        raise
