"""No browser, schedule, filesystem inputs from the experiment, or world information."""
from common import *
from dataclasses import replace
sys.path.insert(0,str(UP))
import compiler.obligation as ob
import backend.kernel as kernel
from compiler.lower import lower
from ir import Measure, View, Graph, Link
for module,k in [(ob,'compiler/obligation.py'),(kernel,'backend/kernel.py')]:
    assert Path(module.__file__).resolve()==UP/k

def decide(d):
    assert set(d) in ({'base','clear','prefix','observed','public_reference'},
                       {'base','clear','prefix','observed','public_reference','witness'})
    channel='encode_joint' if 'witness' in d else 'none'
    metric=(Measure('count','*'),)
    src=View('source','R',('x','g'),('x','g'),metric,('bucket',),('x',),'summary')
    dst=View('target','R',('g',),('g',),metric,(),(),'summary')
    edge=Link(src,dst,'interval_1d',('x',),'filter',False,True,True,False,(),'global',0,channel)
    p=lower(Graph((edge,),()))['plans'][0]
    def meta(cuts):
        return dict(independent=True,same_scope=True,where=[],metrics=[['count','*']],
                    axes=[dict(mode='binned',cuts=cuts,top_closed=False)])
    info={'public_reference':meta([0,1,2])}
    if 'witness' in d:
        info['witness']=meta(TICKS)
    m=kernel.RuntimeMountContract('public_ui','fixed',True,[[0,2,True,False]],'integer',True,
             {'x':[0,1,2]},[],group_presence='preserve_nonempty',channel=channel,evidence=info)
    prefix=d['prefix']
    split=prefix['cell0'][0][1]
    assert split in (1,1.5)
    tasks=ob.frames(p,prefix,m.bins)
    tasks={k:replace(t,action_template=t.action_template+'/split='+str(split)) for k,t in tasks.items()}
    return kernel.evaluate(p,m,dict(d,complete=True,snapshot='fixed'),tasks)
if __name__=='__main__':
    sys.stdout.buffer.write(pack([decide(d) for d in json.load(sys.stdin)]))
