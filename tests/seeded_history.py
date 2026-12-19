import asyncio, json, datetime
from playwright.async_api import async_playwright

T = datetime.date.today()
def d(n): return (T - datetime.timedelta(days=n)).isoformat()
def S(n, w, r, e=None, done=True): return [{"w":w,"r":r,"e":e,"done":done,"touched":True} for _ in range(n)]

store = {}
def put(date, session, sets, knee="clean", upd=None):
    store["data/users/u_test/%s_%s" % (date, session)] = {
        "date": date, "session": session, "sets": sets, "checks": {}, "knee": knee, "notes": "",
        "status": "finished", "syncedSets": True, "syncedSession": True,
        "setsDone": sum(len(v) for v in sets.values()), "setsTotal": 0, "updatedAt": (upd or date) + "T12:00:00Z"}

# upper 5 days ago
put(d(5), "upper", {
  "u_incline": S(4,55,8,8),
  "u_press":   S(2,40,8,8)+S(1,40,6,9),
  "u_fly":     S(2,20,12,8)+S(1,20,12,10),
  "u_row":     S(2,55,10,8),
  "u_rear":    S(3,15,15,8),
  "u_lateral": S(4,15,12,8),
  "u_hammer":  S(3,30,10,8),
  "u_wrist":   S(3,15,15,8),
})
# lower 12 days ago (layoff case) and 2 days ago with a flagged knee
put(d(12), "lower", {"l_goblet": S(4,50,8,8), "l_calf": S(3,25,12,8), "l_thrust": S(3,65,10,8)})
put(d(2), "lower", {"l_rdl": S(3,50,8,8), "l_bulg": S(3,35,8,8)}, knee="catching")
# legacy doc without plan, 20 days ago
put(d(20), "upper", {"u_incline": S(4,50,8,8), "u_lateral": S(4,15,12,8)})

MOCK = """
(() => {
  const store = %s;
  if (!localStorage.getItem('__mock')) localStorage.setItem('__mock', JSON.stringify(store));
  const st = JSON.parse(localStorage.getItem('__mock'));
  window.__calls = [];
  const mkSnap = (id, d) => ({id, exists: d !== undefined, data: () => d});
  const db = { collection(p){ return {
      doc(id){ const path=p+'/'+id; return {
        get: async()=>mkSnap(id, st[path]),
        set: async(d)=>{ st[path]=JSON.parse(JSON.stringify(d)); localStorage.setItem('__mock',JSON.stringify(st)); window.__calls.push(['set',path]); } };},
      orderBy(){ return {limit(){ return {get: async()=>({docs:Object.keys(st).filter(k=>k.startsWith(p+'/')).map(k=>mkSnap(k.split('/').pop(), st[k]))})};}}; } };}};
  window.__store = st;
  window.claude = { use: async (n) => {
    if (n==='user') return { id: async()=>'u_test' };
    if (n==='db') return db;
    if (n==='mcp') return { callTool: async (s,t,i)=>{ window.__calls.push(['mcp',s,t,i]); return {payload:{}}; } };
    return null; } };
})();
""" % json.dumps(store)

