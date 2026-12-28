"""Heritage Quiz Show QA. Run from the repo root:  python tools/qa/qa.py [index.html]
Paths are relative: the file under test defaults to ./index.html; screenshots go to tools/qa/shots/ (git-ignored)."""
import asyncio, json, os, sys
from playwright.async_api import async_playwright
HERE=os.path.dirname(os.path.abspath(__file__))
F=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else "index.html")
URL="file://"+F; SH=os.path.join(HERE,"shots")+os.sep
os.makedirs(SH,exist_ok=True)
print("testing",F)
errs=[]
async def overflow(page,tag):
    o=await page.evaluate("()=>{const m=document.querySelector('#main');const ov=document.querySelector('#ov');return [m.scrollHeight-m.clientHeight, ov.classList.contains('show')&&ov.firstElementChild? (ov.firstElementChild.scrollHeight-ov.firstElementChild.clientHeight):0]}")
    if o[0]>2 or o[1]>2:
        print("  OVERFLOW",tag,o)
        if tag!="season": errs.append((tag,"overflow "+str(o)))
async def shot(page,name): await page.screenshot(path=SH+name)
async def play(page,ep,tier,picks,shots=None,bonus=("C","N"),player=None):
    shots=shots or {}
    await page.click("#home"); await page.wait_for_timeout(300)
    await page.click(f'.tile[data-ep="{ep}"]'); await page.wait_for_timeout(200)
    await page.click(f'.tile[data-t="{tier}"]'); await page.wait_for_timeout(300)
    if tier!="both":
        if "pick" in shots: await shot(page,shots["pick"])
        await overflow(page,f"{tier} pick")
        if player is not None:
            await page.click(f'.tile[data-p="{player}"]')
        else:
            await page.click(".tile.suggested")
        await page.wait_for_timeout(300)
    ptxt=await page.text_content(".pill")
    import re
    n=int(re.search(r"of (\d+)",ptxt).group(1))
    NQ={8:16,11:8,12:8,16:8,18:8,19:8}   # Playoffs (index 8) has 9 regular questions per tier; Wingin' (11) and Germ (12) have 8; older films have 5
    exp={"both":2*NQ.get(ep,5)}.get(tier,NQ.get(ep,5))
    ndots=0
    if n!=exp: print("  ERROR question count",ep,tier,n,"expected",exp)
    for i in range(n):
        k=picks[i%len(picks)]
        if i<2:
            turn=await page.text_content(".turn")
            npl=await page.locator("#score .pl").count()
            print("  turn:",tier,i,turn,"players-on-board:",npl)
            if tier!="both":
                if npl!=1: print("  ERROR expected 1 scoreboard player, got",npl)
                if "your turn" in (turn or "").lower(): print("  ERROR solo turn text still says 'your turn':",turn)
            else:
                if npl!=2: print("  ERROR expected 2 scoreboard players, got",npl)
        if ("q",i) in shots: await shot(page,shots[("q",i)])
        await overflow(page,f"{tier} q{i}")
        pill=await page.text_content(".pill")
        if pill and "Connect the dots" in pill:
            print("  dots pill:",tier,i,pill); ndots+=1
        await page.click(f'.ans[data-k="{k}"]')
        if ("lock",i) in shots: await page.wait_for_timeout(700); await shot(page,shots[("lock",i)])
        if ("mid",i) in shots:
            await page.wait_for_timeout(shots[("mid",i)][1]); await shot(page,shots[("mid",i)][0])
        await page.wait_for_selector("#ov.show #next",timeout=8000); await page.wait_for_timeout(300)
        await overflow(page,f"{tier} reveal{i}")
        if ("r",i) in shots: await page.wait_for_timeout(700); await shot(page,shots[("r",i)])
        await page.click("#next"); await page.wait_for_timeout(250)
    wd=2 if ep in (11,12,16,18,19) else 1   # connect-the-dots questions per tier: two in Wingin' and Germ, one elsewhere
    if ndots!=wd*(2 if tier=="both" else 1): print("  ERROR dots count",ep,tier,ndots,"expected",wd*(2 if tier=="both" else 1))
    await page.wait_for_timeout(900)
    if "bonus" in shots: await shot(page,shots["bonus"])
    await overflow(page,"bonus")
    await page.click(f'.ans[data-k="{bonus[0]}"]')
    if tier=="both":
        await page.wait_for_selector("#ready",timeout=5000)
        await page.click("#ready"); await page.wait_for_timeout(300)
        await page.click(f'.ans[data-k="{bonus[1]}"]')
    else:
        ready=await page.locator("#ready").count()
        if ready: print("  ERROR solo bonus showed pass-the-iPad #ready")
    await page.wait_for_selector("#ov.show #next",timeout=8000); await page.wait_for_timeout(400)
    await overflow(page,"bonus reveal")
    if "bonusrev" in shots: await shot(page,shots["bonusrev"])
    await page.click("#next"); await page.wait_for_timeout(400)
    if "talk" in shots: await shot(page,shots["talk"])
    await page.click("#fin"); await page.wait_for_timeout(1300)
    if "end" in shots: await shot(page,shots["end"])
    await page.wait_for_selector("#sheetcard",timeout=8000); await page.wait_for_timeout(500)
    await overflow(page,"scoresheet")
    if "sheet" in shots: await shot(page,shots["sheet"])
    info=await page.evaluate("""({ep, tier}) => {
      const S=JSON.parse(localStorage.getItem('heritageQuizShow.v1'));
      const card=document.querySelector('#sheetcard');
      const names=[...card.querySelectorAll('.sh-p .nm')].map(e=>e.textContent.trim());
      const scores=[...card.querySelectorAll('.sh-p .sc')].map(e=>e.textContent.replace(/\\s+/g,' ').trim());
      const meta=card.querySelector('.meta') ? card.querySelector('.meta').innerText : '';
      const last=S.history[S.history.length-1];
      return {result:S.results[String(ep)][tier], last,
              sheet:{names,scores,meta,players:names.length,board:document.querySelectorAll('#score .pl').length}};
    }""", {"ep":ep,"tier":tier})
    hist={k:info["last"].get(k) for k in ("names","scores","tier","solo")}
    print(" result",ep,tier,json.dumps(info["result"]), "sheet",json.dumps(info["sheet"]), "hist",json.dumps(hist))
    if set(picks)=={"C"} and bonus[0]=="C" and (tier!="both" or bonus[1]=="C"):
        sc=info["result"]["scores"]; want={8:1850,11:1100,12:1100,16:1100,18:1100,19:1100}.get(ep,750)   # (regular-dots)x100 + dots x150 + 200
        want_l=[want,want] if tier=="both" else [want]
        if sc!=want_l:
            print("  ERROR expected",want_l,"for perfect",tier,"ep",ep,"got",sc)
        else: print("  perfect-score check ok",ep,tier,want)
    if tier!="both":
        if info["sheet"]["players"]!=1 or info["sheet"]["board"]!=1:
            print("  ERROR solo scoresheet/board player count",info["sheet"])
        if len(info["result"]["names"])!=1 or len(info["result"]["scores"])!=1:
            print("  ERROR solo saved result should have one name/score",info["result"])
        other="Avram" if info["result"]["names"][0]=="Yohan" else "Yohan"
        if other in " ".join(info["sheet"]["names"]):
            print("  ERROR other player appeared on solo sheet",info["sheet"])
    else:
        if info["sheet"]["players"]!=2:
            print("  ERROR both scoresheet should have two players",info["sheet"])
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for vw,vh,tag,rm in ((1024,768,"land","no-preference"),(768,1024,"port","no-preference"),(1024,768,"rm","reduce")):
            ctx=await b.new_context(viewport={"width":vw,"height":vh},has_touch=True,reduced_motion=rm)
            page=await ctx.new_page()
            page.on("console",lambda m,tag=tag: m.type=="error" and errs.append((tag,m.text)))
            page.on("pageerror",lambda e,tag=tag: errs.append((tag,str(e))))
            await page.goto(URL); await page.wait_for_timeout(800)
            print(tag)
            if tag=="land": await shot(page,"01-title.png")
            await page.click("#go"); await page.wait_for_timeout(500)
            await overflow(page,f"{tag} episodes")
            if tag=="land":
                await shot(page,"02-episodes.png")
                n=await page.locator(".tiles.catalog .tile").count()
                pf=await page.locator(".tile.playoff").count()
                print("  tiles:",n,"playoff:",pf)
                if n!=20: print("  ERROR expected 20 tiles (19 films + Playoffs), got",n)
                geo=await page.evaluate("()=>[...document.querySelectorAll('.tiles.catalog .tile')].map(e=>{const r=e.getBoundingClientRect();return [e.dataset.ep,Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(r.height),e.classList.contains('playoff')]})")
                films=geo[:19]
                cols=sorted(set(g[1] for g in geo)); rows=sorted(set(g[2] for g in geo))
                if len(cols)!=4 or len(rows)!=5: print("  ERROR hub is not a 4x5 grid",cols,rows)
                if not geo[19][5] or geo[19][0]!="8": print("  ERROR last tile must be Playoffs (index 8)",geo[19])
                if [g[0] for g in films]!=[str(i) for i in range(20) if i!=8]: print("  ERROR film order",[g[0] for g in films])
                if abs(geo[19][3]-films[0][3])>2 or geo[19][1]!=cols[-1] or geo[19][2]!=rows[-1]: print("  ERROR playoffs tile is not the last grid cell",geo[19])
                if geo[19][2]+geo[19][4]>await page.evaluate("innerHeight"): print("  ERROR playoffs tile below viewport")
                bad=await page.evaluate("()=>[...document.querySelectorAll('.tiles.catalog .tile')].filter(e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1).map(e=>e.dataset.ep)")
                if bad: print("  ERROR tile content clipped",bad)
                if pf!=1: print("  ERROR expected 1 playoff tile, got",pf)
                await page.evaluate("()=>{const m=document.querySelector('#main');m.scrollTop=m.scrollHeight}")
                await page.wait_for_timeout(300)
                await shot(page,"new-tiles-menu.png")
                for ep,name in ((18,"silicon"),(19,"mission")):
                    await page.click(f'.tile[data-ep="{ep}"]'); await page.wait_for_timeout(300)
                    t=await page.text_content('.tile[data-t="young"] small')
                    print("  tier tile:",name,t)
                    if "8 questions (two 🧩)" not in t: print("  ERROR tier tile",name,t)
                    await shot(page,f"{name}-tier.png")
                    await page.click("#home"); await page.wait_for_timeout(300)
                await play(page,18,"young",["C"],{("q",0):"silicon-younger-q1.png",("q",4):"silicon-younger-dots.png","bonus":"silicon-bonus.png","talk":"silicon-talk.png","sheet":"silicon-younger-sheet.png"},bonus=("C","C"))
                await play(page,18,"old",["C"],{("q",0):"silicon-older-q1.png",("q",7):"silicon-older-q8.png"},bonus=("C","C"))
                await play(page,19,"young",["C"],{("q",0):"mission-younger-q1.png",("q",4):"mission-younger-dots.png","bonus":"mission-bonus.png","talk":"mission-talk.png","sheet":"mission-younger-sheet.png"},bonus=("C","C"))
                await play(page,19,"old",["C"],{("q",0):"mission-older-q1.png",("q",7):"mission-older-q8.png"},bonus=("C","C"))
                await play(page,8,"young",["C"],{("q",13):"playoffs-younger-q14.png",("q",14):"playoffs-younger-q15.png",("q",15):"playoffs-younger-q16.png","sheet":"playoffs-younger-sheet.png"},bonus=("C","C"))
                await play(page,8,"old",["C"],{("q",13):"playoffs-older-q14.png",("q",14):"playoffs-older-q15.png",("q",15):"playoffs-older-q16.png"},bonus=("C","C"))
                await play(page,3,"both",["C","C","W","C","N","C","L","C","C","C"],{"sheet":"both-sheet.png"})
                await play(page,16,"young",["C"],{("q",7):"box-younger-q8-edited.png"},bonus=("C","C"))
                await play(page,0,"old",["N","C","C","W","L"],{("q",4):"odeon-older-q5-edited.png"})
                await page.click("#season"); await page.wait_for_timeout(500); await overflow(page,"season"); await shot(page,"15-season-scoreboard.png")
            elif tag=="port":
                await play(page,18,"both",["C"],{("q",0):"p-silicon-question.png","sheet":"p-silicon-both-sheet.png"},bonus=("C","C"))
                await play(page,19,"old",["N"],{("q",0):"p-mission-question.png",("r",0):"p-mission-close.png"},bonus=("N","N"))
                await play(page,18,"old",["N"],bonus=("N","N"))
                await page.click("#home"); await page.wait_for_timeout(200)
                await page.click('.tile[data-ep="19"]'); await page.click('.tile[data-t="young"]'); await page.wait_for_timeout(300)
                await page.click(".tile.suggested"); await page.wait_for_timeout(300)
                await page.click('.ans[data-k="C"]'); await page.wait_for_selector("#ov.show #next"); await page.click("#next")
                await page.reload(); await page.wait_for_timeout(500); await page.click("#go"); await page.wait_for_timeout(300)
                print(" resume btn:", await page.text_content("#resume"))
            else:
                await play(page,19,"young",["N"],bonus=("N","N"))
                await play(page,18,"young",["N"],bonus=("N","N"))
                await play(page,19,"old",["N"],bonus=("N","N"))
                await play(page,18,"old",["N"],bonus=("N","N"))
                await play(page,8,"young",["N"],bonus=("N","N"))
                await play(page,8,"old",["N"],bonus=("N","N"))
            await ctx.close()
        await b.close()
    print("ERRORS:",errs)
asyncio.run(main())
