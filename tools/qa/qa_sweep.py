"""Heritage Quiz Show QA. Run from the repo root:  python tools/qa/qa_sweep.py [index.html]
Paths are relative: the file under test defaults to ./index.html; screenshots go to tools/qa/shots/ (git-ignored)."""
import asyncio, os, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for vw,vh in ((1024,768),(768,1024)):
            page=await b.new_page(viewport={"width":vw,"height":vh})
            await page.goto("file://"+os.path.abspath(sys.argv[1] if len(sys.argv)>1 else "index.html")); await page.wait_for_timeout(400)
            r=await page.evaluate("""()=>{S.mute=true;const out=[];let n=0;const m=document.querySelector('#main');
              EPS.forEach((e,ep)=>{for(const t of ['young','old']){startGame(ep,t,0);const g=S.game;
                for(let i=0;i<g.queue.length;i++){g.idx=i;step();n++;const o=m.scrollHeight-m.clientHeight;if(o>2)out.push([ep,t,i+1,o]);}
                g.idx=g.queue.length-1;talkCard();const c=document.querySelector('#ov').firstElementChild;const o=c.scrollHeight-c.clientHeight;if(o>2)out.push([ep,'talk',o]);closeOv();}});
              return {n,out}}""")
            print(vw,vh,r)
        await b.close()
asyncio.run(main())
