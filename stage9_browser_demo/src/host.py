"""Renderer. Fresh context per trajectory. Driver has only render payloads and public action coordinates."""
from common import *
from display import HTML,RENDER,specification
from collect import collect
from playwright.sync_api import sync_playwright

ARGS=['--disable-background-networking','--disable-component-update','--no-first-run',
      '--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND','--disable-sync','--disable-breakpad']
def session(page,d,libs,folder):
    page.set_content(HTML)
    for lib in libs:
        page.add_script_tag(content=lib)
    v=page.evaluate(RENDER,dict(spec=dict(specification(),datasets=d['datasets']),extra=d['extra']))
    assert v==['6.4.2','6.4.1',2,1440,960,True],v
    collect(page,d['split'],folder)
    return v

def main(jobs,out):
    libs=[p.read_text('utf8') for p in JS]
    log=dict(executable=EXE.name,args=ARGS,service_workers='block',offline=True,route_allowlist=[],
             transport='in-memory',requests=[],blocked=[],errors=[],contexts=[],timezone='UTC')
    with sync_playwright() as w:
        br=w.chromium.launch(executable_path=EXE,headless=True,args=ARGS)
        try:
            log['chromium']=br.version
            assert br.version=='159.0.8154.6'
            for j in jobs:
                c=br.new_context(viewport=dict(width=1440,height=960),device_scale_factor=2,
                              locale='en-US',timezone_id='UTC',offline=True,service_workers='block')
                try:
                    c.on('request',lambda req:log['requests'].append(req.resource_type))
                    def block(route):
                        log['blocked'].append(route.request.resource_type)
                        route.abort()
                    c.route('**/*',block)
                    p=c.new_page()
                    p.on('pageerror',lambda err:log['errors'].append(err.name))
                    p.on('websocket',lambda _:log['errors'].append('socket'))
                    log['versions']=session(p,j,libs,out/'public'/j['opaque'])
                    assert len(c.pages)==1
                finally:
                    c.close()
                log['contexts'].append(j['opaque'])
                print('closed',len(log['contexts']),flush=True)
        finally:
            br.close()
            log['disconnected']=not br.is_connected()
            put(out/'browser.json',log)
if __name__=='__main__':
    main(json.load(sys.stdin),Path(sys.argv[1]))
