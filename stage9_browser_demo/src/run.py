from common import *
from datetime import datetime,timezone
from design import setup,seal
from supervise import supervise
from score import score
from recheck import manifest

def main():
    assert not (S/'official.txt').exists()
    upstream()
    data=setup()
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=S/'runs'/stamp
    out.mkdir(exist_ok=False,parents=True)
    print(out,flush=True)
    pre=seal(data)
    put(out/'execution_lock.json',pre)
    put(out/'execution_lock.sha256',(sha(pack(pre))+'\n').encode())
    put(out/'runtime.json',dict(batch=stamp,**pre['dependencies'],protocol=LOCK,
          transport='memory only; no HTTP listener',request_allowlist=[],seed=117,
          boundary_support=SUPPORT,viewport=[1440,960],DPR=2,timezone='UTC'))
    put(out/'schedule.json',data['schedule'])
    for k in ('spec','render','private'):
        put(out/'instrument'/(k+'.json'),data[k])
    assert read(out/'execution_lock.json')==seal(data)
    supervise(out,data['render'])
    print('Browser closed. Reconstructing frozen frames.',flush=True)
    print(score(out,data,True))
    assert pre==seal(data)
    put(S/'official.txt',(stamp+'\n').encode())
    m=manifest(out)
    put(out/'manifest_stage9.json',m)
    put(S/'manifest_stage9.json',m)
    print(sha(pack(m)))

if __name__=='__main__':
    main()
