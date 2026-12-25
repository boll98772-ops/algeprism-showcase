from common import *
import csv,io
from PIL import Image,ImageChops
from visible import reconstruct

def check_environment(out,data):
    browser=read(out/'browser.json')
    clean=read(out/'cleanup.json')
    assert browser['disconnected'] and browser['offline'] and browser['service_workers']=='block'
    assert browser['chromium']=='159.0.8154.6' and browser['versions']==['6.4.2','6.4.1',2,1440,960,True]
    assert not any(browser[k] for k in ['requests','blocked','errors','route_allowlist'])
    assert browser['contexts']==[j['opaque'] for j in data['schedule']]
    names=[n.lower() for pp,n in clean['tree'].values()]
    assert 'node.exe' in names and names.count(EXE.name)>=2
    assert clean['exit_code']==0 and not clean['remaining'][-1] and clean['samples']>0

def commit(path,data,write):
    b=data if isinstance(data,bytes) else pack(data)
    if write and not path.exists():
        put(path,b)
    assert path.read_bytes()==b,path
    return sha(b)

def compare(out,l,r,mode):
    a,b=[out/'public'/j['opaque'] for j in (l,r)]
    def same(path):
        assert (a/path).read_bytes()==(b/path).read_bytes(),(l,r,path)
    if mode!=2:
        same('readings.json')
        assert (out/'input'/(l['opaque']+'.json')).read_bytes()==(out/'input'/(r['opaque']+'.json')).read_bytes()
    for k in STEPS:
        same(k+'/main.svg')
        first,second=[read(d/k/'events.json')['audit'] for d in (a,b)]
        if mode==2:
            assert first.pop('ax').split('Joint counts')[0]==second.pop('ax').split('Joint counts')[0]
            assert 'Joint counts' in read(a/k/'events.json')['audit']['ax']
            assert (a/k/'extra.svg').read_bytes()!=(b/k/'extra.svg').read_bytes()
            with Image.open(a/k/'screen.png') as x,Image.open(b/k/'screen.png') as y:
                diff=ImageChops.difference(x.convert('RGB'),y.convert('RGB'))
                bounds=diff.getbbox()
                assert bounds
                # Four allowed visible numerals (rows three and four).
                def centers(im):
                    band=[i for i in range(im.height) if im.getpixel((1610,i))[:3]==(233,242,245)]
                    assert band==[band[0]+r*118+i for r in range(4) for i in range(108)]
                    return [band[0]+r*118+54 for r in [2,3]]
                ys=centers(x)
                assert ys==centers(y)
                for cx in [1780,2296]:
                    for cy,other in zip(ys,reversed(ys)):
                        box=(cx-35,cy-42,cx+35,cy+42)
                        twin=(cx-35,other-42,cx+35,other+42)
                        assert x.crop(box).tobytes()==y.crop(twin).tobytes()
                        assert diff.crop(box).getbbox(),bounds
                        diff.paste((0,0,0),box)
                assert diff.getbbox() is None,bounds
        else:
            same(k+'/screen.png')
            if mode:
                same(k+'/extra.svg')
        assert first==second,(l,r,k)

