"""73-9 challenge test: data checks, a full click-through (spin, sign five, result, reload),
and the difficulty targets. Usage: python3 tests/wheel.py [builds] [games]
Needs: pip install playwright && playwright install chromium
"""
import json, pathlib, re, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = 'file://' + str(ROOT / 'index.html')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 60      # random builds per strategy
GM = int(sys.argv[2]) if len(sys.argv) > 2 else 100    # games vs the Warriors per build

TEAMS = 'ATL BOS BKN CHA CHI CLE DAL DEN DET GSW HOU IND LAC LAL MEM MIA MIL MIN NOP NYK OKC ORL PHI PHX POR SAC SAS TOR UTA WAS'.split()

DATA = """()=>{const W=__G.w73;const out={bad:[],n:0,minc:99,noMin:0,rk:0,tot:0,maxPrice:0,minPrice:99};
 for(const t of %s)for(let y=1990;y<=2025;y++){const L=W.wRoster(t,y);out.n++;out.minc=Math.min(out.minc,L.length);if(L.length<6)out.bad.push('few '+t+y);
  if(!L.some(p=>p.price<=2))out.noMin++;
  L.forEach(p=>{out.tot++;if(p.rk)out.rk++;out.minPrice=Math.min(out.minPrice,p.price);out.maxPrice=Math.max(out.maxPrice,p.price);
   if(!['PG','SG','SF','PF','C'].includes(p.pos)||!(p.h>=60&&p.h<=92)||!p.r.every(v=>v>=10&&v<=99)||!(p.o>=40&&p.o<=99)||!isFinite(p.price)||!(p.line.pts>0))out.bad.push('data '+t+y+' '+p.n)})}
 const g=W.wWarriors();out.gsw=g.map(p=>p.n);out.legends=W.wLegends().length;
 // the Warriors' own season should sit near 73 wins
 out.gswW=[1,2,3,4].map(k=>W.wSeason(g.map(x=>({...x})),k*91));
 return out}""" % json.dumps(TEAMS)

# Depth: more real players per spin, award badges on cards, nobody twice in a roster, only franchises that existed.
DEPTH = """()=>{const W=__G.w73,T=%s;const out={dup:[],tags:{},maxTags:0,fake:[],spin:{}};
 for(const t of T)for(let y=1990;y<=2025;y++){const L=W.wRoster(t,y);const s=new Set();L.forEach(p=>{if(s.has(p.n))out.dup.push(t+y+' '+p.n);s.add(p.n);out.maxTags=Math.max(out.maxTags,p.tags.length)})}
 const tg=(t,y,n)=>{const p=W.wRoster(t,y).find(x=>x.n===n);return p?p.tags.join('/'):'missing'};
 out.tags={jordan95:tg('CHI',1995,'Michael Jordan'),pippen95:tg('CHI',1995,'Scottie Pippen'),hakeem93:tg('HOU',1993,'Hakeem Olajuwon'),shaq99:tg('LAL',1999,"Shaquille O'Neal"),malone95:tg('UTA',1995,'Karl Malone'),mutombo97:tg('ATL',1997,'Dikembe Mutombo'),howard95:tg('WAS',1995,'Juwan Howard'),curry15:tg('GSW',2015,'Stephen Curry')};
 const Wt=W.wWeights();out.n=Wt.length;
 Wt.forEach(([t,y])=>{if(((t==='TOR'||t==='MEM')&&y<1995)||(t==='NOP'&&y<2002)||(t==='CHA'&&(y===2002||y===2003)))out.fake.push(t+y)});
 for(const y of [1990,1991,1992,1993,1994,1995,1996,1997,1998,1999,2000,2001,2002,2003,2004]){let s=0,w=0;Wt.filter(x=>x[1]===y).forEach(([t,yy,wt])=>{s+=wt*W.wRoster(t,yy).filter(p=>!p.fill).length;w+=wt});out.spin[y]=s/w}
 return out}""" % json.dumps(TEAMS)

