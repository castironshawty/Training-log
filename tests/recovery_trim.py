import asyncio, json, datetime
from playwright.async_api import async_playwright
T=datetime.date.today(); d=lambda n:(T-datetime.timedelta(days=n)).isoformat()
S=lambda n,w,r,e: [{"w":w,"r":r,"e":e,"done":True,"touched":True} for _ in range(n)]
store={"data/users/u_test/%s_upper"%d(1):{"date":d(1),"session":"upper","sets":{"u_incline":S(4,55,8,9),"u_fly":S(3,20,12,8)},"checks":{},"knee":"clean","notes":"","status":"finished","syncedSets":True,"syncedSession":True,"updatedAt":d(1)+"T12:00:00Z"}}
MOCK="""(()=>{const st=%s;window.__calls=[];const mk=(id,d)=>({id,exists:d!==undefined,data:()=>d});
const db={collection(p){return{doc(id){const path=p+'/'+id;return{get:async()=>mk(id,st[path]),set:async(d)=>{st[path]=d;}}},orderBy(){return{limit(){return{get:async()=>({docs:Object.keys(st).filter(k=>k.startsWith(p+'/')).map(k=>mk(k.split('/').pop(),st[k]))})}}}}}}};
window.claude={use:async n=>n==='user'?{id:async()=>'u_test'}:n==='db'?db:null};})();"""%json.dumps(store)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); page=await (await b.new_context(viewport={'width':390,'height':844})).new_page()
        await page.add_init_script(MOCK); await page.goto((__import__('pathlib').Path(__file__).resolve().parents[1]/'index.html').as_uri()); await page.wait_for_selector('#app:not(.loading)')
        print('opened on:', await page.get_attribute('#seg button:text-is("Lower")','aria-pressed'), 'lower pressed (recommend should be lower after hard upper yesterday)')
        await page.locator('#seg button:text-is("Upper")').click(); await page.wait_for_timeout(500)
        print(await page.inner_text('.plan'))
        for e in await page.locator('.ex').all():
            print(await e.locator('h3').inner_text(), '|', await e.locator('.set').count(), 'sets |', (await e.locator('.trim').inner_text()) if await e.locator('.trim').count() else '')
        await b.close()
asyncio.run(main())
