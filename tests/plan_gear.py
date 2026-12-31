"""Plan tab: 3/4 day split, gear filtering, load steps for cable and machine lifts, bodyweight lifts.
Standalone web mode (no window.claude), history seeded straight into browser storage."""
import asyncio, json, datetime, pathlib
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
T = datetime.date.today()
d = lambda n: (T - datetime.timedelta(days=n)).isoformat()

def S(n, w, r, e=8): return [{"w": w, "r": r, "e": e, "done": True, "touched": True} for _ in range(n)]

def doc(date, session, sets, knee="clean"):
    return {"%s_%s" % (date, session): {"date": date, "session": session, "sets": sets, "checks": {}, "knee": knee, "notes": "",
            "status": "finished", "syncedSets": True, "syncedSession": True,
            "setsDone": sum(len(v) for v in sets.values()), "setsTotal": 0, "updatedAt": date + "T12:00:00Z"}}

INIT = """(() => { if (sessionStorage.getItem('__s')) return; sessionStorage.setItem('__s','1');
  const docs = %s; for (const k of Object.keys(docs)) localStorage.setItem('tl:' + k, JSON.stringify(docs[k]));
  const pr = %s; if (pr) localStorage.setItem('tl:prefs', JSON.stringify(pr)); })();"""

errs = []
async def new_page(b, docs=None, prefs=None, width=390):
    prefs = dict(prefs or {}); prefs.setdefault('moves', 99)   # most checks want the full list
    ctx = await b.new_context(viewport={'width': width, 'height': 844})
    page = await ctx.new_page()
    page.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
    page.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' and 'ERR_' not in m.text and 'fonts.g' not in m.text else None)
    await page.add_init_script(INIT % (json.dumps(docs or {}), json.dumps(prefs)))
    await page.goto((ROOT / "index.html").as_uri())
    await page.wait_for_selector('#app:not(.loading)')
    await page.wait_for_timeout(300)
    return page

async def names(page): return [t.strip() for t in await page.locator('#app .ex h3').all_inner_texts()]
async def segs(page): return [t.strip().title().replace('Full a','Full A').replace('Full b','Full B').replace('Full c','Full C') for t in await page.locator('#seg button').all_inner_texts()]
async def pressed(page): return (await page.locator('#seg button[aria-pressed="true"]').inner_text()).title().replace('Full a','Full A').replace('Full b','Full B').replace('Full c','Full C')
async def tab(page, n): await page.click('#tab-' + n); await page.wait_for_timeout(400)
async def seg(page, label): await page.locator('#seg button:text-is("%s")' % label).click(); await page.wait_for_timeout(500)
async def swap_names(page, i=0):
    await page.locator('#app .swapbtn').nth(i).click(); await page.wait_for_timeout(200)
    out = [t.strip() for t in await page.locator('#app .swap .opt b').all_inner_texts()]
    await page.locator('#app .swapbtn').nth(i).click(); await page.wait_for_timeout(100)
    return out
