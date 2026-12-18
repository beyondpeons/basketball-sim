"""Rebuild challenges test: starts each preset from the start screen, checks the team it
hands you, the rules (no trades), the Home card, the win/lose result and the completed list.
Each scenario shortens the deadline to 1-2 seasons so it stays quick.

Usage: python3 tests/challenges.py
Needs: pip install playwright && playwright install chromium
"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = 'file://' + str(ROOT / 'index.html')

# Plays one scenario and reports what happened. yrs shortens the challenge deadline.
RUN = """async([id,mode,yrs])=>{const G=__G,A=G.ACT,$=x=>document.getElementById(x);const out={id,mode,yrs,fails:[]};
 const fail=m=>out.fails.push(m);const text=()=>document.body.innerText;
 try{localStorage.removeItem('bag-chal-v1')}catch(e){}
 G.CHAL[id].yrs=yrs;const weak=G.CHAL[id].weak;
 A.doNew();$('tname').value='Test City Testers';$('lmode').value=mode;$('lchal').value=id;
 const codes=[...$('tpick').options].map(o=>o.value).filter(v=>v!=='own');$('tpick').value=weak?'own':codes[3];A.newLeague();
 let s=G.S;if(!s||!s.ch||s.ch.id!==id||s.ch.st!=='on')return {...out,fails:['challenge not started']};
 // 1. the team you get
 const ovrs=s.teams.map(t=>G.tOvr(t));out.ovr=ovrs[0];out.worse=ovrs.filter(x=>x<ovrs[0]).length;
 if(weak&&out.worse>=weak)fail('team is not among the '+weak+' worst ('+out.worse+' teams are worse)');
 if(s.teams.length!==30)fail('expected 30 teams');
 // 2. the card on Home
 A.tab('home');if(!text().includes('Challenge: '+G.CHAL[id].n))fail('no challenge card on Home in preseason');
 // 3. rules: no trades
 const blocked=()=>{$('toast').textContent='';A.trade();const m=$('toast').textContent;return /Trades are off/.test(m)};
 if(id==='notrade'){if(!blocked())fail('trade was not blocked');if(document.querySelector('[data-act=trade]'))fail('Trade button still shown')}
 else{if(blocked())fail('trade blocked when it should not be')}
 A.startSeason();A.tab('home');if(!text().includes('Challenge: '+G.CHAL[id].n))fail('no challenge card on Home during the season');
 for(let i=0;i<30;i++)A.play();
 if(id==='youth'&&!/top 8/.test(text()))fail('youth progress line missing');
 if(id==='cellar'&&!/in the (East|West)/.test(text()))fail('cellar standing line missing');
 // 4. play out season 1
 A.simAll();s=G.S;const c=s.ch,u=s.teams[0],h=u.hist[u.hist.length-1],A1=s.awards[1];
 out.rec=[u.w,u.l,h.res];out.st=c.st;out.log=c.log.map(x=>x.t);
 const champ=A1.ch===0,made=s.po.seeds.includes(0);
 const rot=u.roster.map(i=>s.players[i]).filter(Boolean).sort((a,b)=>(b.cs[1]||0)-(a.cs[1]||0)).slice(0,8);const old=rot.filter(p=>p.age>25).length;
 let want=id==='cellar'?made:id==='youth'?(u.w>=50&&old===0):champ;
 if(!want&&yrs>1){if(c.st!=='on')fail('challenge ended early');want=null}
 if(want===true&&c.st!=='won')fail('should be won, is '+c.st);
 if(want===false&&c.st!=='lost')fail('should be lost, is '+c.st);
 if(c.log.length!==1)fail('log should have 1 entry, has '+c.log.length);
 A.tab('home');const t1=text();
 if(c.st==='won'&&!t1.includes('Challenge complete'))fail('no success card in the recap');
 if(c.st==='lost'&&!t1.includes('Challenge failed'))fail('no failure card in the recap');
 if(c.st==='on'&&!t1.includes('Challenge: '))fail('card missing in the recap');
 const done=G.chDoneLoad();if(done.length!==(c.st==='won'?1:0))fail('completed list has '+done.length+' entries');
 if(c.st!=='on'&&(c.end!==1))fail('end season should be 1');
 // 5. offseason: trade rule while the challenge is still on, and lifted once it is over
 if(id==='notrade'){const on=G.S.ch.st==='on';
  for(let i=0;i<16;i++){A.tab('home');if(G.S.off&&G.S.off.step==='draft'&&!G.S.dr.done){const r=G.S.teams[0];if(r.roster.length>=15)A.doRelease(String(r.roster[r.roster.length-1]));A.dAuto()}
   if(document.querySelector('[data-act=nextSeason]'))break;const b=document.querySelector('[data-act=offNext]');if(!b)break;b.click()}
  if(!document.querySelector('[data-act=nextSeason]'))fail('never reached the roster moves step');
  const hasBtn=!!document.querySelector('[data-act=trade]');
  if(on&&hasBtn)fail('Trade button shown in the offseason while the challenge is on');if(!on&&!hasBtn)fail('Trade button missing after the challenge ended')}
 out.final=G.S.ch.st;return out}"""

# The win path (real runs above mostly end in a loss): finish one season, then feed chEval a winning and a losing result for each preset.
UNIT = """async()=>{const G=__G,A=G.ACT,$=x=>document.getElementById(x);const out={fails:[]};const fail=m=>out.fails.push(m);
 A.doNew();$('tname').value='Unit City Units';$('lmode').value='nba';$('lchal').value='';$('tpick').value=[...$('tpick').options][2].value;A.newLeague();A.startSeason();A.simAll();
 const s=G.S,u=s.teams[0],text=()=>document.body.innerText;
 const reset=(id,yrs)=>{G.CHAL[id].yrs=yrs;s.ch={id,st:'on',tm:'Unit City',log:[]};try{localStorage.removeItem('bag-chal-v1')}catch(e){}};
 const st=()=>s.ch.st;
 // title5 / notrade: a title wins at once, a miss only loses when time is up
 for(const id of ['title5','notrade']){reset(id,3);G.chEval(1,5);if(st()!=='on'||s.ch.log.length!==1)fail(id+': a miss in season 1 should keep it going');
  G.chEval(2,5);if(st()!=='on')fail(id+': still on in season 2');G.chEval(3,5);if(st()!=='lost'||s.ch.end!==3)fail(id+': should lose after season 3');if(G.chDoneLoad().length)fail(id+': a loss was saved as completed');
  reset(id,3);G.chEval(1,0);if(st()!=='won'||s.ch.end!==1)fail(id+': title should win');if(G.chDoneLoad().length!==1)fail(id+': win not saved')}
 // cellar: playoffs or not
 const seeds=s.po.seeds.slice();reset('cellar',1);s.po.seeds=seeds.filter(i=>i!==0);G.chEval(1,5);if(st()!=='lost')fail('cellar: missing the playoffs should lose');
 reset('cellar',1);s.po.seeds=seeds.filter(i=>i!==0).concat([0]);G.chEval(1,5);if(st()!=='won')fail('cellar: making the playoffs should win');s.po.seeds=seeds;
 // youth: 50 wins and a young rotation
 const ros=u.roster.map(i=>s.players[i]).filter(Boolean);const ages=ros.map(p=>p.age);const w0=u.w,l0=u.l;
 ros.forEach(p=>{p.age=22});u.w=55;u.l=27;reset('youth',2);G.chEval(1,5);if(st()!=='won')fail('youth: 55 wins and all 22 should win, got '+st()+' '+JSON.stringify(s.ch.log));
 u.w=49;u.l=33;reset('youth',2);G.chEval(1,5);if(st()!=='on')fail('youth: 49 wins should not win yet');
 u.w=55;u.l=27;G.chRot(u,true)[0].age=31;reset('youth',2);G.chEval(1,5);if(st()!=='on')fail('youth: a 31-year-old in the rotation should not win');
 ros.forEach((p,i)=>{p.age=ages[i]});u.w=w0;u.l=l0;
 // the recap and the start screen
 reset('title5',1);G.chEval(1,5);A.tab('home');if(!text().includes('Challenge failed'))fail('recap card missing after a loss');
 reset('title5',5);G.chEval(1,0);A.tab('home');if(!text().includes('Challenge complete'))fail('recap card missing after a win');
 A.doNew();if(!text().includes('Challenges completed'))fail('completed list not on the start screen');
 return out}"""

# Old saves (no challenge field) must keep loading.
MIG = """async()=>{const G=__G,A=G.ACT,$=x=>document.getElementById(x);A.doNew();$('tname').value='Old Save Olds';$('lmode').value='build';$('lchal').value='';A.newLeague();
 const s=G.S;delete s.ch;s.v=9;A.tab('home');await new Promise(r=>setTimeout(r,700));return {v:G.S.v}}"""
AFTER = """()=>({v:__G.S&&__G.S.v,ch:__G.S?__G.S.ch:'none',tradeBtn:true,home:document.body.innerText.length>50})"""

SCEN = [('title5', 'nba', 1), ('title5', 'fran', 1), ('notrade', 'nba', 2), ('notrade', 'fran', 1),
        ('youth', 'nba', 1), ('youth', 'fran', 1), ('cellar', 'nba', 1), ('cellar', 'fran', 1)]

bad = 0
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    for sc in SCEN:
        pg = b.new_page(viewport={'width': 412, 'height': 900})
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: errs.append('console: ' + m.text[:200]) if m.type == 'error' and 'Failed to load' not in m.text and 'fonts.g' not in m.text else None)
        pg.goto(URL); pg.wait_for_timeout(300)
        r = pg.evaluate(RUN, list(sc))
        ok = not r['fails']
        print(('OK   ' if ok else 'FAIL ') + '%-8s %-5s yrs=%d  team OVR %s (%s worse)  %s -> %s' % (sc[0], sc[1], sc[2], r.get('ovr'), r.get('worse'), r.get('rec'), r.get('final') or r.get('st')))
        for f in r['fails']: print('       - ' + f)
        bad += 0 if ok else 1
        pg.close()
    pg = b.new_page(viewport={'width': 412, 'height': 900})
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.goto(URL); pg.wait_for_timeout(300)
    r = pg.evaluate(UNIT); ok = not r['fails']
    print(('OK   ' if ok else 'FAIL ') + 'win and loss rules for every preset, recap cards, completed list')
    for f in r['fails']: print('       - ' + f)
    bad += 0 if ok else 1
    pg.close()
    # save migration: write a v9 save, reload, expect v10 with ch = null
    pg = b.new_page(viewport={'width': 412, 'height': 900})
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.goto(URL); pg.wait_for_timeout(300); pg.evaluate(MIG); pg.reload(); pg.wait_for_timeout(800)
    a = pg.evaluate(AFTER)
    ok = a['v'] == 10 and a['ch'] is None and a['home']
    print(('OK   ' if ok else 'FAIL ') + 'old v9 save loads and upgrades: ' + json.dumps(a)); bad += 0 if ok else 1
    b.close()
print('errors:', errs[:5])
sys.exit(1 if bad or errs else 0)
