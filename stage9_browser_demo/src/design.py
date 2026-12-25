"""Generation and independent scoring side only."""
from common import *
from display import specification,panel
from itertools import product
import random

def setup():
    jobs=list(product(range(3),'AB',[1,1.5],range(1,4)))
    random.Random(117).shuffle(jobs)
    schedule=[dict(arm=a,world=w,split=s,rep=r,opaque=sha(pack(['case1',i,117]))[:18])
              for i,(a,w,s,r) in enumerate([(0,'B',1.5,0)]+jobs)]
    def clean(w):
        grid=[[1,1],[1,1]]+([[3,1],[1,3]] if w=='A' else [[1,3],[3,1]])
        return [[x,g] for x,counts in zip(SUPPORT,grid) for g,n in zip(G,counts) for _ in range(n)]
    rows=[clean(j['world']) for j in schedule]
    before=child('reference.py',rows)
    inputs=sha(pack(rows))
    private=[]
    render=[]
    for j,r,ref in zip(schedule,rows,before,strict=True):
        injected=j['world']=='B' and j['rep']!=0
        target=sorted([[x,G[1-G.index(g)] if injected and x>=1 else g] for x,g in r])
        def count(lo,hi):
            return [sum(lo<=x<hi and g==c for x,g in r) for c in G]
        truth={k:count(*v) for k,v in windows(j['split']).items()}
        for key,width in [('coarse',1),('fine',.5)]:
            cells=ref[key]
            assert len(cells)==int(4/width)
            for x,g,n in cells:
                assert n==count(x,x+width)[G.index(g)]
        coarse=[dict(x=x,end=x+1,g=g,n=n) for x,g,n in ref['coarse']]
        fine=[n for x,g,n in ref['fine']]
        margins=[sum(t['n'] for t in coarse if t[k]==v) for k,v in [('x',0),('x',1),('g',G[0]),('g',G[1])]]
        vals=[[],[[v,v] for v in margins],[fine[i:i+2] for i in range(0,8,2)]][j['arm']]
        datasets=dict(coarse=coarse,target=[dict(x=x,g=g) for x,g in target])
        render.append(dict(opaque=j['opaque'],split=j['split'],datasets=datasets,extra=panel(j['arm'],vals)))
        private.append(dict(clean=r,reference=ref,target=target,inject=injected,truth=truth,
                            before=sha(pack([r,ref])),after=sha(pack([r,ref]))))
    after=child('reference.py',rows)
    assert inputs==sha(pack(rows)) and before==after
    for i,item in enumerate(private):
        item['after']=sha(pack([rows[i],after[i]]))
        assert item['before']==item['after']
    return dict(schedule=schedule,private=private,render=render,spec=specification())

def code():
    return {p.relative_to(S).as_posix():sha(p.read_bytes()) for p in sorted((S/'src').glob('*.py'))}
def seal(data):
    upstream()
    return dict(protocol=LOCK,upstream=PREV,dependencies=deps(),code=code(),
                planned={k:sha(pack(v)) for k,v in data.items()},seed=117,
                serialization='sorted UTF-8 compact JSON, fixed increasing bins, Blue then Orange',
                path_note='Public export uses configurable locations and pinned dependency hashes')
