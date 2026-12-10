from playwright.sync_api import sync_playwright
from pathlib import Path
import threading,http.server,functools,json,fitz,os,traceback
root=Path(os.environ.get('GITHUB_WORKSPACE',Path.cwd()));out=Path(os.environ.get('KSH_QA_OUT','ksh-r13c-evidence'));out.mkdir(exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*x):pass
base='https://ksh-qa.invalid/'
reports=[];net=[];errors=[];pdfs=[];roles={'owner':'dashboard.html?embed_demo=1','ipad':'owner-ipad.html?embed_demo=1','booking':'index-product-demo.html','member':'member.html?demo=1'}
def check(name,fn):
 try:fn();reports.append({'name':name,'pass':True});print('PASS',name,flush=True)
 except Exception as e:reports.append({'name':name,'pass':False,'error':traceback.format_exc()[-5000:]});print('FAIL',name,(str(e) or traceback.format_exc().splitlines()[-3])[:900],flush=True)
 (out/'report.json').write_text(json.dumps({'mode':'Chromium with intercepted repository assets and fixture GET; no upstream network','tests':reports,'network':net,'pageerrors':errors,'pdfs':pdfs,'commit':os.environ.get('GITHUB_SHA','local')},ensure_ascii=False,indent=2))
def route(r):
 u=r.request.url;m=r.request.method
 if u.startswith(base) and m=='GET':
  from urllib.parse import urlparse,unquote
  import mimetypes
  f=root/unquote(urlparse(u).path.lstrip('/'));
  if f.is_file():r.fulfill(status=200,body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')
  else:r.fulfill(status=404,body='not found')
  return
 net.append({'method':m,'origin':u.split('/')[2] if '://' in u else '', 'path':u.split('?')[0].split('/')[-1]})
 if m=='GET' and 'dpro-car-service-control-adapter/' in u:
  d={'ok':True,'fixtureOnly':True,'shop_name':'架空DEMO','shop_settings':{'shop_name':'架空DEMO'},'data':[],'rows':[],'customers':[],'reservations':[],'inquiries':[],'business_days':[],'special_days':[],'services':[],'notices':[],'calendar':[],'stats':{},'summary':{},'items':[]}
  r.fulfill(status=200,json=d,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*'});return
 if m=='OPTIONS':r.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET','Access-Control-Allow-Headers':'*'});return
 r.abort()
def setup(b,w):
 c=b.new_context(viewport={'width':w,'height':900 if w>=768 else 740},has_touch=w<768,service_workers='block');c.route('**/*',route);c.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e)[:300])));return c
def open_support(p,k):
 e=p.locator('#kshSupportSidebar')
 if k=='owner' and p.evaluate("matchMedia('(max-width: 980px)').matches"):
  # The closing transition can leave a positive x momentarily even when the menu is closed.
  # Use actual menu state, then require the visible, fully opened geometry before clicking.
  if not p.locator('#sidebar').evaluate("e=>e.classList.contains('open')"):
   p.locator('.mobile-menu').click()
  p.wait_for_function("""()=>{const s=document.querySelector('#sidebar');return s.classList.contains('open')&&Math.abs(s.getBoundingClientRect().left)<1;}""",timeout=4000)
 e.scroll_into_view_if_needed();e.click();dlg=p.locator('.ksh-support-r13-dialog[open]');dlg.wait_for(state='visible');assert dlg.locator('a').count()==3
 return dlg

def start_tour(p,k):
 if k=='owner':open_support(p,k).locator('[data-support=tutorial]').click()
 else:p.locator('#kshSupportDashboard [data-support=tutorial]').click()