async def cards(page):
    return await page.evaluate("""() => Array.from(document.querySelectorAll('.ex')).map(e => ({
      id:e.dataset.card, name:e.querySelector('h3').textContent,
      goal:(e.querySelector('.goal,.step')||{}).textContent||'', note:(e.querySelector('.trim')||{}).textContent||'',
      sets:e.querySelectorAll('.set').length,
      w:(e.querySelector('.set input.w')||{}).value, r:(e.querySelector('.set input.r')||{}).value}))""")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2)
        page = await ctx.new_page(); errs=[]
        page.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
        page.on('console', lambda m: errs.append('console:'+m.text) if m.type=='error' and 'fonts.g' not in m.text and 'ERR_' not in m.text else None)
        await page.add_init_script(MOCK)
        await page.goto((__import__('pathlib').Path(__file__).resolve().parents[1]/'index.html').as_uri())
        await page.wait_for_selector('#app:not(.loading)')
        print('seg upper pressed:', await page.get_attribute('#seg button:text-is("Upper")','aria-pressed'), '| plan:', (await page.inner_text('.plan')).replace('\n',' | '))
        for c in await cards(page): print(' U', c['name'], c['sets'],'sets', c['w'],'x',c['r'],'|',c['goal'],'|',c['note'])
        await page.screenshot(path='/tmp/s_train_upper.png')
        await page.locator('#seg button:text-is("Lower")').click(); await page.wait_for_timeout(500)
        print('--- lower plan:', (await page.inner_text('.plan')).replace('\n',' | '))
        for c in await cards(page): print(' L', c['name'], c['sets'],'sets', c['w'],'x',c['r'],'|',c['goal'],'|',c['note'])
        await page.locator('#seg button:text-is("Upper")').click(); await page.wait_for_timeout(500)
        # swap first exercise
        first = page.locator('.ex').first
        before = await first.locator('h3').inner_text()
        await first.locator('.swapbtn').click()
        opts = await page.locator('.swap .opt b').all_inner_texts()
        print('swap options for', before, ':', opts)
        print('first opt sub:', await page.locator('.swap .opt small').first.inner_text())
        await page.screenshot(path='/tmp/s_swap.png')
        await page.locator('.swap .opt').first.click(); await page.wait_for_timeout(300)
        print('after swap first card:', await page.locator('.ex').first.locator('h3').inner_text(), '| sets:', await page.locator('.ex').first.locator('.set').count())
        # tick some sets on card 2 and 1
        for ci in (0,1):
            card = page.locator('.ex').nth(ci)
            await card.locator('.set').nth(0).locator('.tick').click()
            await card.locator('.set').nth(0).locator('input.e').fill('8')
        await page.wait_for_timeout(1000)
        sd = await page.evaluate('Object.keys(window.__store).filter(k=>k.includes("%s_upper"))' % d(0))
        print('saved doc:', sd)
        plan = await page.evaluate('JSON.stringify(window.__store["data/users/u_test/%s_upper"].plan.map(p=>p.id+":"+p.sets))' % d(0))
        print('saved plan:', plan)
        # swap blocked after ticking
        await page.locator('.ex').first.locator('.swapbtn').click(); await page.locator('.swap .opt').first.click()
        print('status after blocked swap:', await page.inner_text('#status'))
        # finish
        await page.locator('.k-clean').click(); await page.locator('#finish').click(); await page.wait_for_timeout(1200)
        calls = await page.evaluate('window.__calls.filter(c=>c[0]==="mcp")')
        print('mcp calls:', len(calls), '| sets rows:', json.dumps([r[2:7] for r in calls[0][3]['values']]) if calls else None)
        # recovery view
        await page.locator('#tab-recovery').click(); await page.wait_for_timeout(300)
        rows = await page.locator('.rrow').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")
        print('recovery rows:', *rows, sep='\n  ')
        print('suggested:', (await page.locator('#view-recovery .card').first.inner_text()).replace('\n',' | '))
        await page.screenshot(path='/tmp/s_recovery.png')
        # progress view
        await page.locator('#tab-progress').click(); await page.wait_for_timeout(300)
        print('lift options:', await page.locator('#liftsel option').all_inner_texts())
        print('chart svg:', await page.locator('svg.chart').count(), '| aria:', await page.locator('svg.chart').get_attribute('aria-label'))
        await page.locator('svg.chart').hover(position={'x':200,'y':100}); print('tip:', await page.locator('.tip').inner_text() if await page.locator('.tip').is_visible() else 'hidden')
        await page.select_option('#liftsel','u_incline'); await page.wait_for_timeout(200); await page.locator('svg.chart').hover(position={'x':250,'y':100}); await page.screenshot(path='/tmp/s_progress.png')
        await page.locator('.link').click(); await page.screenshot(path='/tmp/s_table.png'); print('table rows:', await page.locator('.tbl tbody tr').count())
        vb = await page.locator('.vrow').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")
        print('weekly:', *vb, sep='\n  ')
        # legacy doc via date picker
        await page.locator('#tab-train').click()
        await page.locator('#date').fill(d(20)); await page.locator('#date').dispatch_event('change'); await page.wait_for_timeout(600)
        print('legacy doc cards:', [c['name']+':'+c['w'] for c in await cards(page)])
        print('overflow x:', await page.evaluate('document.documentElement.scrollWidth>window.innerWidth'))
        print('errors:', errs)
        await b.close()
asyncio.run(main())
