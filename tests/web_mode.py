"""Standalone web mode: no window.claude. Browser storage, Apps Script sync (mocked), import, backup."""
import asyncio, json, datetime, pathlib
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
T = datetime.date.today()
d = lambda n: (T - datetime.timedelta(days=n)).isoformat()
iso = lambda n: d(n) + "T13:00:00.000Z"
U, L = "Upper hypertrophy", "Lower strength"

def rows(date, label, name, sets):
    return [[date, label, name, str(i + 1), "" if w is None else str(w), str(r), str(e), iso(0)] for i, (w, r, e) in enumerate(sets)]

SETS = (rows(d(1), U, "Incline DB press", [(55, 8, 7), (55, 8, 8), (55, 8, 8), (55, 8, 8.5)])
      + rows(d(1), U, "Seated DB shoulder press", [(30, 8, 8), (30, 8, 7), (30, 8, 8)])
      + rows(d(1), U, "DB lateral raise", [(15, 12, 7), (15, 12, 6), (15, 12, 6), (15, 12, 6)])
      + rows(d(1), U, "DB hammer curl", [(30, 10, 8), (30, 10, 8), (30, 10, 9)])
      + rows(d(1), U, "Mystery lift", [(10, 10, 5)])
      + rows(d(3), L, "Goblet squat", [(55, 8, 6), (55, 8, 6), (65, 8, 7), (65, 8, 8)])
      + rows(d(3), L, "DB Romanian deadlift", [(55, 8, 8), (55, 8, 8), (55, 8, 8)]))
SESSIONS = [[d(1), U, "Clean", "14", "", iso(0)], [d(3), L, "Clean", "7", "felt good", iso(0)]]

