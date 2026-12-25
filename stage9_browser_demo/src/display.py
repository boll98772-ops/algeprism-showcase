from common import *
import copy

def specification():
    v=json.loads((S/'PROTOCOL.md').read_text('utf8').split(chr(96)*3+'json')[1].split(chr(96)*3)[0])
    a,b=v['hconcat']
    a['encoding']['x']['axis'].update(title='Position',format='~g',grid=False)
    a['encoding']['y'].update(axis=dict(title=None,labelAngle=0),scale=dict(domain=G))
    a['encoding']['color']['scale'].update(range=['#f2f8fc','#70bcb8'])
    a['mark'].update(stroke='white',strokeWidth=3)
    a['params'][0]['select']['mark']=dict(fill='#184995',fillOpacity=.14,stroke='#183c80',strokeWidth=2)
    b['encoding']['y'].update(axis=dict(title='Count',values=[0,2,4,6]))
    b['encoding']['x'].update(axis=dict(title=None,labelAngle=0),scale=dict(domain=G))
    b['mark'].update(size=80,cornerRadiusTopLeft=4,cornerRadiusTopRight=4)
    for u,key in [(a,'coarse'),(b,'target')]:
        mark={k:u.pop(k) for k in ['mark','params','encoding'] if k in u}
        mark['name']=key+'Shapes'
        enc=copy.deepcopy(mark['encoding'])
        del enc['color']
        if u==a:
            del enc['x2']
            enc['x']['field']='mid'
            u['transform']=[dict(calculate='(datum.x+datum.end)/2',**{'as':'mid'})]
        enc['text']=dict(field='n',type='quantitative',format='d')
        label=dict(type='text',fontSize=24,fontWeight=700,color='#102b44',aria=False,tooltip=False,dy=0 if u==a else -17)
        u['layer']=[mark,dict(name=key+'Labels',mark=label,encoding=enc)]
    v.update(spacing=95,config=dict(aria=False,font='Arial',view=dict(stroke=None),
        axis=dict(labelFontSize=17,labelColor='#364b63',tickColor='#aabccc',domainColor='#aabccc',
                  gridColor='#dfe8ee',titleFontSize=16,titlePadding=13,labelPadding=9,titleColor='#364b63')))
    return v

def panel(mode,rows):
    if mode==0:
        return ''
    fine=mode==2
    title='Joint counts' if fine else 'Marginal counts'
    desc='Position by category' if fine else 'Repeated totals'
    names=G if fine else ['Copy 1','Copy 2']
    labels=['0 ≤ x < 0.5','0.5 ≤ x < 1','1 ≤ x < 1.5','1.5 ≤ x < 2'] if fine else ['0 ≤ x < 1','1 ≤ x < 2','Blue','Orange']
    def txt(x,y,t,size=20,w=400,c='#132e43',anchor='middle'):
        t=str(t).replace('<','&lt;')
        return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{c}" text-anchor="{anchor}">{t}</text>'
    s='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="312" font-family="Arial">'
    s+=txt(30,62,title,30,700,anchor='start')+txt(30,103,desc,21,400,'#52697b','start')
    s+=txt(30,246,'Before selection',18,700,'#20726e','start')
    for i,t in enumerate(labels):
        s+=txt(604,89+59*i,t,20,400,anchor='end')
    for j,name in enumerate(names):
        x=770+j*258
        s+=txt(x,36,name,20,700,('#2869B2','#ad5500')[j] if fine else '#425469')
    s+='<g class="readings">'
    for i,row in enumerate(rows):
        for j,n in enumerate(row):
            x=770+258*j
            s+=f'<rect x="{x-125}" y="{53+59*i}" width="250" height="54" rx="6" fill="#e9f2f5"/>'
            s+=txt(x,88+59*i,n,23,700)
    return s+'</g></svg>'

HTML="""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-eval' 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'">
<style>
*{box-sizing:border-box}body{margin:0;background:#fff;color:#132e43;font-family:Arial}
main{margin:0 auto;width:1200px;padding-top:51px}
header{font-size:17px;letter-spacing:2px;font-weight:bold;color:#20726e}
h1{font-size:43px;letter-spacing:-1px;margin:14px 0 37px}
.row{display:grid;grid-template-columns:760px auto;padding-left:31px;font-size:23px;font-weight:bold}
#chart{margin:14px 0 0 35px;height:344px}#extra{border-top:2px solid #c8d7df;padding-top:14px}
svg{display:block}footer{font-size:16px;color:#4b6576;border-top:1px solid #dce5ec;padding:14px 30px}
</style></head><body><main><header>COORDINATED VIEWS</header>
<h1>Distribution by selected range</h1>
<div class="row"><div>Counts by position</div><div>Selected counts</div></div>
<div id="chart"></div><div id="extra"></div>
<footer>Drag across the left chart to select a range. Double-click to clear.</footer>
</main></body></html>"""

RENDER="""async ({spec,extra})=>{
 document.querySelector('#extra').innerHTML=extra
 const chart=new vega.View(vega.parse(vegaLite.compile(spec).spec),{renderer:'svg',hover:false,tooltip:false})
 chart.initialize('#chart')
 await chart.runAsync()
 await document.fonts.ready
 return [vega.version,vegaLite.version,devicePixelRatio,innerWidth,innerHeight,document.fonts.check('18px Arial')]
}"""