def score(out,data,write=False):
    check_environment(out,data)
    jobs=data['schedule']
    observations=[]
    inputs=[]
    hashes={}
    for i,j in enumerate(jobs):
        f=out/'public'/j['opaque']
        readings,d=reconstruct(f,j['split'])
        commit(f/'readings.json',readings,write)
        observations.append(readings)
        if i==0:
            assert [v for key,v in readings['cell0']['target']]==[3,5],'calibration'
        else:
            hashes[j['opaque']]=dict(input=commit(out/'input'/(j['opaque']+'.json'),d,write))
            inputs.append(d)
    certs=child('judge.py',inputs)
    assert len(certs)==len(inputs)==36
    for j,c in zip(jobs[1:],certs):
        hashes[j['opaque']]['cert']=commit(out/'cert'/(j['opaque']+'.json'),c,write)
    commit(out/'commitments.json',hashes,write)
    # Only now compare against the instrument-side truth or fault switch.
    rows=[]
    ids={}
    seen={}
    for j,truth,obs,c in zip(jobs,data['private'],observations,[None]+certs,strict=True):
        a,w,s,r,key=[j[k] for k in ['arm','world','split','rep','opaque']]
        assert obs['base']['mode']==a
        seen[a,w,s,r]=j
        for k,m in obs.items():
            actual=[n for g,n in m['target']]
            v=truth['truth'].get(k,truth['truth']['all'])
            assert (actual!=v)==(truth['inject'] and s==1.5 and k in ('cell0','cell1'))
            assert m['coarse']==[[[x,g],n] for x,g,n in truth['reference']['coarse']]
            if a==2:
                assert sum(m['extra'],[])==[n for x,g,n in truth['reference']['fine']]
        if c:
            proof=c['proof']
            q=c['values']
            expected='PASS' if s==1 or (a==2 and w=='A') else ('FAIL' if a==2 else 'UNKNOWN')
            assert q==dict(Q_proj=expected,Q_cons='PASS',Q_id='UNKNOWN',Q_wire='N/A'),(j,c)
            assert c['overall']==('FAIL' if expected=='FAIL' else 'UNKNOWN')
            assert proof['grant']=='public_ui' and proof['projection']==dict(all='PASS',cell0=expected,cell1=expected)
            assert ids.setdefault(s,proof['obligation_ids'])==proof['obligation_ids']
            reason={'PASS':'matched_independent_counts','FAIL':'projected_group_mismatch',
                    'UNKNOWN':'unaligned_bin_selection'}[expected]
            if expected=='UNKNOWN':
                assert proof['reason']==reason
                for k,bounds in [('cell0',(4,12)),('cell1',(0,8))]:
                    x=proof['bounds'][k]
                    assert x['reason']==reason and x['cut_buckets'] and (x['n_min'],x['n_max'])==bounds
        else:
            q=dict(Q_proj='N/A',Q_cons='N/A')
            reason='calibration_fault_off'
        rows.append(dict(arm=a,world=w,partition='cut' if s==1.5 else 'aligned',repeat=r,
                 Q_proj=q['Q_proj'],Q_cons=q['Q_cons'],overall=c['overall'] if c else 'N/A',
                 reason=reason,max_css_px=max(v['max_css_px'] for v in obs.values()),leak_audit='PASS',
                 left=str([n for g,n in obs['cell0']['target']]),opaque=key))
    assert len(seen)==37 and len(set(ids[1].values())|set(ids[1.5].values()))==6
    for j in jobs[1:]:
        if j['world']=='A':
            compare(out,j,seen[j['arm'],'B',j['split'],j['rep']],j['arm'])
    def teaser(a,w):
        return 'public/'+seen[a,w,1.5,1]['opaque']+'/cell0/screen.png'
    index=dict(panels=[teaser(0,'A'),teaser(0,'B'),teaser(1,'B'),teaser(2,'B')],
               comparison_A_for_panel4=teaser(2,'A'),crop_xyxy_pixels=dict(
               original=[240,290,2640,1020],with_evidence=[240,290,2640,1750]),
               caption=['Original A','Original B','Repeated margins B','Joint counts B; compare A companion'])
    commit(out/'teaser.json',index,write)
    buf=io.StringIO(newline='')
    writer=csv.DictWriter(buf,fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(sorted(rows,key=lambda r:(r['arm'],r['world'],r['partition'],r['repeat'])))
    commit(out/'summary_case1.csv',buf.getvalue().encode(),write)
    stats=dict(trajectories=36,calibration=[3,5],frames=259,pairs=18,leaks=0,
               max_css_px=max(r['max_css_px'] for r in rows),external_requests=0,
               Q_proj={k:sum(r['Q_proj']==k for r in rows) for k in ['PASS','UNKNOWN','FAIL']},
               Q_cons_pass=36,overall_unknown=33,overall_fail=3,obligations={str(k):v for k,v in ids.items()})
    commit(out/'audit.json',stats,write)
    return stats