async def main():
    posts, errs = [], []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True)
        page = await ctx.new_page()
        page.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
        page.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' and 'ERR_' not in m.text and 'fonts.g' not in m.text else None)
        mode = {"reply": None}

        async def handler(route):
            body = json.loads(route.request.post_data or "{}")
            posts.append(body)
            if mode["reply"]: out = mode["reply"]
            elif body.get("secret") != "s3cret": out = {"ok": False, "error": "auth"}
            elif body["action"] == "ping": out = {"ok": True, "sheet": "Workout Log"}
            elif body["action"] == "history": out = {"ok": True, "sets": SETS, "sessions": SESSIONS}
            else: out = {"ok": True, "done": ["sets", "session"]}
            await route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=json.dumps(out))
        await page.route("https://script.google.com/**", handler)

        await page.goto((ROOT / "index.html").as_uri())
        await page.wait_for_selector('#app:not(.loading)')
        print("no claude: note card:", await page.locator('.note').count(), "| status:", await page.inner_text('#status'))
        print("settings visible:", await page.locator('#settings summary').is_visible())
        await page.locator('#settings summary').click()
        await page.fill('#cfg-url', 'https://script.google.com/macros/s/TEST/exec')
        await page.fill('#cfg-secret', 'wrong')
        await page.click('#cfg-test'); await page.wait_for_timeout(300)
        print("bad secret:", await page.inner_text('#cfg-msg'))
        await page.fill('#cfg-secret', 's3cret')
        await page.click('#cfg-test'); await page.wait_for_timeout(300)
        print("good secret:", await page.inner_text('#cfg-msg'))
        await page.click('#cfg-import'); await page.wait_for_timeout(500)
        print("import:", await page.inner_text('#cfg-msg'))
        print("recent:", (await page.inner_text('#recent')).replace('\n', ' | '))
        await page.screenshot(path='/tmp/w_settings.png', full_page=False)

        await page.reload(); await page.wait_for_selector('#app:not(.loading)')
        print("after reload, lower pressed:", await page.get_attribute('#seg button:text-is("Lower")', 'aria-pressed'), "| plan:", (await page.inner_text('.plan')).split('\n')[0])
        for c in await page.evaluate("""()=>Array.from(document.querySelectorAll('.ex')).map(e=>e.querySelector('h3').textContent+' => '+((e.querySelector('.goal,.step')||{}).textContent||''))"""): print("  L", c)
        await page.click('#seg button:text-is("Upper")'); await page.wait_for_timeout(500)
        for c in await page.evaluate("""()=>Array.from(document.querySelectorAll('.ex')).map(e=>e.querySelector('h3').textContent+' => '+((e.querySelector('.goal,.step')||{}).textContent||''))"""): print("  U", c)

        # log + finish through the script
        first = page.locator('.ex').first
        await first.locator('.set').nth(0).locator('.tick').click()
        await page.locator('#notes').fill('=my note')
        await page.locator('.k-clean').click()
        await page.locator('#finish').click(); await page.wait_for_timeout(600)
        a = [x for x in posts if x.get("action") == "append"][-1]
        print("append key:", a["key"], "| rows:", len(a["rows"] or []), "| session row:", a["session"][:5], "| sync msg:", await page.inner_text('#sync'))
        print("finish hidden:", await page.locator('#finish').is_hidden())

        # failure then retry path on another date
        await page.fill('#date', d(2)); await page.locator('#date').dispatch_event('change'); await page.wait_for_timeout(500)
        await page.locator('.ex').first.locator('.set').nth(0).locator('.tick').click()
        await page.locator('.k-clean').click()
        mode["reply"] = {"ok": False, "error": "auth"}
        await page.locator('#finish').click(); await page.wait_for_timeout(500)
        print("auth failure msg:", await page.inner_text('#sync'), "| button:", await page.inner_text('#finish'))
        mode["reply"] = None
        await page.locator('#finish').click(); await page.wait_for_timeout(500)
        print("retry ok:", await page.inner_text('#sync'))

        # backup export + restore
        if not await page.locator('#cfg-export').is_visible(): await page.locator('#settings summary').click()
        async with page.expect_download() as dl:
            await page.click('#cfg-export')
        path = await (await dl.value).path()
        backup = json.loads(open(path).read())
        print("backup docs:", len(backup["docs"]), "| has secret:", "s3cret" in open(path).read())
        await page.evaluate("Object.keys(localStorage).filter(k=>/^tl:\\d{4}/.test(k)).forEach(k=>localStorage.removeItem(k))")
        await page.reload(); await page.wait_for_selector('#app:not(.loading)')
        print("after wipe, recent:", (await page.inner_text('#recent')).replace('\n', ' | ')[:60])
        await page.locator('#settings summary').click()
        await page.set_input_files('#cfg-file', path); await page.wait_for_timeout(500)
        print("restore:", await page.inner_text('#cfg-msg'))
        # setup link on a brand-new phone (fresh context, nothing saved)
        await ctx.grant_permissions(['clipboard-read','clipboard-write'])
        await page.locator('#cfg-link').click(); await page.wait_for_timeout(300)
        link = await page.evaluate("navigator.clipboard.readText()")
        print("setup link copied:", link.split('#')[0].endswith('index.html'), "| msg:", (await page.inner_text('#cfg-msg'))[:40])
        ctx2 = await b.new_context(viewport={'width': 390, 'height': 844})
        p2 = await ctx2.new_page(); errs2 = []
        p2.on('pageerror', lambda e: errs2.append(str(e)))
        await p2.route("https://script.google.com/**", handler)
        await p2.goto(link); await p2.wait_for_selector('#app:not(.loading)'); await p2.wait_for_timeout(600)
        print("new phone note:", await p2.inner_text('.note.ok'))
        print("new phone recent:", (await p2.inner_text('#recent')).replace('\n', ' | ')[:120])
        print("hash cleared:", await p2.evaluate("location.hash===''"), "| cfg saved:", await p2.evaluate("!!JSON.parse(localStorage.getItem('tl:cfg')).url"), "| page errors:", errs2)
        await p2.screenshot(path='/tmp/w_newphone.png')
        print("overflow x:", await page.evaluate('document.documentElement.scrollWidth>window.innerWidth'))
        print("errors:", errs)
        await b.close()
asyncio.run(main())
