"""Smoke test: start a league, play a full season and offseason, open every main
screen and a sample of player/team pages, and fail on any JS error or rescue screen.

Usage: python3 tests/smoke.py [seasons]
Needs: pip install playwright && playwright install chromium
"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = 'file://' + str(ROOT / 'index.html')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2

# Plays one season plus the offseason (handles the draft step).
SEASON = """async([N])=>{const G=__G,A=G.ACT;A.doNew();document.getElementById('tname').value='Test City Testers';A.newLeague();A.autofill();A.startSeason();
 for(let s=0;s<N;s++){A.simAll();for(let i=0;i<16;i++){A.tab('home');if(G.S.off&&G.S.off.step==='draft'&&!G.S.dr.done){const u=G.S.teams[0];if(u.roster.length>=15)A.doRelease(String(u.roster[u.roster.length-1]));A.dAuto()}
  const b=document.querySelector('[data-act=offNext]')||document.querySelector('[data-act=nextSeason]');if(!b)break;const ns=b.dataset.act==='nextSeason';if(ns&&G.S.teams[0].roster.length<13)A.autofill();b.click();if(ns)break}}
 for(let i=0;i<20;i++)A.play();
 let views=0,resc=0;const chk=()=>{views++;if(document.body.innerText.includes("Something didn't load"))resc++};
 for(const t of ['home','roster','league','rec','hist']){A.tab(t);chk();for(const b of [...document.querySelectorAll('main .seg [data-act], main .ptabs [data-act]')]){try{b.click();chk();
  for(const x of [...document.querySelectorAll('main [data-act=player], main [data-act=team], main [data-act=box]')].slice(0,12)){x.click();chk();A.close()}}catch(e){}}}
 G.S.teams.forEach(t=>{A.team(String(t.id));chk();A.close()});
 const ids=Object.keys(G.S.players);for(let i=0;i<150;i++){A.player(ids[Math.floor(Math.random()*ids.length)]);chk();A.close()}
 return{year:G.S.year,views,resc}}"""

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 412, 'height': 900}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: errs.append('console: ' + m.text[:200]) if m.type == 'error' and 'Failed to load' not in m.text and 'fonts.g' not in m.text else None)
    pg.goto(URL); pg.wait_for_timeout(300)
    r = pg.evaluate(SEASON, [N])
    print(json.dumps(r)); print('errors:', errs[:5]); b.close()
    sys.exit(1 if errs or r['resc'] else 0)
