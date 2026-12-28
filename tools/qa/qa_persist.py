"""Heritage Quiz Show persistence QA. Run from the repo root:
    python tools/qa/qa_persist.py [new.html] [previous.html]
new.html defaults to ./index.html; previous.html defaults to tools/qa/fixtures/previous.html
(the build that was live before Super Silicon Bros. and Mission: Falsifiable were added, 18 tiles).
Serves both from a temporary local web server so they share one origin and one localStorage."""
import asyncio, json, os, shutil, sys, tempfile, threading, http.server, socketserver
from playwright.async_api import async_playwright

PORT=0   # let the OS pick a free port
HERE=os.path.dirname(os.path.abspath(__file__))
NEW=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else "index.html")
OLD=os.path.abspath(sys.argv[2] if len(sys.argv)>2 else os.path.join(HERE,"fixtures","previous.html"))
DIR=tempfile.mkdtemp(prefix="hqs-persist-")
URL=None
errs=[]

def serve():
    os.makedirs(DIR, exist_ok=True)
    global URL
    for f in (OLD, NEW):
        if not os.path.isfile(f): sys.exit(f"missing file: {f}")
    print("previous:", OLD)
    print("new:     ", NEW)
    shutil.copy(OLD, f"{DIR}/old.html")
    shutil.copy(NEW, f"{DIR}/new.html")
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=DIR, **k)
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address=True
    httpd=socketserver.TCPServer(("127.0.0.1", PORT), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    URL=f"http://127.0.0.1:{httpd.server_address[1]}"
    return httpd

async def overflow(page, tag):
    o=await page.evaluate("()=>{const m=document.querySelector('#main');const ov=document.querySelector('#ov');return [m.scrollHeight-m.clientHeight, ov.classList.contains('show')&&ov.firstElementChild? (ov.firstElementChild.scrollHeight-ov.firstElementChild.clientHeight):0]}")
    if o[0]>2 or o[1]>2:
        print("  OVERFLOW", tag, o)
        if tag in ("backup screen","new episodes"): errs.append((tag, f"overflow {o}"))

async def play(page, ep, tier, picks, player=None, bonus="C", nq=None, stop_after=None):
    await page.click("#home"); await page.wait_for_timeout(250)
    await page.click(f'.tile[data-ep="{ep}"]'); await page.wait_for_timeout(200)
    await page.click(f'.tile[data-t="{tier}"]'); await page.wait_for_timeout(250)
    if tier!="both":
        if player is not None:
            await page.click(f'.tile[data-p="{player}"]')
        else:
            await page.click(".tile.suggested")
        await page.wait_for_timeout(250)
    n=nq or (10 if tier=="both" else 5)
    for i in range(n):
        if stop_after is not None and i==stop_after: return
        await page.click(f'.ans[data-k="{picks[i%len(picks)]}"]')
        await page.wait_for_selector("#ov.show #next", timeout=8000)
        await page.click("#next"); await page.wait_for_timeout(150)
    await page.wait_for_timeout(600)
    await page.click(f'.ans[data-k="{bonus}"]')
    if tier=="both":
        await page.wait_for_selector("#ready", timeout=5000)
        await page.click("#ready"); await page.wait_for_timeout(200)
        await page.click(f'.ans[data-k="{bonus}"]')
    await page.wait_for_selector("#ov.show #next", timeout=8000)
    await page.click("#next"); await page.wait_for_timeout(250)
    await page.click("#fin"); await page.wait_for_timeout(400)
    await page.wait_for_selector("#sheetcard", timeout=8000)
    await page.wait_for_timeout(300)

async def storage(page):
    return await page.evaluate("""() => {
      const raw=localStorage.getItem('heritageQuizShow.v1');
      const S=raw?JSON.parse(raw):null;
      return {raw, keys:Object.keys(localStorage), S};
    }""")

async def main():
    httpd=serve()
    async with async_playwright() as p:
        b=await p.chromium.launch( args=["--autoplay-policy=no-user-gesture-required"])
        ctx=await b.new_context(viewport={"width":1024,"height":768}, has_touch=True)
        page=await ctx.new_page()
        page.on("pageerror", lambda e: errs.append(("page", str(e))))
        page.on("dialog", lambda d: d.accept())

        # --- 1. play on the OLD build, then load the NEW build ---
        await page.goto(f"{URL}/old.html")
        await page.wait_for_timeout(600)
        old_keys=await page.evaluate("()=>Object.keys(localStorage)")
        print("old keys before play", old_keys)
        await page.click("#go"); await page.wait_for_timeout(400)
        # confirm old build has 5 episodes
        n_old=await page.locator(".tiles .tile").count()
        print("old episode tiles", n_old)
        if n_old!=18: errs.append(("old", f"expected 18 tiles, got {n_old}"))
        await play(page, 0, "young", ["C","C","C","C","C"], player=1)  # Yohan suggested is 1
        st1=await storage(page)
        if not st1["S"] or not st1["S"].get("history"):
            errs.append(("old", "no history saved after play"))
            print("FAIL no history on old build", st1)
        else:
            last=st1["S"]["history"][-1]
            print("old saved", json.dumps({k:st1["S"].get(k) if k!='history' and k!='results' and k!='game' else (len(st1['S'].get('history') or []), st1['S'].get('results')) for k in ('names','young','results','history')}, default=str)[:500])
            print("old last game", json.dumps({k:last.get(k) for k in ('ep','tier','names','scores','solo')}))
        # more v4 history: a film (Sweet Child, index 7) and the Playoffs Round (index 8), different players/modes
        await play(page, 7, "old", ["C","C","N","C","C"], player=0, bonus="C")
        await play(page, 8, "old", ["C","C","N","C","L"], player=0, bonus="N", nq=14)  # the previous live build: Playoffs has 8 questions per tier
        await play(page, 3, "both", ["C","N","C","W","C"], bonus="C")
        await page.click("#season"); await page.wait_for_timeout(300)
        old_rows=await page.eval_on_selector_all(".season tbody tr","rs=>rs.map(r=>[...r.querySelectorAll('td')].map(td=>td.innerText.replace(/\\s+/g,' ').trim()))")
        print("v4 season rows:"); [print("  ",r) for r in old_rows]
        st1=await storage(page)
        snapshot=st1["S"]
        print("v4 results keys",sorted(snapshot["results"].keys()),json.dumps(snapshot["results"]))

        await page.goto(f"{URL}/new.html")
        await page.wait_for_timeout(800)
        st2=await storage(page)
        if st2["S"] is None:
            errs.append(("persist", "new build has empty localStorage"))
        else:
            if "heritageQuizShow.v1" not in st2["keys"]:
                errs.append(("persist", f"stable key missing, keys={st2['keys']}"))
            h1=snapshot.get("history") or []
            h2=st2["S"].get("history") or []
            r1=snapshot.get("results") or {}
            r2=st2["S"].get("results") or {}
            print("new history len", len(h2), "old", len(h1))
            print("new results", json.dumps(r2))
            if len(h2)<len(h1):
                errs.append(("persist", f"history shrank {len(h1)} -> {len(h2)}"))
            if json.dumps(h1, sort_keys=True)!=json.dumps(h2, sort_keys=True):
                # allow extra fields but scores/ep must match
                if not h2 or h2[0].get("scores")!=h1[0].get("scores") or h2[0].get("ep")!=h1[0].get("ep"):
                    errs.append(("persist", f"history mismatch {h1} vs {h2}"))
            if json.dumps(r1, sort_keys=True)!=json.dumps(r2, sort_keys=True):
                errs.append(("persist", f"results mismatch {r1} vs {r2}"))
            if st2["S"].get("names")!=snapshot.get("names"):
                errs.append(("persist", f"names changed {snapshot.get('names')} -> {st2['S'].get('names')}"))

        await page.click("#go"); await page.wait_for_timeout(400)
        n_new=await page.locator(".tiles.catalog .tile, .tiles .tile").count()
        print("new episode tiles", n_new)
        if n_new!=20: errs.append(("new", f"expected 20 tiles, got {n_new}"))
        order=await page.eval_on_selector_all(".tiles.catalog .tile","ts=>ts.map(t=>t.dataset.ep)")
        print("tile data-ep order",order)
        if order!=[str(i) for i in range(20) if i!=8]+["8"]: errs.append(("new", f"unexpected tile order {order}"))
        titles=await page.locator(".tiles .tile b").all_text_contents()
        print("titles", titles)
        if not all(x in titles for x in ("Corn to Be Wild","Franks for the Memories","Sweet Child o' Time","Stop! In the Name of Trust","Knockin' on Heaven's Floor","Wingin' on a Prayer","Playoffs Round","Super Silicon Bros.","Mission: Falsifiable")):
            errs.append(("new", f"missing new titles {titles}"))
        pf=await page.locator(".tile.playoff").count()
        if pf!=1: errs.append(("new", f"expected 1 playoff tile, got {pf}"))
        await overflow(page, "new episodes")
        # season board should show the old score and two new blank rows
        await page.click("#seasonb"); await page.wait_for_timeout(400)
        await overflow(page, "season after persist")
        table=await page.inner_text(".season")
        print("season board:\n", table)
        new_rows=await page.eval_on_selector_all(".season tbody tr","rs=>rs.map(r=>[...r.querySelectorAll('td')].map(td=>td.innerText.replace(/\\s+/g,' ').trim()))")
        print("v5 season rows:"); [print("  ",r) for r in new_rows]
        newmap={r[0]:r for r in new_rows}
        for r in old_rows:
            if r[0].startswith("Season total"): continue
            if newmap.get(r[0])!=r: errs.append(("season", f"row changed or moved: {r} -> {newmap.get(r[0])}"))
        stop=[r for r in new_rows if "Stop! In the Name of Trust" in r[0]]
        if len(stop)!=1 or stop[0][1:]!=["–","–","–","not yet"]: errs.append(("season", f"Stop row should be blank: {stop}"))
        heav=[r for r in new_rows if "Knockin' on Heaven's Floor" in r[0]]
        if len(heav)!=1 or heav[0][1:]!=["–","–","–","not yet"]: errs.append(("season", f"Heaven's Floor row should be blank: {heav}"))
        wing=[r for r in new_rows if "Wingin' on a Prayer" in r[0]]
        if len(wing)!=1 or wing[0][1:]!=["–","–","–","not yet"]: errs.append(("season", f"Wingin' row should be blank: {wing}"))
        germ=[r for r in new_rows if "Another One Bites the Germ" in r[0]]
        if len(germ)!=1 or germ[0][1:]!=["–","–","–","not yet"]: errs.append(("season", f"Germ row should be blank: {germ}"))
        if new_rows[-2][0]!="🏆 Playoffs Round": errs.append(("season", f"Playoffs must be the last title row, got {new_rows[-2][0]}"))
        tot_old=[r for r in old_rows if r[0].startswith("Season total")][0]; tot_new=[r for r in new_rows if r[0].startswith("Season total")][0]
        if tot_old!=tot_new: errs.append(("season", f"season totals changed {tot_old} -> {tot_new}"))
        for nm in ("Super Silicon Bros.","Mission: Falsifiable"):
            rr=[r for r in new_rows if nm in r[0]]
            if len(rr)!=1 or rr[0][1:]!=["–","–","–","not yet"]: errs.append(("season", f"{nm} row should be blank: {rr}"))
        if len(new_rows)!=21: errs.append(("season", f"expected 20 title rows + total, got {len(new_rows)}"))
        if "Corn to Be Wild" not in table or "Sweet Child o' Time" not in table or "Playoffs Round" not in table or "Stop! In the Name of Trust" not in table:
            errs.append(("season", "new episodes missing from season board"))
        if "Welcome to the Odeon" not in table:
            errs.append(("season", "old episode missing from season board"))
        # Yohan should have a best score from the 5-correct + bonus game: 5*100 + maybe 200 if bonus C
        # we picked bonus C so 700
        if "Yohan" not in table and "YOHAN" not in table:
            errs.append(("season", "Yohan missing"))
        cells=await page.locator(".season td.num").all_text_contents()
        print("season nums", cells)
        joined=" ".join(cells)
        if "700" not in joined and "500" not in joined:
            # 5 correct = 500, bonus 200 = 700 if C
            errs.append(("season", f"expected saved score on board, nums={cells}"))

        # --- 2. export / import round trip ---
        await page.click("#backup"); await page.wait_for_timeout(400)
        await overflow(page, "backup screen")
        code=await page.input_value("#bak-code")
        print("backup code prefix", code[:20], "len", len(code))
        if not code.startswith("HQS1."):
            errs.append(("backup", f"bad code prefix {code[:30]}"))
        # clear storage and reload new.html
        await page.evaluate("()=>localStorage.clear()")
        await page.reload(); await page.wait_for_timeout(600)
        st3=await storage(page)
        if st3["S"] and (st3["S"].get("history") or st3["S"].get("results")):
            errs.append(("backup", "storage still populated after clear"))
        await page.click("#go"); await page.wait_for_timeout(300)
        await page.click("#backup"); await page.wait_for_timeout(300)
        await page.fill("#bak-in", code)
        await page.click("#bak-restore"); await page.wait_for_timeout(400)
        msg=await page.text_content("#bak-msg")
        print("restore msg", msg)
        if not msg or "restored" not in msg.lower():
            errs.append(("backup", f"unexpected restore msg {msg}"))
        st4=await storage(page)
        h4=(st4["S"] or {}).get("history") or []
        r4=(st4["S"] or {}).get("results") or {}
        print("restored history", len(h4), "results", json.dumps(r4))
        if len(h4)!=len(snapshot.get("history") or []):
            errs.append(("backup", f"restored history len {len(h4)} != {len(snapshot.get('history') or [])}"))
        if json.dumps(r4, sort_keys=True)!=json.dumps(snapshot.get("results") or {}, sort_keys=True):
            errs.append(("backup", f"restored results mismatch {r4}"))
        # also accept raw localStorage JSON import
        raw=json.dumps(snapshot)
        await page.evaluate("()=>localStorage.clear()")
        await page.reload(); await page.wait_for_timeout(500)
        await page.click("#go"); await page.wait_for_timeout(300)
        await page.click("#backup"); await page.wait_for_timeout(300)
        await page.fill("#bak-in", raw)
        await page.click("#bak-restore"); await page.wait_for_timeout(300)
        st5=await storage(page)
        h5=(st5["S"] or {}).get("history") or []
        if len(h5)!=len(snapshot.get("history") or []):
            errs.append(("backup", f"raw JSON import failed, history {len(h5)}"))
        else:
            print("raw JSON import ok")

        # --- 3. in-progress v4 games: a game on an unchanged episode resumes; a stale Playoffs game (8 -> 9 questions) is dropped, scores untouched ---
        for ep,tier,player,expect in ((7,"old",0,True),(8,"young",1,False)):
            await page.goto(f"{URL}/old.html"); await page.wait_for_timeout(500)
            await page.click("#go"); await page.wait_for_timeout(300)
            await play(page, ep, tier, ["C","C","C","C","C"], player=player, stop_after=2)
            mid=await storage(page)
            before=json.loads(json.dumps(mid["S"].get("results")))
            print(f"v4 mid-game ep{ep}:", bool(mid["S"].get("game")), "queue", len(mid["S"]["game"]["queue"]))
            await page.goto(f"{URL}/new.html"); await page.wait_for_timeout(600)
            await page.click("#go"); await page.wait_for_timeout(400)
            has=await page.locator("#resume").count()
            print(f"  v5 resume button present={bool(has)} (expected {expect})")
            if bool(has)!=expect: errs.append(("resume", f"ep{ep}: resume presence {bool(has)} != {expect}"))
            after=(await storage(page))["S"]
            if after["results"]!=before: errs.append(("resume", f"ep{ep}: results changed on load"))
            if expect:
                print("  ", await page.text_content("#resume"))
                await page.click("#resume"); await page.wait_for_timeout(400)
                for k in range(3):
                    await page.click('.ans[data-k="C"]'); await page.wait_for_selector("#ov.show #next", timeout=8000)
                    await page.click("#next"); await page.wait_for_timeout(200)
                await page.wait_for_timeout(500)
                await page.click('.ans[data-k="C"]'); await page.wait_for_selector("#ov.show #next", timeout=8000)
                await page.click("#next"); await page.wait_for_timeout(300)
                await page.click("#fin"); await page.wait_for_selector("#sheetcard", timeout=8000)
                R=(await storage(page))["S"]["results"]
                print("  resumed game finished:", json.dumps(R.get("7")))
                if R["7"]["old"]["scores"]!=[750]: errs.append(("resume", f"resumed Sweet Child perfect Older should be 750: {R['7']}"))
        R=(await storage(page))["S"]["results"]
        # fresh games on the new build: Heaven's Floor (index 10), Stop (index 9), Wingin' on a Prayer (index 11: 8 questions + two 🧩 per tier), Playoffs (index 8: 8 questions)
        await play(page, 10, "young", ["C"]*5, player=1, bonus="C", nq=5)
        await play(page, 8, "old", ["C"]*16, player=0, bonus="C", nq=16)
        await play(page, 18, "young", ["C"]*8, player=1, bonus="C", nq=8)
        await play(page, 18, "old", ["C"]*8, player=0, bonus="C", nq=8)
        await play(page, 19, "young", ["C"]*8, player=1, bonus="C", nq=8)
        await play(page, 19, "old", ["C"]*8, player=0, bonus="C", nq=8)
        await play(page, 19, "both", ["C"]*16, bonus="C", nq=16)
        fin=await storage(page); R2=fin["S"]["results"]
        print("final results:", json.dumps({k:{t:v["scores"] for t,v in R2[k].items()} for k in R2}))
        if R2["8"]["old"]["scores"]!=[1850]: errs.append(("new", f"Playoffs perfect should be 1850: {R2['8']}"))
        for k in ("18","19"):
            if R2[k]["young"]["scores"]!=[1100] or R2[k]["old"]["scores"]!=[1100]: errs.append(("new", f"{k} perfect solo should be 1100: {R2[k]}"))
        if R2["19"]["both"]["scores"]!=[1100,1100]: errs.append(("new", f"Mission both should be [1100,1100]: {R2['19']}"))
        if R2["10"]["young"]["scores"]!=[750]: errs.append(("v10", f"Heaven perfect should be 750: {R2['10']}"))
        for k in ("0","3","7"):
            if R2.get(k)!=R.get(k): errs.append(("v5", f"old episode {k} changed by new plays"))
        # --- a half-played Wingin' game (8 questions) resumes after a reload on the new build ---
        await play(page, 18, "old", ["C"]*8, player=0, stop_after=3)
        await page.reload(); await page.wait_for_timeout(500); await page.click("#go"); await page.wait_for_timeout(300)
        if not await page.locator("#resume").count(): errs.append(("resume", "half-played Wingin game did not resume"))
        else:
            rt=await page.text_content("#resume"); print("  new-build resume:", rt)
            if "question 4 of 8" not in rt: errs.append(("resume", f"Wingin resume text {rt}"))
        # a half-played Germ game (8 questions) resumes after a reload on the new build
        await play(page, 19, "young", ["C"]*8, player=1, stop_after=3)
        await page.reload(); await page.wait_for_timeout(500); await page.click("#go"); await page.wait_for_timeout(300)
        if not await page.locator("#resume").count(): errs.append(("resume", "half-played Germ game did not resume"))
        else:
            rt=await page.text_content("#resume"); print("  germ resume:", rt)
            if "question 4 of 8" not in rt: errs.append(("resume", f"Germ resume text {rt}"))
        # an old season of scores on a mixed set of episodes is untouched
        for k in ("0","3","7"):
            if (await storage(page))["S"]["results"].get(k)!=R.get(k): errs.append(("v11", f"episode {k} changed"))
        await page.click("#seasonb"); await page.wait_for_timeout(400)
        await overflow(page, "season after v5 plays")
        rows=await page.eval_on_selector_all(".season tbody tr","rs=>rs.map(r=>[...r.querySelectorAll('td')].map(td=>td.innerText.replace(/\\s+/g,' ').trim()))")
        print("final season rows:"); [print("  ",r) for r in rows]

        await b.close()
    httpd.shutdown()
    print("ERRORS:", errs)
    if errs:
        raise SystemExit(1)

asyncio.run(main())