with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,args=['--no-sandbox'])
 for w in [1440,768,390,320]:
  c=setup(b,w);p=c.new_page();p.set_default_timeout(2500)
  for k,url in roles.items():
   def entry():
    p.goto(base+url,wait_until='load');cards=p.locator('#kshSupportDashboard a');assert cards.count()==(0 if k=='owner' else 3)
    if k=='owner':
     assert p.locator('#section-today .ksh-support-r13').count()==0
     assert p.locator('#sidebar .nav > :last-child').get_attribute('id')=='kshSupportSidebar'
    dlg=open_support(p,k)
    if k=='owner':p.screenshot(path=str(out/f'popup-{w}.png'))
    p.keyboard.press('Escape');dlg.wait_for(state='detached');p.wait_for_function("document.activeElement.matches('.mobile-menu')" if k=='owner' and w<=980 else "document.activeElement.id==='kshSupportSidebar'");
    if k=='owner' and w<=980: p.wait_for_function("!document.querySelector('#sidebar').classList.contains('open')")
    for i in [0,2]:
     links=open_support(p,k).locator('a') if k=='owner' else cards
     with p.expect_popup() as pop:links.nth(i).click()
     t=pop.value;t.wait_for_load_state('domcontentloaded');assert f'role={k}' in t.url;assert t.evaluate('window.opener===null');
     # Register the close listener before click. Do not mistake a racing close for a timeout.
     t.locator('#return').filter(has_text='このタブを閉じる').wait_for(state='visible')
     with t.expect_event('close',timeout=6000):
      try:t.locator('#return').click(no_wait_after=True)
      except Exception:
       if not t.is_closed():raise
     assert t.is_closed(), 'child tab did not close'
     assert not p.is_closed(), 'original business tab closed'
     if k=='owner':
      p.keyboard.press('Escape');p.locator('.ksh-support-r13-dialog[open]').wait_for(state='detached')
      p.wait_for_function("document.activeElement.matches('.mobile-menu')" if w<=980 else "document.activeElement.id==='kshSupportSidebar'")
      if w<=980:p.wait_for_function("!document.querySelector('#sidebar').classList.contains('open')")
    assert p.url==base+url
    if k=='owner':
     if p.locator('.ksh-support-r13-dialog[open]').count():p.keyboard.press('Escape');p.locator('.ksh-support-r13-dialog[open]').wait_for(state='detached')
     assert p.locator('#kshSupportDashboard').count()==0
   check(f'{w} {k} cards/modal/two popups',entry)
  for k,url in list(roles.items())[:2]:
   def tour():
    p.goto(base+url,wait_until='load');p.locator('#embed-demo-banner').wait_for();start_tour(p,k);card=p.locator('.dpt-card');card.wait_for(timeout=9000);count=p.evaluate('DPROCarServiceTutorial.stepCount')
    for i in range(count):
     assert card.locator('.dpt-step').inner_text()==f'STEP {i+1} / {count}'
     # Require settled geometry after the application's asynchronous rendering; still assert non-overlap.
     p.wait_for_function('''async () => { const c=document.querySelector('.dpt-card'), h=document.querySelector('.dpt-highlight'); if(!c||!h||h.hidden)return false; const measure=()=>[c,h].map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]}); const a=measure(); await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))); const b=measure();return a.every((x,i)=>x.every((v,j)=>Math.abs(v-b[i][j])<0.5)); }''',timeout=4000)
     r=card.bounding_box();h=p.locator('.dpt-highlight').bounding_box();assert h,f'missing target {i}'
     assert r['x']>=0 and r['y']>=0 and r['x']+r['width']<=w+1 and r['y']+r['height']<=p.viewport_size['height']+1,(i,r)
     assert r['x']+r['width']<=h['x']+1 or h['x']+h['width']<=r['x']+1 or r['y']+r['height']<=h['y']+1 or h['y']+h['height']<=r['y']+1,(i,r,h)
     if i==0:p.screenshot(path=str(out/f'tour-{k}-{w}.png'))
     if i==1:card.locator('[data-back]').click();assert card.locator('.dpt-step').inner_text().startswith('STEP 1 ');card.locator('[data-next]').click()
     card.locator('[data-next]').click()
    assert not card.count();assert p.locator('#section-today.active').count()==1
   check(f'{w} {k} tutorial all steps/bounds/back/restore',tour)
  for k in roles:
   def guide():
    p.goto(base+'ksh-operation-guide-r13c.html?role='+k);p.locator('#article h2').wait_for();n=p.locator('#topics button').count();assert n>0
    assert p.locator('#roles [aria-pressed=true]').get_attribute('data-role')==k
    for i in range(n):
     if w<=700:p.locator('#select').select_option(index=i)
     else:p.locator('#topics button').nth(i).click()
     assert p.locator('#article h2').inner_text()==p.locator('#topics button').nth(i).inner_text()
    assert p.locator('.faq-panel').is_visible() and p.evaluate('document.documentElement.scrollWidth<=innerWidth');assert not p.locator('#print').count()
    if k=='owner':p.screenshot(path=str(out/f'guide-{w}.png'),full_page=True)
   check(f'{w} {k} guide all topics/FAQ',guide)
  if w in (390,320):
   def touch():
    p.goto(base+roles['owner']);p.locator('#embed-demo-banner').wait_for();start_tour(p,'owner');card=p.locator('.dpt-card');card.wait_for(timeout=9000);h=card.locator('.dpt-handle').bounding_box();before=card.bounding_box();cdp=c.new_cdp_session(p);x=h['x']+h['width']/2;y=h['y']+h['height']/2;dy=-70 if before['y']>90 else 70;cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y+dy}]});cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});p.wait_for_timeout(150);after=card.bounding_box();assert abs(before['y']-after['y'])>5,(before,after);card.locator('[data-close]').click();assert not card.count()
   check(f'{w} actual browser touch drag',touch)
  def legacy_link():
   def assert_legacy_modal():
    dlg=p.locator('.ksh-support-r13-dialog[open]');dlg.wait_for(state='visible',timeout=4000);assert dlg.locator('a').count()==3;assert p.locator('#kshSupportDashboard').count()==0;p.keyboard.press('Escape');dlg.wait_for(state='detached')
   # Check same-document fragment navigation as well as a fresh document with the legacy hash.
   p.goto(base+roles['owner'],wait_until='load');p.locator('#kshSupportSidebar').wait_for(state='attached');p.goto(base+roles['owner']+'#dpro-tutorial-guide-center-entry',wait_until='load');assert_legacy_modal()
   p.reload(wait_until='load');assert_legacy_modal()
  check(f'{w} owner legacy guide URL opens modal only',legacy_link)
  c.close()
 c=setup(b,1440);c.add_init_script("Object.defineProperty(window,'print',{configurable:true,writable:true,value:()=>{window.__printed=(window.__printed||0)+1}})");p=c.new_page();p.set_default_timeout(3000)
 for k in roles:
  for i,kind in enumerate(['quick','detail']):
   def manual():
    p.goto(base+'ksh-support-print.html?role='+k);p.locator(f'[data-role={k}].print-choice button').nth(i).click();p.locator('#print').click();file=out/f'{k}-{kind}.pdf';p.pdf(path=str(file),prefer_css_page_size=True,print_background=True);doc=fitz.open(file);assert len(doc)>0,'empty PDF';assert kind!='quick' or len(doc)==1,('quick pages',len(doc));assert all(abs(pg.rect.width-595)<3 and abs(pg.rect.height-842)<3 and len(pg.get_text().strip())>30 for pg in doc),[(pg.rect.width,pg.rect.height,len(pg.get_text().strip())) for pg in doc];txt=''.join(pg.get_text() for pg in doc);assert '印刷・PDF保存' not in txt,'print controls leaked';pdfs.append({'role':k,'kind':kind,'pages':len(doc),'text_chars':len(txt)})
    for n,pg in enumerate(doc):pg.get_pixmap(matrix=fitz.Matrix(.9,.9)).save(out/f'{k}-{kind}-{n+1}.png')
    assert p.evaluate('window.__printed')==1,('print handler calls',p.evaluate('window.__printed'))
   check(f'{k} {kind} print click + PDF',manual)
 def negative_gate():
  p.goto(base+roles['owner']);p.locator('#embed-demo-banner').wait_for();p.route('**/api/shop-settings',lambda r:r.fulfill(status=200,json={'ok':True,'fixtureOnly':False},headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'*'}));start_tour(p,'owner');p.locator('#kshTutorialStatus').wait_for(timeout=10000);assert not p.locator('.dpt-card').count()
 check('fixtureOnly=false fail closed',negative_gate)
 c.close();b.close()
print('SUMMARY',sum(x['pass'] for x in reports),len(reports),'errors',len(errors),'nonGET',sum(n['method'] not in ('GET','OPTIONS') for n in net),flush=True)
if not all(x['pass'] for x in reports) or any(n['method'] not in ('GET','OPTIONS') for n in net) or errors:raise SystemExit(1)
