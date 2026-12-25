"""Replay the visible SVG grammar. DOM order is retained for the separate equality audit."""
from common import *
import re,xml.etree.ElementTree as ET
from PIL import Image
from display import panel

def tree(b):
    root=ET.fromstring(b)
    for e in root.iter():
        e.tag=e.tag.split('}')[-1]
        assert e.tag in ('svg','g','text','path','defs','clipPath','line','rect')
        assert not any(k.startswith(('data-','on','aria-label')) or k.endswith('href') for k in e.attrib)
        assert e.get('opacity')!='0' and e.get('visibility')!='hidden'
        if e.get('display')=='none':
            assert e.tag=='path' and e.get('class')=='foreground' and not e.get('d') and not e.text and not len(e)
        if 'clip-path' in e.attrib:
            assert e.tag=='g' and re.fullmatch(r'url\(#clip\d+\)',e.get('clip-path'))
        if e.tag=='text':
            assert e.text and e.get('fill') not in ('transparent','none',None)
    return root

def groups(root,c):
    return [e for e in root.iter('g') if c in e.get('class','').split()]
def xy(t):
    return list(map(float,re.match(r'translate\(([^,]+),([^)]+)\)',t.get('transform')).groups()))
def rect(p):
    a,b,w,h,neg=map(float,re.fullmatch('M([^,]+),([^h]+)h([^v]+)v([^h]+)h([^Z]+)Z',p.get('d')).groups())
    assert w==-neg
    return [a,b,w,h]
