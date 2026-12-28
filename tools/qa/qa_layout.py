"""Heritage Quiz Show QA. Run from the repo root:  python tools/qa/qa_layout.py [index.html]
Paths are relative: the file under test defaults to ./index.html; screenshots go to tools/qa/shots/ (git-ignored)."""
import asyncio, json, sys, os
from playwright.async_api import async_playwright
HERE=os.path.dirname(os.path.abspath(__file__))
F=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else "index.html")
URL="file://"+F; SH=os.path.join(HERE,"shots")+os.sep
os.makedirs(SH,exist_ok=True)
NE=int(sys.argv[2]) if len(sys.argv)>2 else 20
PFX=sys.argv[3] if len(sys.argv)>3 else ""
res={str(i):{"young":{"scores":[1050],"names":["Yohan"],"solo":1,"when":1796187000000+i},"old":{"scores":[1100],"names":["Avram"],"solo":0,"when":1796187000000+i}} for i in range(NE)}
hist=[{"ep":i,"tier":"old","names":["Avram"],"scores":[1100],"solo":True,"when":1796187000000+i} for i in range(NE)]+[{"ep":i,"tier":"young","names":["Yohan"],"scores":[1050],"solo":True,"when":1796187000000+i} for i in range(NE)]
game={"ep":8,"tier":"old","queue":[{"set":"old","i":i,"p":0} for i in range(16)]+[{"set":"steel"}],"idx":2,"scores":[200,0],"turn":0,"done":False,"bonusPicks":[],"solo":0}
S={"names":["Avram","Yohan"],"young":1,"mute":False,"results":res,"history":hist,"game":game}
async def main():
    bad=0
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for vw,vh,tag in ((1024,768,"land"),(768,1024,"port"),(820,1180,"air"),(1180,820,"airl")):
            ctx=await b.new_context(viewport={"width":vw,"height":vh},has_touch=True)
            page=await ctx.new_page()
            await page.add_init_script("localStorage.setItem('heritageQuizShow.v1',%s)"%json.dumps(json.dumps(S)))
            await page.goto(URL); await page.wait_for_timeout(500)
            await page.click("#go"); await page.wait_for_timeout(500)
            r=await page.evaluate("""()=>{const m=document.querySelector('#main');const t=[...document.querySelectorAll('.tiles.catalog .tile')].map(e=>({ep:e.dataset.ep,clip:e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1,bottom:Math.round(e.getBoundingClientRect().bottom)}));
              const h=document.querySelector('#host').getBoundingClientRect();const link=document.querySelector('#backup').getBoundingClientRect();
              return {mainOver:m.scrollHeight-m.clientHeight,clipped:t.filter(x=>x.clip).map(x=>x.ep),n:t.length,hostTop:Math.round(h.top),linkBottom:Math.round(link.bottom),resume:!!document.querySelector('#resume'),vh:innerHeight}}""")
            print(tag,r)
            if r["mainOver"]>2 or r["clipped"] or r["n"]!=NE or not r["resume"]: bad+=1; print("  FAIL menu")
            g=await page.evaluate("()=>{const t=[...document.querySelectorAll('.tiles.catalog .tile')].map(e=>e.getBoundingClientRect());const c=[...new Set(t.map(x=>Math.round(x.left)))].sort((a,b)=>a-b);const r=[...new Set(t.map(x=>Math.round(x.top)))].sort((a,b)=>a-b);const p=t[t.length-1];return {cols:c.length,rows:r.length,last:Math.round(p.left)===c[c.length-1]&&Math.round(p.top)===r[r.length-1]&&Math.abs(p.width-t[0].width)<2}}")
            print(tag,"grid",g)
            if g!={"cols":4,"rows":5,"last":True}: bad+=1; print("  FAIL grid")
            await page.screenshot(path=SH+PFX+f"layout-{tag}-menu.png")
            await page.click("#seasonb"); await page.wait_for_timeout(500)
            r=await page.evaluate("""()=>{const m=document.querySelector('#main');const c=document.querySelector('.sheet-card').getBoundingClientRect();const rows=document.querySelectorAll('.season tbody tr').length;
              const btn=document.querySelector('#eps').getBoundingClientRect();return {mainOver:m.scrollHeight-m.clientHeight,rows,cardTop:Math.round(c.top),cardBottom:Math.round(c.bottom),btnBottom:Math.round(btn.bottom),vh:innerHeight}}""")
            print(tag,"season",r)
            if r["mainOver"]>2: print("  NOTE season scrolls", r["mainOver"])
            if r["rows"]!=NE+1: bad+=1; print("  FAIL season")
            await page.screenshot(path=SH+PFX+f"layout-{tag}-season.png")
            await ctx.close()
        await b.close()
    print("LAYOUT FAILS:",bad)
asyncio.run(main())