# Best-squad search must match brute force; fit notes and share text must say the right things.
EXTRAS = """()=>{const W=__G.w73,POS=['PG','SG','SF','PF','C'];const out={trials:0,bad:[],ms:0};
 const perms=[];(function pm(a,k){if(k===a.length){perms.push(a.slice());return}for(let i=k;i<a.length;i++){[a[k],a[i]]=[a[i],a[k]];pm(a,k+1);[a[k],a[i]]=[a[i],a[k]]}})([0,1,2,3,4],0);
 for(let t=0;t<15;t++){const seen=[],pools=[];for(let k=0;k<5;k++){const ts=W.wPickTS(seen);seen.push(ts[0]+ts[1]);pools.push(W.wRoster(ts[0],ts[1]).slice(0,5))}
  const budget=[100,90,80,60,45][t%5];const t0=performance.now();const sol=W.wBestPick(pools,budget);out.ms+=performance.now()-t0;out.trials++;
  const F=pools.map(L=>L.map(p=>POS.map(q=>W.wFitO(p,q))));let best=-1;
  const rec=(k,pk,cost)=>{if(cost>budget+1e-9)return;if(k===5){if(new Set(pk.map((j,i)=>pools[i][j].n)).size<5)return;for(const pr of perms){let s=0;for(let i=0;i<5;i++)s+=F[i][pk[i]][pr[i]];if(s>best)best=s}return}
   for(let j=0;j<pools[k].length;j++){pk.push(j);rec(k+1,pk,cost+pools[k][j].price);pk.pop()}};rec(0,[],0);
  if(!sol){if(best>=0)out.bad.push('no squad found but one exists');continue}
  const cost=sol.pick.reduce((s,o)=>s+o.p.price,0);
  if(sol.sum!==best)out.bad.push('sum '+sol.sum+' vs brute force '+best);if(cost>budget+1e-9)out.bad.push('over budget');
  if(new Set(sol.pick.map(o=>o.p.n)).size<5)out.bad.push('duplicate player');if(new Set(sol.pick.map(o=>o.s)).size<5)out.bad.push('slot used twice')}
 // fit notes: a center at point guard is flagged, a normal lineup is not
 const L=W.wRoster('LAL',2000),sh=L.find(p=>p.n==="Shaquille O'Neal");const mkR=(m)=>({slots:m,bank:0,respun:0});
 const sl=p=>({id:p.id,n:p.n,pos:p.pos,h:p.h,age:p.age,y:p.y,tm:p.tm,r:p.r,o:p.o,price:p.price});
 const five=POS.map(q=>L.find(p=>p.pos===q&&p.n!==sh.n)||L[0]);
 const R1=mkR({PG:sl(sh),SG:sl(five[1]),SF:sl(five[2]),PF:sl(five[3]),C:sl(five[4])});const n1=W.wFitNotes(R1);
 out.notes=n1;out.flag=n1.some(t=>/out of position at PG/.test(t)&&t.includes("O'Neal"));
 return out}"""

# Auto-slotting: a player goes to his own position; if that is taken, to the open slot where he plays best.
AUTO = """()=>{const W=__G.w73,POS=['PG','SG','SF','PF','C'];const out={bad:[]};
 const R={slots:{PG:null,SG:null,SF:null,PF:null,C:null},bank:100};
 for(const [t,y] of [['LAL',2000],['CHI',1996],['HOU',2018],['BOS',2008],['DEN',2023]]){
  for(const p of W.wRoster(t,y)){if(W.wAutoSlot(R,p)!==p.pos)out.bad.push('own '+p.n+' '+p.pos+' -> '+W.wAutoSlot(R,p))}}
 // with his own slot taken he goes to the open slot with the best fitted rating
 const L=W.wRoster('LAL',2000),sh=L.find(p=>p.n==="Shaquille O'Neal");
 R.slots.C={n:'x'};const q=W.wAutoSlot(R,sh);out.taken=q;
 out.bestOf=POS.filter(x=>x!=='C').every(x=>W.wFitO(sh,q)>=W.wFitO(sh,x));
 POS.forEach(x=>R.slots[x]={n:x});out.full=W.wAutoSlot(R,sh);
 return out}"""