def inspect_frame(folder,step,split):
    path=folder/step
    raw=[(path/'main.svg').read_bytes()]
    if (path/'extra.svg').exists():
        raw.append((path/'extra.svg').read_bytes())
    with Image.open(path/'screen.png') as im:
        assert im.size==(2880,1920) and im.format=='PNG'
        im.verify()
    rec=read(path/'events.json')
    scan=rec['audit']
    assert not scan['bad'] and scan['hoverTitle'] in ('',None) and scan['roles']==['Vega visualization']
    assert scan['scroll']==[0,0] and scan['resources']==0
    assert [e[0] for e in scan['html']]==['MAIN','HEADER','H1','DIV','DIV','DIV','DIV','FORM','DIV','FOOTER']
    assert scan['html'][7][-1]==0 and 'tooltip' not in scan['ax'].lower()
    samples=rec['stability']
    assert len(samples)>=3 and 300<=samples[-1][0]<=5000
    assert all(t-u>=100 for (t,_),(u,_) in zip(samples,[[0,None]]+samples[:-1]))
    assert all(h==sha(pack([b.decode() for b in raw])) for _,h in samples[-3:])
    root=tree(raw[0])
    assert not groups(root,'role-legend')
    axes=groups(root,'role-axis-label')
    assert [[e.text for e in a] for a in axes]==[['0','0.5','1','1.5','2'],G,G,['0','2','4','6']]
    assert [e.get('class').split()[-1] for e in groups(root,'role-mark')]==[
        'brush_brush_bg','coarseShapes_marks','coarseLabels_marks','brush_brush',
        'targetShapes_marks','targetShapes_marks','targetLabels_marks']
    mapping=rec['mapping']
    ticks=mapping['ticks']
    ox,oy=mapping['origin']
    assert mapping['scale']==[1,1] and mapping['zoom']==1 and [x for x,t in ticks]==TICKS
    zero=ticks[0][1]
    unit=(ticks[-1][1]-zero)/2
    assert unit==240
    errors=[]
    for (x,u),e in zip(ticks,axes[0],strict=True):
        px=xy(e)[0]
        errors.extend([abs(zero+x*unit-u),abs(px-60-240*x),abs(ox+px-u)])
    marks=scan['marks']
    assert len(marks)==8 and all(m[-1] for m in marks)
    coarse=[]
    for i,(p,t) in enumerate(zip(groups(root,'coarseShapes_marks')[0],groups(root,'coarseLabels_marks')[0],strict=True)):
        x,g=divmod(i,2)
        box=rect(p)
        assert box==[60+x*240,100*g,240,100] and xy(t)==[180+x*240,57+100*g]
        assert marks[i+1][1:5]==[ox+box[0],oy+box[1],240,100]
        coarse.append([[x,G[g]],int(t.text)])
    assert len(coarse)==4
    target=[]
    for i,(p,t) in enumerate(zip(groups(root,'targetShapes_marks'),groups(root,'targetLabels_marks')[0],strict=True)):
        n=int(t.text)
        assert p[0].get('fill')==['#2869B2','#D97717'][i] and len(p)==1
        x,y,w,h=rect(p[0])
        assert x==0 and w==80 and abs(h-n*200/6)<.001 and abs(y+h-200)<.001
        assert abs(xy(t)[1]-y+10)<.01 and xy(t)[0]==70+i*140
        assert abs(marks[6+i][4]-h)<.01 and marks[6+i][3]==80
        target.append([[G[i]],n])
    extra=[]
    mode=0
    count=len(list(root.iter('text')))
    if len(raw)==2:
        sub=tree(raw[1])
        count+=len(list(sub.iter('text')))
        cells=[int(t.text) for t in groups(sub,'readings')[0].iter('text')]
        assert len(cells)==8
        extra=[cells[i:i+2] for i in range(0,8,2)]
        mode={'Joint counts':2,'Marginal counts':1}[sub[0].text]
        assert ET.tostring(sub)==ET.tostring(tree(panel(mode,extra).encode()))
        c=[n for k,n in coarse]
        if mode==1:
            assert extra==[[n,n] for n in [sum(c[:2]),sum(c[2:]),sum(c[::2]),sum(c[1::2])]]
        else:
            assert c==[extra[i][j]+extra[i+1][j] for i in [0,2] for j in [0,1]]
    assert count==scan['textCount']
    ev=rec['events']
    assert all(e[4] and e[6] and ox<=e[1]<=ox+600 and abs(e[2]-oy-90)<=1 for e in ev)
    assert all(a[5]<=b[5] for a,b in zip(ev,ev[1:]))
    brush=rect(groups(root,'brush_brush')[0][0])
    assert brush==rect(groups(root,'brush_brush_bg')[0][0])
    expected=windows(split).get(step)
    assert rec['requested']==expected
    raw_domain=[]
    types=[e[0] for e in ev]
    if expected:
        assert types==['pointermove','pointerdown']+['pointermove']*24+['pointerup']
        assert all(e[3]==1 for e in ev[1:-1]) and ev[-1][3]==0
        assert brush[1]==0 and brush[3]==200 and scan['brush'][3]==200
        left,right=expected
        for i,e in enumerate(ev[1:-1]):
            errors.append(abs(e[1]-(zero+unit*(left+(right-left)*i/24))))
        for i,v in enumerate(expected):
            u=zero+v*unit
            edge=ox+brush[0]+i*brush[2]
            raw_domain.append((edge-zero)/unit)
            errors.extend([abs(u-ev[[1,-1][i]][1]),abs(edge-u),abs(scan['brush'][i]-u)])
            assert [x for x in TICKS if abs(zero+x*unit-edge)<=1]==[v]
            assert min(abs(x-v)*unit for x in SUPPORT)>2,'boundary_overlap_unverified'
    else:
        assert brush==[0,0,0,0] and scan['brush'][2:]==[0,0]
        assert types==(['pointermove'] if step=='base' else ['pointermove']+['pointerdown','pointerup']*2+['dblclick'])
    assert max(errors)<=1,'boundary_overlap_unverified'
    return dict(coarse=coarse,target=target,extra=extra,mode=mode,brush=brush,normalized=expected,
                axis=ticks,origin=[ox,oy],raw_domain=raw_domain,max_css_px=max(errors),
                rationale='unique tick; tolerance band excludes all support points' if expected else 'no brush')

def reconstruct(folder,split):
    f={k:inspect_frame(folder,k,split) for k in STEPS}
    base=f['base']
    for k,v in f.items():
        assert all(v[key]==base[key] for key in ['coarse','extra','mode','axis','origin'])
        if k.startswith('reset') or k=='clear':
            assert v['target']==base['target']
    prefix={k:[v['normalized']+[True,False]] for k,v in f.items() if v['normalized']}
    d=dict(base=base['target'],clear=f['clear']['target'],public_reference=base['coarse'],
           prefix=prefix,observed={k:f[k]['target'] for k in prefix})
    if base['mode']==2:
        d['witness']=[[[TICKS[i],g],n] for i,row in enumerate(base['extra']) for g,n in zip(G,row)]
    return f,d
