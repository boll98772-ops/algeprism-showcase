from common import *
import time,ctypes,tempfile
from ctypes import wintypes as w

def processes():
    class Entry(ctypes.Structure):
        _fields_=[('size',w.DWORD),('usage',w.DWORD),('pid',w.DWORD),('heap',ctypes.c_size_t),
                  ('module',w.DWORD),('threads',w.DWORD),('parent',w.DWORD),('pri',w.LONG),
                  ('flags',w.DWORD),('exe',w.WCHAR*260)]
    k=ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype=w.HANDLE
    h=w.HANDLE(k.CreateToolhelp32Snapshot(2,0))
    e=Entry()
    e.size=ctypes.sizeof(e)
    ok=k.Process32FirstW(h,ctypes.byref(e))
    result={}
    while ok:
        result[e.pid]=(e.parent,e.exe)
        ok=k.Process32NextW(h,ctypes.byref(e))
    k.CloseHandle(h)
    assert os.getpid() in result
    return result

def supervise(out,jobs):
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        p=subprocess.Popen([sys.executable,'-B',str(S/'src/host.py'),str(out)],
               stdin=subprocess.PIPE,cwd=out,env=dict(os.environ,TEMP=tmp,TMP=tmp))
        seen={p.pid:[0,'host']}
        samples=0
        try:
            with p.stdin:
                p.stdin.write(pack(jobs))
            while p.poll() is None:
                table=processes()
                samples+=1
                for _ in range(5):
                    for pid,(pp,name) in table.items():
                        if pp in seen and pid not in seen:
                            seen[pid]=[pp,name]
                time.sleep(.04)
        finally:
            rc=p.wait()
            checks=[]
            for _ in range(3):
                time.sleep(.35)
                checks.append(sorted(set(seen)&set(processes())))
            put(out/'cleanup.json',dict(host=p.pid,exit_code=rc,samples=samples,
                tree={str(k):v for k,v in seen.items()},remaining=checks,listener='none; no HTTP service'))
            assert rc==0 and not checks[-1]
