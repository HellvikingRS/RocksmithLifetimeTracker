"""Windows notification icon using only the standard library."""
import ctypes as C
from ctypes import wintypes as W
import threading, traceback

class NativeTray:
    def __init__(self, path, status, actions):
        self.path=str(path); self.status=status; self.actions=actions
        self.ready=threading.Event(); self.closed=threading.Event(); self.hwnd=None
        self.error=None; self.thread=None

    def run_detached(self):
        if self.thread is None:
            self.thread=threading.Thread(target=self._run,daemon=True); self.thread.start()
        if not self.ready.wait(10): raise RuntimeError('Tray startup timed out')
        if self.error: raise RuntimeError('Tray startup failed') from self.error

    def run(self):
        self.run_detached(); self.closed.wait()

    def stop(self):
        if self.hwnd: self._post(self.hwnd,0x10,0,0)

    def _run(self):
        try: self._loop()
        except Exception as e:
            self.error=e; traceback.print_exc()
        finally:
            self.hwnd=None; self.ready.set(); self.closed.set()

    def _loop(self):
        u=C.WinDLL('user32',use_last_error=True); k=C.WinDLL('kernel32',use_last_error=True); s=C.WinDLL('shell32',use_last_error=True)
        def api(d,n,r,*a):
            f=getattr(d,n); f.restype=r; f.argtypes=a; return f
        H=W.HANDLE; L=C.c_ssize_t; U=C.c_size_t
        PROC=C.WINFUNCTYPE(L,W.HWND,W.UINT,U,L)
        class WC(C.Structure):
            _fields_=[('style',W.UINT),('proc',PROC),('cls',C.c_int),('extra',C.c_int),('instance',H),('icon',H),('cursor',H),('background',H),('menu',W.LPCWSTR),('name',W.LPCWSTR)]
        class NID(C.Structure):
            _fields_=[('size',W.DWORD),('hwnd',W.HWND),('id',W.UINT),('flags',W.UINT),('message',W.UINT),('icon',H),('tip',W.WCHAR*128),('state',W.DWORD),('mask',W.DWORD),('info',W.WCHAR*256),('version',W.UINT),('title',W.WCHAR*64),('infoflags',W.DWORD),('guid',C.c_byte*16),('balloon',H)]
        notify=api(s,'Shell_NotifyIconW',W.BOOL,W.DWORD,C.POINTER(NID))
        default=api(u,'DefWindowProcW',L,W.HWND,W.UINT,U,L)
        self._post=api(u,'PostMessageW',W.BOOL,W.HWND,W.UINT,U,L)
        destroy=api(u,'DestroyWindow',W.BOOL,W.HWND)
        quitmsg=api(u,'PostQuitMessage',None,C.c_int)
        registermsg=api(u,'RegisterWindowMessageW',W.UINT,W.LPCWSTR)
        taskbar=registermsg('TaskbarCreated'); callback=0x8001
        create_menu=api(u,'CreatePopupMenu',H)
        append=api(u,'AppendMenuW',W.BOOL,H,W.UINT,U,W.LPCWSTR)
        track=api(u,'TrackPopupMenu',W.UINT,H,W.UINT,C.c_int,C.c_int,C.c_int,W.HWND,C.c_void_p)
        destroy_menu=api(u,'DestroyMenu',W.BOOL,H)
        cursor=api(u,'GetCursorPos',W.BOOL,C.POINTER(W.POINT))
        foreground=api(u,'SetForegroundWindow',W.BOOL,W.HWND)
        nid=NID(); nid.size=C.sizeof(NID); nid.id=1; nid.flags=7; nid.message=callback
        def dispatch(i):
            if 0<=i<len(self.actions): threading.Thread(target=self.actions[i][1],daemon=True).start()
        def menu(hwnd):
            m=create_menu()
            if not m: return
            try:
                append(m,1,0,str(self.status())[:100]); append(m,0x800,0,None)
                for i,(label,_) in enumerate(self.actions): append(m,0,i+1,label)
                p=W.POINT(); cursor(C.byref(p)); foreground(hwnd)
                chosen=track(m,0x102,p.x,p.y,0,hwnd,None)
                self._post(hwnd,0,0,0)
                if chosen: dispatch(chosen-1)
            finally: destroy_menu(m)
        @PROC
        def proc(hwnd,msg,wp,lp):
            try:
                if msg==callback:
                    if lp==0x205: menu(hwnd)
                    elif lp==0x203: dispatch(0)
                    return 0
                if msg==taskbar and taskbar: notify(0,C.byref(nid)); return 0
                if msg==0x113:
                    nid.tip=('RLT — '+str(self.status()))[:127]; notify(1,C.byref(nid)); return 0
                if msg==0x10: destroy(hwnd); return 0
                if msg==2: notify(2,C.byref(nid)); quitmsg(0); return 0
            except Exception: traceback.print_exc()
            return default(hwnd,msg,wp,lp)
        instance=api(k,'GetModuleHandleW',H,W.LPCWSTR)(None)
        wc=WC(); wc.proc=proc; wc.instance=instance; wc.name='RLTNativeTrayWindow'
        if not api(u,'RegisterClassW',C.c_ushort,C.POINTER(WC))(C.byref(wc)): raise C.WinError(C.get_last_error())
        hwnd=api(u,'CreateWindowExW',W.HWND,W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,C.c_int,C.c_int,C.c_int,C.c_int,W.HWND,H,H,C.c_void_p)(0,wc.name,'RLT',0,0,0,0,0,None,None,instance,None)
        if not hwnd: raise C.WinError(C.get_last_error())
        nid.hwnd=hwnd; nid.tip='Rocksmith Lifetime Tracker'
        nid.icon=api(u,'LoadImageW',H,H,W.LPCWSTR,W.UINT,C.c_int,C.c_int,W.UINT)(None,self.path,1,0,0,0x50)
        if not nid.icon: destroy(hwnd); raise C.WinError(C.get_last_error())
        try:
            if not notify(0,C.byref(nid)): raise RuntimeError('Shell_NotifyIcon failed')
            self.hwnd=hwnd
            api(u,'SetTimer',U,W.HWND,U,W.UINT,C.c_void_p)(hwnd,1,2000,None)
            self.ready.set()
            get=api(u,'GetMessageW',C.c_int,C.POINTER(W.MSG),W.HWND,W.UINT,W.UINT)
            translate=api(u,'TranslateMessage',W.BOOL,C.POINTER(W.MSG)); dispatchmsg=api(u,'DispatchMessageW',L,C.POINTER(W.MSG))
            msg=W.MSG()
            while True:
                result=get(C.byref(msg),None,0,0)
                if result<=0: break
                translate(C.byref(msg)); dispatchmsg(C.byref(msg))
        finally:
            notify(2,C.byref(nid)); api(u,'DestroyIcon',W.BOOL,H)(nid.icon)