async def goals(page):
    out = {}
    for c in await page.locator('#app .ex').all():
        out[(await c.locator('h3').inner_text()).strip()] = ((await c.locator('.goal,.step').first.inner_text()).replace('\n', ' ') if await c.locator('.goal,.step').count() else '')
    return out

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()

        # 1. defaults: 4 days, home gear, Upper/Lower
        page = await new_page(b)
        print("default segs:", await segs(page), "| opened on:", await pressed(page))
        tabs = await page.locator('.tabs button').evaluate_all("els => els.map(e => [e.textContent, e.scrollWidth <= e.clientWidth + 1])")
        print("tabs fit:", tabs)
        await tab(page, 'plan')
        print("plan days pressed:", await page.locator('#view-plan .seg').first.locator('[aria-pressed="true"]').inner_text())
        print("home pressed:", await page.locator('#view-plan .seg').nth(2).locator('[aria-pressed="true"]').inner_text())
        print("fit line:", await page.locator('#view-plan .fine').first.inner_text())
        print("checked gear:", await page.locator('#view-plan .chk input:checked').count(), "of", await page.locator('#view-plan .chk input').count())
        await page.screenshot(path='/tmp/plan_home.png', full_page=True)
        await tab(page, 'train')
        upper = await names(page)
        print("upper (4 day):", upper)
        assert any('pulldown' in n.lower() or 'pull-up' in n.lower() for n in upper), "vertical pull compound missing"
        assert len(upper) == 9, len(upper)
        await seg(page, 'Lower')
        lower = await names(page)
        print("lower (4 day):", lower); assert len(lower) == 7, len(lower)

        # 2. switch to 3 days: rebuilds the untouched session as Full A
        await tab(page, 'plan')
        await page.click('#view-plan .seg >> nth=0 >> text=3 days'); await page.wait_for_timeout(200)
        await tab(page, 'train'); await page.wait_for_timeout(600)
        print("3-day segs:", await segs(page), "| opened on:", await pressed(page))
        assert await segs(page) == ['Full A', 'Full B', 'Full C']
        allnames = []
        for lab in ['Full A', 'Full B', 'Full C']:
            await seg(page, lab); n = await names(page); allnames += n
            print(lab, n); assert len(n) == 9 and len(set(n)) == 9, n
        await page.screenshot(path='/tmp/plan_full.png', full_page=False)

        # 3. gear: drop the cable stack and the leg press
        await tab(page, 'plan')
        await page.click('label[for="eq_cable"]'); await page.click('label[for="eq_legpress"]'); await page.wait_for_timeout(200)
        print("custom note:", await page.locator('#view-plan .muted').nth(2).inner_text())
        await tab(page, 'train'); await page.wait_for_timeout(600)
        got = []
        for lab in ['Full A', 'Full B', 'Full C']:
            await seg(page, lab); got += await names(page)
            for i in range(await page.locator('#app .swapbtn').count()):
                got += await swap_names(page, i)
        bad = [n for n in got if 'cable' in n.lower() or 'leg press' in n.lower() or 'pull-through' in n.lower() or 'kickback' in n.lower()]
        print("no cable or leg press lifts offered:", not bad, bad[:5])
        assert not bad

        # 4. gym profile unlocks barbell lifts in swap lists (squat slot of Full A)
        await seg(page, 'Full A')
        home_squats = await swap_names(page, 0)
        await tab(page, 'plan'); await page.click('#view-plan .seg >> nth=2 >> text=Gym'); await page.wait_for_timeout(200)
        print("gym db max:", await page.locator('#dbmax').input_value(), "| 60 lb:", await page.locator('#db60').is_checked())
        await tab(page, 'train'); await page.wait_for_timeout(600)
        await seg(page, 'Full A')
        gym_squats = await swap_names(page, 0)
        print("home squat swaps:", home_squats); print("gym squat swaps:", gym_squats)
        assert not any('Barbell' in n for n in home_squats) and any('Barbell back squat' in n for n in gym_squats)

        # 5. a session with a logged set is never rebuilt by a settings change
        await page.locator('#app .tick').first.click(); await page.wait_for_timeout(300)
        before = await names(page)
        await tab(page, 'plan'); await page.click('#view-plan .seg >> nth=2 >> text=Home'); await page.wait_for_timeout(200)
        await tab(page, 'train'); await page.wait_for_timeout(800)
        print("kept in-progress plan:", before == await names(page), "| ticked:", await page.locator('#app .set.done').count())
        assert before == await names(page)
        await page.context.close()

        # 6. rotation in the 3-day split follows what you did longest ago
        for hist, want in [({}, 'Full A'), (doc(d(2), 'fullA', {'l_goblet': S(4, 50, 8)}), 'Full B'),
                           ({**doc(d(3), 'fullA', {'l_goblet': S(4, 50, 8)}), **doc(d(1), 'fullB', {'l_rdl': S(3, 50, 8)})}, 'Full C'),
                           ({**doc(d(5), 'fullA', {'l_goblet': S(4, 50, 8)}), **doc(d(3), 'fullB', {'l_rdl': S(3, 50, 8)}), **doc(d(1), 'fullC', {'u_incline': S(4, 55, 8)})}, 'Full A')]:
            page = await new_page(b, hist, {"days": 3})
            got = await pressed(page); print("3-day next:", got, "(want %s)" % want); assert got == want
            await page.context.close()

        # 7. load steps: dumbbell ceiling, cable +5, leg press +10, bodyweight reps, Smith guess
        hist = {**doc(d(2), 'fullA', {
            'u_cable_row': S(3, 80, 10, 8), 'l_legpress': S(4, 160, 10, 8), 'u_pullup': S(4, None, 6, 8), 'l_rdl': S(3, 75, 8, 8),
            'u_latpd': S(4, 90, 10, 9), 'u_smith_incline': S(4, 90, 8, 8)})}
        page = await new_page(b, hist, {"days": 3})
        await seg(page, 'Full A')
        async def swap_to(name):
            n = await page.locator('#app .swapbtn').count()
            for i in range(n):
                await page.locator('#app .swapbtn').nth(i).click(); await page.wait_for_timeout(120)
                opt = page.locator('#app .swap .opt:has(b:text-is("%s"))' % name)
                if await opt.count():
                    await opt.first.click(); await page.wait_for_timeout(250)
                    card = page.locator('#app .ex:has(h3:text-is("%s"))' % name).first
                    g = await card.locator('.goal,.step').first.inner_text() if await card.locator('.goal,.step').count() else ''
                    unit = await card.locator('.set .band').first.inner_text() if await card.locator('.set .band').count() else '-'
                    return g.replace('\n', ' '), unit
                await page.locator('#app .swapbtn').nth(i).click(); await page.wait_for_timeout(80)
            return None, None
        exp = {'Seated cable row': 'Go up 85', 'Seated leg press': 'Go up 170', 'Pull-up': 'Bodyweight', 'Lat pulldown': 'Go up 95',
               'Smith incline press': 'Go up 95'}
        for nm, want in exp.items():
            g, unit = await swap_to(nm)
            print("goal", nm, "=>", g, "| col:", unit)
            assert g and want.lower() in g.lower(), (nm, g)
        out = await goals(page)
        print("RDL at heaviest dumbbell:", out.get('DB Romanian deadlift'))
        await page.context.close()

        # 7b. lifts per session: 5 by default, and the neglected priority muscles make the cut
        hist = {**doc(d(3), 'upper', {'u_incline': S(5, 55, 8), 'u_row': S(6, 55, 8), 'u_pulldown': S(6, None, 12)}),
                **doc(d(2), 'upper', {'u_incline': S(5, 55, 8), 'u_row': S(6, 55, 8), 'u_pulldown': S(6, None, 12)})}
        page = await new_page(b, hist, {"days": 4, "moves": 5})
        await seg(page, 'Upper')
        n5 = await names(page); print("5 lifts:", n5)
        assert len(n5) == 5, n5
        assert any('lateral' in n.lower() for n in n5) and any('rear delt' in n.lower() for n in n5), n5
        blocks = await page.locator('#app h2').all_inner_texts()
        shown = [t for t in blocks if t.lower().startswith('block')]
        print("blocks shown:", shown)
        assert len(shown) == 2 and not any('block c' in t.lower() for t in shown), "empty block should be hidden"
        await tab(page, 'plan')
        await page.click('#view-plan .seg >> nth=1 >> text=All'); await page.wait_for_timeout(200)
        await tab(page, 'train'); await page.wait_for_timeout(600)
        nall = await names(page); print("All:", len(nall)); assert len(nall) == 9
        await tab(page, 'plan')
        await page.click('#view-plan .seg >> nth=1 >> text=4'); await page.wait_for_timeout(200)
        await tab(page, 'train'); await page.wait_for_timeout(600)
        n4 = await names(page); print("4 lifts:", n4); assert len(n4) == 4
        await page.context.close()

        # 8. layout at 360 wide
        page = await new_page(b, {}, None, width=360)
        for t in ['train', 'recovery', 'progress', 'plan']:
            await tab(page, t)
            ov = await page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            print("overflow at 360 on", t, ":", ov); assert not ov
        tabs = await page.locator('.tabs button').evaluate_all("els => els.map(e => [e.textContent, e.scrollWidth <= e.clientWidth + 1])")
        print("tabs fit at 360:", tabs)
        await page.screenshot(path='/tmp/plan_360.png')
        await b.close()
    print("errors:", errs)
    assert not errs

asyncio.run(main())
