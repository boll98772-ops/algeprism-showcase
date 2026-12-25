"""Read-only offline replay. Never starts the renderer or an earlier-stage runner."""
from common import *
from design import setup,seal,code
from score import score
import re

def manifest(out):
    files={**code()}
    for p in [S/k for k in ['PROTOCOL.md','PROTOCOL_DRAFT.md','protocol.sha256','official.txt']]+sorted(out.rglob('*')):
        if p.is_file() and p!=out/'manifest_stage9.json':
            assert p.resolve().is_relative_to(S)
            files[p.relative_to(S).as_posix()]=sha(p.read_bytes())
    return dict(batch=out.name,protocol=LOCK,upstream=PREV,files=files)

def main():
    upstream()
    stamp=(S/'official.txt').read_text().strip()
    assert re.fullmatch(r'\d{8}T\d{12}Z',stamp)
    out=S/'runs'/stamp
    assert out.resolve().is_relative_to(S)
    m=pack(manifest(out))
    assert m==(S/'manifest_stage9.json').read_bytes()==(out/'manifest_stage9.json').read_bytes()
    data=setup()
    pre=read(out/'execution_lock.json')
    assert pre['protocol']==LOCK and pre['upstream']==PREV
    verify_amendment(out,pre)
    assert (out/'execution_lock.sha256').read_bytes()==(sha(pack(pre))+'\n').encode()
    assert pre['planned']=={k:sha(pack(v)) for k,v in data.items()}
    for k in data:
        p=out/'schedule.json' if k=='schedule' else out/'instrument'/(k+'.json')
        assert pack(data[k])==p.read_bytes()
    assert read(out/'runtime.json')['sha']==pre['dependencies']['sha']
    assert len(list((out/'public').glob('*/**/screen.png')))==259
    assert len(list((out/'cert').glob('*.json')))==len(list((out/'input').glob('*.json')))==36
    print(score(out,data))
    upstream()
    protocol()
    print('STAGE9 CASE1 PASS',stamp,sha(m))
def verify_amendment(out,pre):
    p=out/'amendment'
    assert sha(pack(pre))=='05480569dc67e714a6c4d5e2409fa4b8745114a336605fc84db5f070b84689b0'
    assert sha((p/'before.json').read_bytes())=='bb076b00cc4e43e29205549f40b8b402d34180012138493073bb88f7a3cfe911'
    for k,h in read(p/'before.json').items():
        assert sha((out/k).read_bytes())==h,k
    current=code()
    assert read(p/'correction_lock.json')==dict(code=current,note=sha((p/'SUPPLEMENT.md').read_bytes()))
    for name in ['score.py','recheck.py']:
        current['src/'+name]=sha((p/(name+'.original')).read_bytes())
    assert pre['code']==current

if __name__=='__main__':
    main()
