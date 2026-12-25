import json, sys, os, hashlib, subprocess, platform, importlib.metadata
from pathlib import Path

S=Path(__file__).resolve().parents[1]
UP=Path(os.environ.get('ALGEPRISM_STAGE8', S.parent/'stage8')).resolve()
LOCK='b905001fd5cedf87de53bfbb6bfed924e9544062806e87f89ac663d04348df6e'
PREV='ca736f0bf260f19a5052931c103d5888164eefe0db0c766feac32dd21493de46'
def sha(b):
    return hashlib.sha256(b).hexdigest()
def pack(d):
    return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def read(p):
    return json.loads(p.read_bytes())
def put(p,d):
    p=p.resolve()
    assert p.is_relative_to(S)
    p.parent.mkdir(exist_ok=True,parents=True)
    with p.open('xb') as f:
        f.write(d if type(d)==bytes else pack(d))
def protocol():
    if not __debug__ or not sys.dont_write_bytecode or S.name!='stage9_browser_demo':
        raise RuntimeError('Use python -B at approved location')
    assert sha((S/'PROTOCOL.md').read_bytes())==LOCK
    assert (S/'protocol.sha256').read_bytes()==(LOCK+'  PROTOCOL.md\n').encode()
protocol()

def upstream():
    p=UP/'manifest_stage8.json'
    assert sha(p.read_bytes())==PREV
    files=read(p)['files']
    assert len(files)==62
    for k,h in files.items():
        q=(UP/k).resolve()
        assert q.is_relative_to(UP) and sha(q.read_bytes())==h,k
    return files

EXE=Path(os.environ.get('ALGEPRISM_CHROMIUM', S/'local'/'chrome-headless-shell.exe'))
LIB=Path(os.environ.get('ALGEPRISM_JS', S/'local'))
JS=[LIB/n for n in ['vega.min.js','vega-lite.min.js']]
G=['Blue','Orange']
TICKS=[0,0.5,1,1.5,2]
SUPPORT=[.25,.75,1.25,1.75]
STEPS=['base','all','reset1','cell0','reset2','cell1','clear']
def windows(t):
    return {'all':[0,2],'cell0':[0,t],'cell1':[t,2]}
def child(name,data):
    proc=subprocess.run([sys.executable,'-B',str(S/'src'/name)],input=pack(data),stdout=subprocess.PIPE,check=True)
    return json.loads(proc.stdout)
def deps():
    h={p.name:sha(p.read_bytes()) for p in [EXE,*JS]}
    assert list(h.values())==['b23921f57bcff971495917b208b63df393788525120c6ce23a79c1e3e1583114',
        '6852e423775065a4c1c71d11345e455eaeda4a7b7b9f59d1764e5984504ed5f3',
        '6d5035fdd429b4bc6f91f3754426c3f516f3dbd8e08b105cfc2496bed4ebd254']
    return dict(sha=h,library=str(LIB),revision=1255,python=platform.python_version(),
                playwright=importlib.metadata.version('playwright'),os=platform.version(),font='Arial',
                font_sha256=sha(Path(os.environ.get('ALGEPRISM_FONT', S/'local'/'arial.ttf')).read_bytes()))
