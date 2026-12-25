"""Visible surface only. No data bindings, requests, or Vega objects."""
from common import *
import time
MAP="""()=>{
const base=document.querySelector('.coarseShapes_marks').getScreenCTM()
const ticks=[...document.querySelector('.role-axis-label').children].map(e=>[+e.textContent,e.getScreenCTM().e])
return {ticks,origin:[base.e,base.f],scale:[base.a,base.d],zoom:visualViewport.scale}
}"""
EVENTS="""()=>{
window.events=[]
for (let t of ['pointerdown','pointermove','pointerup','dblclick'])
 document.addEventListener(t,e=>events.push([t,e.clientX,e.clientY,e.buttons,e.isTrusted,e.timeStamp,!!e.target.closest('#chart')]),true)
}"""
SCAN="""()=>{
const all=[...document.body.querySelectorAll('*:not(script)')]
const labels=all.filter(e=>e.matches('svg text'))
const bad=[]
for(const e of all){
 const tag=e.tagName
 for(const k of e.getAttributeNames()){
  if(k==='title'&&e.id==='chart'&&e.getAttribute(k)==='')continue
  if(/^(data-|on|title$|href$|xlink:href$|hidden$|aria-label|aria-description|aria-details)/i.test(k)
    && !(k==='aria-label'&&e.id==='chart'&&e.getAttribute(k)==='Vega visualization'))bad.push([tag,k])
 }
 if(e.matches('title,desc,a,foreignObject,iframe,[role=tooltip],.role-legend,canvas,img,input,aside,dialog'))bad.push(tag)
 if(tag==='text'){
  const r=e.getBoundingClientRect()
  if(!e.checkVisibility({opacityProperty:true,visibilityProperty:true})||r.width===0||r.height===0||
     r.left<0||r.top<0||r.right>innerWidth||r.bottom>innerHeight||getComputedStyle(e).fill==='none')bad.push(['hidden',e.textContent])
 }
}
const brush=document.querySelector('.brush_brush path').getBoundingClientRect()
return {bad,hoverTitle:document.querySelector('#chart').getAttribute('title'),brush:[brush.left,brush.right,brush.width,brush.height],textCount:labels.length,
 roles:all.filter(e=>e.hasAttribute('aria-label')).map(e=>e.getAttribute('aria-label')),
 html:all.filter(e=>!e.closest('svg')).map(e=>[e.tagName,e.id,e.className,e.children.length]),
 marks:all.filter(e=>e.matches('.role-mark path')).map(e=>{const r=e.getBoundingClientRect()
 return [e.parentNode.getAttribute('class'),r.x,r.y,r.width,r.height,e.checkVisibility({opacityProperty:true,visibilityProperty:true})]}),
 scroll:[scrollX,scrollY],resources:performance.getEntriesByType('resource').length}
}"""
SERIAL="""()=>Array.from(document.querySelectorAll('svg'),e=>new XMLSerializer().serializeToString(e))"""
def collect(page,split,folder):
    page.evaluate(EVENTS)
    m=page.evaluate(MAP)
    ticks=dict(m['ticks'])
    x0=ticks[0]
    unit=(ticks[2]-x0)/2
    y=round(m['origin'][1]+90)
    for step in STEPS:
        box=windows(split).get(step)
        page.evaluate('events.length=0')
        if box:
            a,b=[int(x0+unit*x) for x in box]
            page.mouse.move(a,y)
            page.mouse.down()
            page.mouse.move(b,y,steps=24)
            page.mouse.up()
        elif step!='base':
            page.mouse.dblclick(int(x0+unit*.8),y)
        else:
            page.mouse.move(int(x0+unit*.3),y)
        start=time.perf_counter()
        samples=[]
        while True:
            time.sleep(0.100)
            svgs=page.evaluate(SERIAL)
            elapsed=round((time.perf_counter()-start)*1000,3)
            samples.append([elapsed,sha(pack(svgs))])
            if elapsed>5000:
                raise RuntimeError('incomplete capture')
            if elapsed>=300 and len(samples)>=3 and len(set(h for t,h in samples[-3:]))==1:
                break
        scan=page.evaluate(SCAN)
        scan['ax']=page.locator('body').aria_snapshot()
        png=page.screenshot(type='png',scale='device')
        assert svgs==page.evaluate(SERIAL)
        for name,svg in zip(['main','extra'],svgs):
            put(folder/step/(name+'.svg'),svg.encode())
        put(folder/step/'screen.png',png)
        put(folder/step/'events.json',dict(mapping=page.evaluate(MAP),events=page.evaluate('events'),
                  stability=samples,audit=scan,requested=box))