# Daily board: same spins for the same date whatever you do, different on another date, and the best result of the day is kept.
DAILY = """async()=>{const G=__G,A=G.ACT,K='bag-7390-v1',POS=['PG','SG','SF','PF','C'];window.__SYNC=true;const run=()=>JSON.parse(localStorage.getItem(K)).run;const out={};
 const seq=day=>{window.__W_DAY=day;A.w73open();A.w73daily();const s=[run().cur.join('')];for(let i=0;i<5;i++){A.w73respin();s.push(run().cur.join(''))}return s};
 const a=seq('2026-03-14'),b=seq('2026-03-14'),c=seq('2026-03-15');
 out.same=JSON.stringify(a)===JSON.stringify(b);out.diff=JSON.stringify(a)!==JSON.stringify(c);out.uniq=new Set(a).size===a.length;
 const full=async day=>{window.__W_DAY=day;A.w73open();A.w73daily();for(let k=0;k<5;k++){const R=run();const L=G.w73.wRoster(R.cur[0],R.cur[1]).slice().sort((x,y)=>x.price-y.price);const q=POS.find(x=>!R.slots[x]);const have=Object.values(R.slots).filter(Boolean).map(x=>x.n);const p=L.find(x=>!have.includes(x.n));A.w73sign(q+'~'+p.id);if(k<4)A.w73spin()}
  await new Promise(r=>setTimeout(r,1500));return JSON.parse(localStorage.getItem(K))};
 await full('2026-03-16');const d=await full('2026-03-16');const h=d.hist.filter(x=>x.day==='2026-03-16');
 out.runs=h.length;out.best=d.daily['2026-03-16']&&d.daily['2026-03-16'].pct;out.max=Math.max(...h.map(x=>x.pct));out.share=G.w73.wShareText(null,d.run).split('\\n')[0];
 return out}"""

STRAT = """(o)=>{const G=__G,W=G.w73;const POS=['PG','SG','SF','PF','C'];
 const perms=[];(function pm(a,k){if(k===a.length){perms.push(a.slice());return}for(let i=k;i<a.length;i++){[a[k],a[i]]=[a[i],a[k]];pm(a,k+1);[a[k],a[i]]=[a[i],a[k]]}})([0,1,2,3,4],0);
 const fo=p=>p.fo||(p.fo=POS.map(s=>W.wFitO(p,s)));
 const assign=five=>{let b=null,bs=-1;const F=five.map(fo);for(const pr of perms){let s=0;for(let i=0;i<5;i++)s+=F[i][pr[i]];if(s>bs){bs=s;b=pr}}return b};
 const mkTeam=five=>{const a=assign(five);return five.map((p,i)=>({...p,slot:POS[a[i]],r:W.wFit(p,POS[a[i]])}))};
 const avgO=five=>{const a=assign(five);return five.reduce((s,p,i)=>s+fo(p)[a[i]],0)/5};
 const dup=(five,p)=>five.some(q=>q.n===p.n);
 const strat={
  random:(aff)=>aff[Math.floor(Math.random()*aff.length)],
  typical:(aff)=>aff.slice().sort((a,b)=>(b.o-.45*b.price)-(a.o-.45*a.price))[0],
  spend:(aff,k,bank)=>{const per=bank/(5-k);const c=aff.filter(p=>p.price<=per*1.6+1);return (c.length?c:aff).sort((a,b)=>b.o-a.o)[0]},
  value:(aff,k,bank)=>{const per=bank/(5-k);return aff.slice().sort((a,b)=>(b.o-.9*Math.max(0,b.price-per*.55))-(a.o-.9*Math.max(0,a.price-per*.55)))[0]}};
 const out={};
 for(const name of Object.keys(strat)){const res=[];for(let t=0;t<o.n;t++){let bank=100;const five=[],seen=[];
  for(let k=0;k<5;k++){const ts=W.wPickTS(seen);seen.push(ts[0]+ts[1]);const L=W.wRoster(ts[0],ts[1]);const aff=L.filter(p=>!dup(five,p)&&p.price<=bank-2*(4-k));const p=strat[name](aff,k,bank);five.push(p);bank-=p.price}
  res.push(W.wSim(mkTeam(five),o.g).pct)}out[name]=res}
 // best squad the five spins allowed (no re-spins), found with hindsight
 const hs=[];for(let t=0;t<o.n;t++){const seen=[],rost=[];for(let k=0;k<5;k++){const ts=W.wPickTS(seen);seen.push(ts[0]+ts[1]);rost.push(W.wRoster(ts[0],ts[1]))}
  const C=rost.map(L=>L.slice().sort((a,b)=>b.o-a.o).slice(0,6));let best=null,bv=-1;
  const rec=(k,pick,cost)=>{if(cost>100.0001)return;if(k===5){const v=avgO(pick);if(v>bv){bv=v;best=pick.slice()}return}for(const p of C[k]){if(dup(pick,p))continue;pick.push(p);rec(k+1,pick,cost+p.price);pick.pop()}};
  rec(0,[],0);hs.push(W.wSim(mkTeam(best),o.g).pct)}
 out.hindsight=hs;return out}"""

