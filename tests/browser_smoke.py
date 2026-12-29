"""CI browser regression checks at the actual project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import tempfile,shutil,threading,json,os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
def main():
 cfg=json.loads((ROOT/'config.json').read_text());name=json.loads((ROOT/'tool.json').read_text())['id'];shots=ROOT/'browser-checks';shots.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory() as tmp:
  shutil.copytree(ROOT/'dist',Path(tmp)/name);server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=tmp));threading.Thread(target=server.serve_forever,daemon=True).start()
  try:
   with sync_playwright() as p:
    kwargs={'executable_path':os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}
    browser=p.chromium.launch(**kwargs);page=browser.new_page(viewport={'width':1280,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(f'http://127.0.0.1:{server.server_port}/{name}/');page.wait_for_selector('#loading',state='hidden',timeout=60000);page.wait_for_selector('#results[aria-busy="false"]');assert page.locator('#results .record').count()>0
    # Moving between filters and matches must preserve the shareable URL.
    url=page.url
    assert page.inner_text('#view-results').split()[1]==page.inner_text('#result-count').split()[0]
    page.click('#view-results')
    assert page.locator('#result-count:focus').count()==1
    page.click('#edit-search')
    assert page.locator('#query:focus').count()==1
    page.press('#query','Enter')
    assert page.locator('#result-count:focus').count()==1 and page.url==url
    page.click('#toggle-filters')
    page.click('#next-place')
    page.wait_for_function("document.querySelector('#presets').scrollLeft>0")
    page.click('#previous-place')
    page.wait_for_function("document.querySelector('#presets').scrollLeft===0")
    # A fresh mobile visit shows the answer without a jump or filter.
    phone=browser.new_page(viewport={'width':320,'height':800})
    phone.goto(f'http://127.0.0.1:{server.server_port}/{name}/')
    phone.wait_for_selector('#results[aria-busy="false"] .record')
    assert phone.input_value('#query')=='' and cfg['default_query'] in phone.inner_text('#selection')
    assert not phone.is_visible('#province')
    phone.fill('#query','Northwood Bedford')
    phone.wait_for_selector('#results[aria-busy="false"] .record')
    answer=phone.locator('#results .record .type').first
    assert answer.inner_text()=='Nursing Home'
    assert answer.bounding_box()['y']+answer.bounding_box()['height']<=800
    assert phone.evaluate('scrollY===0 && document.documentElement.scrollWidth<=innerWidth')
    phone.screenshot(path=str(shots/'bedford.png'))
    # The name and type come from the directory before contact details arrive.
    pending_chunks=[]
    phone.route('**/data/chunks/*',lambda route:pending_chunks.append(route))
    with phone.expect_request('**/data/chunks/*'):
     phone.locator('#results h3 a').first.click()
    assert phone.inner_text('#results .type')=='Nursing Home'
    assert phone.get_attribute('#results','aria-busy')=='true'
    for request in pending_chunks:request.continue_()
    phone.unroute('**/data/chunks/*')
    phone.wait_for_selector('#results[aria-busy="false"] .record')
    assert 'exact=1' in phone.url and phone.locator('#results .record').count()==1
    assert 'Northwood Bedford' in phone.inner_text('#results h3')
    phone.click('.record .facts summary')
    assert phone.is_visible('.record dl') and 'ns-care-NWBI' in phone.inner_text('.record dl')
    phone.click('#edit-search')
    phone.fill('#query','Halifax')
    phone.wait_for_selector('#results[aria-busy="false"] .record')
    assert 'exact=1' not in phone.url and phone.locator('#results .record').count()>1
    phone.close()
    # Outreach links lead from the dated guides to the same provincial scope.
    for code,scope in [('PE','public nursing homes'),('NB','licensed homes')]:
     guide=browser.new_page(viewport={'width':360,'height':800})
     guide.goto(f'http://127.0.0.1:{server.server_port}/{name}/communities/{code.lower()}/')
     assert guide.evaluate('document.documentElement.scrollWidth<=innerWidth')
     guide.get_by_role('link',name='Search these records').click()
     guide.wait_for_selector('#results[aria-busy="false"] .record')
     assert guide.input_value('#province')==code
     assert scope in guide.inner_text('#care-scope')
     assert guide.evaluate('document.documentElement.scrollWidth<=innerWidth')
     guide.close()
    # Hold the module or its index while a visitor replaces the example.
    early=browser.new_page(viewport={'width':360,'height':800})
    early.route('https://**/*',lambda route:route.abort())
    for asset,params,province in [('app.mjs*','',''),('data/search.json','',''),('data/search.json','?province=NS&query=old','NS')]:
     pending=[]
     pattern='**/'+asset
     early.route(pattern,lambda route:pending.append(route))
     with early.expect_request(pattern):
      early.goto(f'http://127.0.0.1:{server.server_port}/{name}/'+params,wait_until='commit')
     early.fill('#query','14407 McQueen Road')
     assert early.is_visible('#query')
     pending[0].continue_()
     early.unroute(pattern)
     early.wait_for_selector('#loading',state='hidden')
     early.wait_for_selector('#results[aria-busy="false"]')
     assert early.input_value('#query')=='14407 McQueen Road' and early.input_value('#province')==province
     if not province:
      assert 'Easter Seals McQueen Residence' in early.locator('#results').text_content()
     else:
      assert early.locator('#results .record').count()==0
    early.close()
    page.fill('#query','14407 McQueen Road')
    page.wait_for_selector('#results[aria-busy="false"] .record')
    assert page.input_value('#province')==''
    assert 'AB · Edmonton' in page.locator('#results .record').first.text_content()
    page.fill('#query','T5N 3L3')
    page.wait_for_selector('#results[aria-busy="false"] .record')
    assert 'McQueen Road' in page.inner_text('#results')
    page.select_option('#province','NS')
    page.fill('#query','Edmonton')
    page.wait_for_selector('#results[aria-busy="false"]')
    assert page.input_value('#province')=='NS'
    page.goto(f'http://127.0.0.1:{server.server_port}/{name}/')
    page.wait_for_selector('#results[aria-busy="false"] .record')
    page.get_by_role('button',name='Add to shortlist').first.click();page.click('#tools summary');page.get_by_role('button',name='Compare shortlist').click();assert page.locator('#comparison table').count()==1
    page.click('#shortlist');page.reload();page.wait_for_selector('#results[aria-busy="false"]')
    assert page.get_attribute('#shortlist','aria-pressed')=='true'
    assert page.locator('#results .record').count()==1
    assert page.inner_text('#result-count')=='1 matching care record'
    page.click('#toggle-filters')
    page.locator('#presets button').first.click();page.reload();page.wait_for_selector('#results[aria-busy="false"]');page.click('#toggle-filters');page.select_option('#province','ON')
    assert page.input_value('#query')==''
    assert 'Halifax' not in page.inner_text('#community')
    page.fill('#query','Manor');page.select_option('#province','MB')
    assert page.input_value('#query')=='Manor'
    page.locator('#query').fill('no-match-zzzzzzzzz');page.wait_for_selector('#results[aria-busy="false"]');assert '0 matching' in page.locator('#result-count').inner_text()
    page.locator('#presets button').first.click();page.wait_for_selector('#results[aria-busy="false"]');assert page.locator('#results .record').count()>0
    # A region spans named communities; its guide, browser result and export agree.
    guide=page.locator('a[href="communities/mb-region-winnipeg/"]')
    if guide.count():
     guide.click()
     page.get_by_role('link',name='Search these records').click()
     page.wait_for_selector('#results[aria-busy="false"]')
     assert page.locator('#region').input_value()=='Winnipeg'
     assert 'Winnipeg' in page.locator('#results .record').first.inner_text()
     expected=page.locator('#result-count').inner_text()
     page.reload()
     page.wait_for_selector('#results[aria-busy="false"]')
     assert page.locator('#result-count').inner_text()==expected
     assert page.locator('#query').input_value()==''
     page.click('#toggle-filters')
     page.locator('#province').select_option('ON')
     assert page.locator('#region').is_disabled()
     assert page.locator('#region').input_value()==''
     page.get_by_role('button',name='Winnipeg health region').click()
     page.wait_for_selector('#results[aria-busy="false"]')
     assert page.locator('#result-count').inner_text()==expected
    page.set_viewport_size({'width':320,'height':810})
    page.select_option('#province','NS')
    assert 'Licensed Retirement Home' not in page.inner_text('#kind')
    page.fill('#query','The Berkeley no-match-zzzz')
    page.locator('#care-scope .hint a').click()
    assert page.url.endswith('/care-types/#halifax')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.screenshot(path=str(shots/'care-types-mobile.png'))
    page.get_by_role('link',name='Explore licensed retirement homes in Ontario').click()
    page.wait_for_selector('#results[aria-busy="false"] .record')
    assert page.input_value('#province')=='ON'
    assert page.input_value('#kind')=='Licensed Retirement Home'
    assert 'Licensed Retirement Home' in page.locator('#results .record').first.inner_text()
    page.click('#toggle-filters')
    page.select_option('#province','NS')
    assert page.input_value('#kind')==''
    for province,example in [('AB','Edmonton care homes'),('SK','Regina special care homes'),('NL',"St. John's long-term care"),('QC','Montréal CHSLDs'),('NB','Moncton nursing homes'),('PE','Charlottetown public homes')]:
     page.get_by_role('button',name=example).click()
     page.wait_for_selector('#results[aria-busy="false"] .record')
     assert page.input_value('#province')==province
     assert page.input_value('#community')
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
     assert province+' ·' in page.locator('#results .record').first.inner_text()
    page.get_by_role('button',name='Victoria care records').click()
    page.wait_for_selector('#results[aria-busy="false"] .record')
    assert 'Seniors Advocate' in page.locator('#results .record').first.inner_text()
    page.select_option('#directory','bc-care')
    page.reload()
    page.wait_for_selector('#results[aria-busy="false"] .record')
    assert 'Historical 2022' in page.locator('#results .record').first.inner_text()
    page.set_viewport_size({'width':1280,'height':900})
    page.click('#tools summary')
    with page.expect_download():page.locator('#export').click()
    page.locator('#query').fill('<img src=x onerror=alert(1)>');assert page.locator('#results img').count()==0
    page.click('#toggle-filters')
    page.locator('#presets button').first.click();page.wait_for_selector('#results[aria-busy="false"]');page.screenshot(path=str(shots/'desktop.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844});page.locator('#comparison').evaluate('(e)=>e.hidden=true');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');page.screenshot(path=str(shots/'mobile.png'),full_page=True)
    page.set_viewport_size({'width':320,'height':800})
    page.goto(f'http://127.0.0.1:{server.server_port}/{name}/inspections/ns-care-hpsc/')
    latest=page.locator('.latest .primary')
    assert latest.get_attribute('href')==page.locator('.report-list a').first.get_attribute('href')
    assert latest.bounding_box()['y']+latest.bounding_box()['height']<=800
    paired = all(page.locator(f'.report-list a[href$="hillside-pines-home-special-care-society-october-2022{end}.pdf"]').count() for end in ('','_0'))
    assert ('same PDF' in page.locator('main').inner_text()) == paired
    page.locator('.report-years a').last.click()
    assert page.locator('.report-list section:target').count()==1
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.get_by_role('link',name='View this care home in the directory').click()
    page.wait_for_selector('#results[aria-busy="false"] .record')
    assert 'Hillside Pines' in page.locator('#results').inner_text()
    assert not errors,errors;browser.close()
   print('Passed browser search, shortlist, comparison, CSV, safe rendering and mobile checks')
  finally:server.shutdown()
if __name__=='__main__':main()