def stats(v):
    s = sorted(v); n = len(s)
    return dict(mean=sum(s) / n * 100, p90=s[int(n * .9)] * 100, over65=sum(x >= .65 for x in s) / n)

fails = []
def check(ok, msg):
    print(('  OK   ' if ok else '  FAIL ') + msg)
    if not ok: fails.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 412, 'height': 900}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
    pg.on('console', lambda m: errs.append('console: ' + m.text[:200]) if m.type == 'error' and 'Failed to load' not in m.text and 'fonts.g' not in m.text else None)
    pg.goto(URL); pg.wait_for_timeout(300)

    print('DATA')
    d = pg.evaluate(DATA)
    check(d['legends'] >= 200, f"{d['legends']} legends have team-season stints")
    check(d['n'] == 1080 and d['minc'] >= 6 and not d['bad'], f"all {d['n']} team-seasons offer at least 6 players, fewest {d['minc']} {d['bad'][:3]}")
    check(d['noMin'] == 0, 'every spin has a minimum-salary option')
    check(d['minPrice'] >= 1.5 and d['maxPrice'] <= 50, f"prices run ${d['minPrice']}M to ${d['maxPrice']}M")
    check(.04 <= d['rk'] / d['tot'] <= .2, f"{d['rk'] / d['tot'] * 100:.0f}% of cards are rookie deals")
    check(d['gsw'] == ['Stephen Curry', 'Klay Thompson', 'Andre Iguodala', 'Harrison Barnes', 'Draymond Green'], 'Warriors start Curry, Thompson, Iguodala, Barnes, Green')
    gm = sum(d['gswW']) / len(d['gswW'])
    check(68 <= gm <= 80, f"Warriors win about {gm:.0f} of 82 against generated opponents {d['gswW']}")

    dp = pg.evaluate(DEPTH)
    check(not dp['dup'] and dp['maxTags'] <= 3, f"nobody appears twice in a roster and a card shows at most 3 badges {dp['dup'][:3]}")
    check(not dp['fake'] and dp['n'] == 1056, f"the wheel only lands on franchises that existed ({dp['n']} team-seasons) {dp['fake'][:3]}")
    check(all(dp['spin'][str(y)] >= 5 for y in [1990, 1991] + list(range(1992, 2005))), f"a 1990-2004 spin offers {min(dp['spin'].values()):.1f}+ real players on average {dict((k, round(v, 1)) for k, v in dp['spin'].items())}")
    tg = dp['tags']
    check(tg['jordan95'] == 'MVP/Finals MVP/Scoring champ' and tg['hakeem93'] == 'MVP/Finals MVP/DPOY' and tg['shaq99'].startswith('MVP/Finals MVP'), f"award badges show on old seasons {tg['jordan95']} | {tg['hakeem93']}")
    check(tg['pippen95'] == 'All-NBA 1st' and tg['malone95'] == 'All-NBA 1st' and tg['howard95'] == 'All-NBA 3rd' and tg['mutombo97'] == 'DPOY/All-NBA 3rd' and tg['curry15'].startswith('MVP'), f"All-NBA team and DPOY badges {tg['pippen95']} | {tg['howard95']} | {tg['mutombo97']}")

    au = pg.evaluate(AUTO)
    check(not au['bad'] and au['taken'] != 'C' and au['bestOf'] and au['full'] is None, f"a signing goes to his own position, else the best open slot ({au['taken']} for a center) {au['bad'][:3]}")

    rl = pg.evaluate("()=>{const h=__G.w73.wReelHTML([['LAL',2000],['BOS',1986],['CHI',1996]]);const d=document.createElement('div');d.innerHTML=h;return [d.querySelectorAll('.rc').length,d.querySelectorAll('.rc.mid').length,d.querySelector('.mid').textContent]}")
    check(rl[0] == 3 and rl[1] == 1 and "BOS '87" in rl[2], f'spin reel shows three team-seasons with the middle one in the window {rl[2]}')

    ex = pg.evaluate(EXTRAS)
    check(not ex['bad'], f"best-squad search matches brute force over {ex['trials']} spins ({ex['ms'] / ex['trials']:.0f} ms each) {ex['bad'][:2]}")
    check(ex['flag'] and len(ex['notes']) <= 5, f"fit notes flag a center at point guard {ex['notes'][:1]}")

    dl = pg.evaluate(DAILY)
    check(dl['same'] and dl['diff'] and dl['uniq'], 'daily spins are the same for the same date (re-spins too) and differ on another date')
    check(dl['runs'] == 2 and dl['best'] is not None and abs(dl['best'] - dl['max']) < 1e-9 and 'daily 2026-03-16' in dl['share'], f"daily board keeps the best of two runs ({dl['best']}) and the share text names the day")
    pg.evaluate("()=>{window.__W_DAY=null;window.__SYNC=false;localStorage.removeItem('bag-7390-v1')}"); pg.reload(); pg.wait_for_timeout(300)

    print('FLOW')
    pg.click('[data-act=w73open]'); pg.click('[data-act=w73start]')
    def pick_best():
        best = None; bp = -1
        for c in pg.query_selector_all('.wcard:not(.off) .wmain'):
            pr = float(re.search(r'\$(\d+\.\d)M', c.inner_text()).group(1))
            if pr > bp and pr <= 25: bp = pr; best = c
        return best
    run = lambda: pg.evaluate("()=>JSON.parse(localStorage.getItem('bag-7390-v1')).run")
    for i in range(5):
        pg.wait_for_selector('.wcard', timeout=8000)
        best = pick_best()
        if i == 0:
            cols = pg.eval_on_selector_all('.wcol', 'els=>els.map(e=>e.querySelector(".wch").innerText.split(/\\s/)[0])')
            check(cols == ['PG', 'SG', 'SF', 'PF', 'C'] and pg.query_selector('.pchip') is None and pg.query_selector('select') is None, f'pick screen has one column per position and no slot buttons or dropdown {cols}')
            colpos = best.evaluate("e=>e.closest('.wcol').querySelector('.wch').innerText.split(/\\s/)[0]")
            r0 = pg.evaluate("()=>JSON.parse(localStorage.getItem('bag-7390-v1')).run")
            best.click(); pg.wait_for_selector('[data-act=w73undo]')
            r1 = pg.evaluate("()=>JSON.parse(localStorage.getItem('bag-7390-v1')).run")
            check(r1['slots'][colpos] is not None and sum(v is not None for v in r1['slots'].values()) == 1, f'one tap signs him into his own position ({colpos})')
            pg.click('[data-act=w73undo]'); pg.wait_for_selector('.wcard')
            r2 = pg.evaluate("()=>JSON.parse(localStorage.getItem('bag-7390-v1')).run")
            check(all(v is None for v in r2['slots'].values()) and r2['bank'] == r0['bank'] and r2['cur'] == r0['cur'], 'Undo gives back the slot, the money and the same roster')
            best = pick_best()
        if i == 1:
            # swap and move: tap a filled box, then another box
            r_before = run(); nm2 = best.query_selector('.wnm').inner_text()
            best.click(); pg.wait_for_selector('[data-act=w73undo]')
            r1 = run(); filled = [q for q, v in r1['slots'].items() if v]; opens = [q for q, v in r1['slots'].items() if not v]
            sa, sb = filled[0], filled[1]; na, nb = r1['slots'][sa]['n'], r1['slots'][sb]['n']
            pg.click(f'.wslotrow [data-arg={sa}]')
            check(pg.query_selector('.wslot.sel') is not None, 'tapping a filled slot box selects it')
            pg.click(f'.wslotrow [data-arg={sb}]')
            r2 = run(); check(r2['slots'][sa]['n'] == nb and r2['slots'][sb]['n'] == na and r2['bank'] == r1['bank'], 'tapping two filled boxes swaps the players and costs nothing')
            o = opens[0]; pg.click(f'.wslotrow [data-arg={sa}]'); pg.click(f'.wslotrow [data-arg={o}]')
            r3 = run(); check(r3['slots'][o]['n'] == nb and r3['slots'][sa] is None, 'a filled box then an open box moves him there')
            pg.click(f'.wslotrow [data-arg={o}]'); pg.click(f'.wslotrow [data-arg={o}]')
            check(run()['slots'][o]['n'] == nb and pg.query_selector('.wslot.sel') is None, 'tapping the same box twice cancels')
            pg.click('[data-act=w73undo]'); pg.wait_for_selector('.wcard')
            r4 = run(); left = [v['n'] for v in r4['slots'].values() if v]
            check(len(left) == 1 and nm2 not in left and r4['bank'] == r_before['bank'], 'Undo removes the last signing wherever he was moved to, and refunds him')
            best = pick_best()
        best.click()
        if i < 4: pg.wait_for_selector('[data-act=w73spin]'); pg.click('[data-act=w73spin]')
    pg.wait_for_selector('.verdict', timeout=30000)
    txt = pg.inner_text('main')
    check(len(pg.query_selector_all('.h2h')) == 5 and 'Head to head' in txt, 'result shows a head-to-head bar for each of the five slots')
    check(re.search(r'\d+-\d+', txt) is not None and 'Win % vs the 2015-16 Warriors' in txt and 'New personal best' in txt, 'result screen shows record, win % and personal best')
    check('Best squad you' in txt and 'Fit notes' in txt, 'result shows the best squad and fit notes')
    pg.click('[data-act=w73share]'); pg.wait_for_timeout(300)
    shown = pg.query_selector('#wsh') is not None or 'copied' in pg.inner_text('#toast')
    share = pg.evaluate("()=>{const d=JSON.parse(localStorage.getItem('bag-7390-v1'));return __G.w73.wShareText(null,d.run)}")
    lines = share.split('\n')
    check(shown and lines[0].startswith('73-9: ') and 'vs the 2015-16 Warriors' in lines[0] and sum(l[:2] in ('PG', 'SG', 'SF', 'PF') or l.startswith('C ') for l in lines) == 5 and 'Spent $' in share,
          'Copy result copies or shows the text with the record, win % and all five players')
    pg.click('[data-act=w73ser]'); pg.wait_for_selector('[data-act=w73serPlay]')
    for i in range(7):
        bt = pg.query_selector('[data-act=w73serPlay]')
        if not bt: break
        bt.click()
    ser = pg.evaluate("()=>JSON.parse(localStorage.getItem('bag-7390-v1')).run.res.ser")
    check(ser and ser['done'] and max(ser['w'], ser['l']) == 4 and ser['w'] + ser['l'] == len(ser['g']) and 4 <= len(ser['g']) <= 7 and all(len(g['a']) >= 5 and len(g['b']) >= 5 for g in ser['g']),
          f"best-of-7 series plays to four wins with box scores ({ser['w']}-{ser['l']} in {len(ser['g'])} games)")
    check('box score' in pg.inner_text('main') and ('win the series' in pg.inner_text('main')), 'series screen shows the winner and a box score')
    pg.reload(); pg.wait_for_timeout(300); pg.click('[data-act=w73open]'); pg.wait_for_timeout(200)
    pg.click('[data-act=w73ser]'); pg.wait_for_timeout(200)
    check('win the series' in pg.inner_text('main'), 'series result survives a reload')
    pg.click('[data-act=w73serBack]'); pg.wait_for_timeout(100)
    check('Win % vs the 2015-16 Warriors' in pg.inner_text('main'), 'result survives a reload')
    pg.click('[data-act=w73start]'); pg.wait_for_selector('.wcard', timeout=8000)
    pg.click('[data-act=w73restart]'); pg.wait_for_timeout(100)
    check('Best' in pg.inner_text('main') or 'best' in pg.inner_text('main'), 'personal best shows on the intro after starting over')
    check(not errs, f'no page errors {errs[:2]}')

    print('DIFFICULTY (%d builds x %d games each)' % (N, GM))
    r = pg.evaluate(STRAT, {'n': N, 'g': GM}); S = {k: stats(v) for k, v in r.items()}
    for k, v in S.items(): print(f"  {k:10s} mean {v['mean']:.1f}%  p90 {v['p90']:.0f}%  share over 65%: {v['over65'] * 100:.0f}%")
    check(S['random']['mean'] < 25, 'random picks usually lose badly')
    check(25 <= S['typical']['mean'] <= 45, 'typical builds win about 25-45%')
    check(25 <= S['value']['mean'] <= 47, 'value-minded builds win about 25-45%')
    check(28 <= S['spend']['mean'] <= 50, 'spend-big builds land in the 30s-40s')
    check(38 <= S['hindsight']['mean'] <= 62, 'the best squad from the five spins wins about 40-60%')
    check(S['typical']['over65'] <= .12 and S['spend']['over65'] <= .2, 'beating 65% is rare without luck')
    b.close()

print('FAILED: ' + '; '.join(fails) if fails else 'ALL OK')
sys.exit(1 if fails else 0)
