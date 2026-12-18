"""League audit: sims full seasons and checks team stats, shot zones, game spread
and stat leaders against NBA 2024-25 ranges. Usage: python3 tests/audit.py [seasons]
"""
import json,statistics as st,sys
from playwright.sync_api import sync_playwright
SEAS=int(sys.argv[1]) if len(sys.argv)>1 else 3
JS="""(nS)=>{const G=__G,X=G.simX;const out={seasons:[]};G.ACT.doNew();document.getElementById('tname').value='X';G.ACT.newLeague();G.ACT.autofill();G.ACT.startSeason();
 for(let s=0;s<nS;s++){const gl=[];window.__hook=(g,h,a,po)=>{if(po)return;const T=t=>t.pl.reduce((s,x)=>{x.box.forEach((v,i)=>s[i]=(s[i]||0)+v);return s},[]);gl.push({hs:g.hs,as:g.as,ot:g.ot,h:T(g.H),a:T(g.A)})};
  G.ACT.simReg();window.__hook=null;const S=G.S;
  const pl=Object.values(S.players).filter(p=>p.cs[0]>=50).map(p=>{const c=p.cs,g=c[0];return{n:p.n,pos:p.pos,ppg:c[2]/g,rpg:c[3]/g,apg:c[4]/g,spg:c[5]/g,bpg:c[6]/g,fga:c[9]/g,ts:c[2]/(2*(c[9]+.44*c[13])),mpg:c[1]/g,reb:p.r[7],def:Math.max(p.r[5],p.r[6])}});
  out.seasons.push({gl,wins:S.teams.map(t=>t.w),pl});G.ACT.poAll();if(s===nS-1)break;for(let i=0;i<16;i++){G.ACT.tab('home');if(G.S.off&&G.S.off.step==='draft'&&!G.S.dr.done){const u=G.S.teams[0];if(u.roster.length>=15)G.ACT.doRelease(String(u.roster[u.roster.length-1]));G.ACT.dAuto()}const b=document.querySelector('[data-act=offNext]')||document.querySelector('[data-act=nextSeason]');if(!b)break;const ns=b.dataset.act==='nextSeason';if(ns&&G.S.teams[0].roster.length<13)G.ACT.autofill();b.click();if(ns)break}}
 return out}"""
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page();pg.goto('file://'+str(__import__('pathlib').Path(__file__).resolve().parent.parent/'index.html'));pg.wait_for_timeout(300)
    d=pg.evaluate(JS,SEAS);b.close()
G=[g for s in d['seasons'] for g in s['gl']]
K=dict(GP=0,MIN=1,PTS=2,REB=3,AST=4,STL=5,BLK=6,TOV=7,FGM=8,FGA=9,TPM=10,TPA=11,FTM=12,FTA=13,OREB=14,PF=16,RA=17,RM=18)
def tm(x,k): return x[K[k]]
poss=[];tovp=[];ppg=[];ortg=[];efg=[];tov=[];orb=[];ftr=[];tpar=[];astr=[];reb_ratio=[]
for g in G:
    for me,op in ((g['h'],g['a']),(g['a'],g['h'])):
        ob=tm(me,'OREB')+tm(op,'REB')-tm(op,'OREB');ob2=tm(op,'OREB')+tm(me,'REB')-tm(me,'OREB')
        pm=tm(me,'FGA')+.4*tm(me,'FTA')-1.07*(tm(me,'OREB')/ob)*(tm(me,'FGA')-tm(me,'FGM'))+tm(me,'TOV');po=tm(op,'FGA')+.4*tm(op,'FTA')-1.07*(tm(op,'OREB')/ob2)*(tm(op,'FGA')-tm(op,'FGM'))+tm(op,'TOV');pos=.5*(pm+po)
        poss.append(pos);tovp.append(tm(me,'TOV')/(tm(me,'FGA')+.44*tm(me,'FTA')+tm(me,'TOV')));ppg.append(tm(me,'PTS'));ortg.append(tm(me,'PTS')/pos*100);efg.append((tm(me,'FGM')+.5*tm(me,'TPM'))/tm(me,'FGA'));tov.append(tm(me,'TOV')/pos)
        orb.append(tm(me,'OREB')/(tm(me,'OREB')+(tm(op,'REB')-tm(op,'OREB'))));ftr.append(tm(me,'FTA')/tm(me,'FGA'));tpar.append(tm(me,'TPA')/tm(me,'FGA'));astr.append(tm(me,'AST')/tm(me,'FGM'))
    misses=(g['h'][8+1]-g['h'][8])+(g['a'][9]-g['a'][8]);rebs=g['h'][3]+g['a'][3];reb_ratio.append(rebs/misses)
m=st.mean
def row(name,v,lo,hi,fmt='{:.3f}'):
    ok='OK ' if lo<=v<=hi else ('LOW' if v<lo else 'HIGH');print(f"  {ok} {name:24s} {fmt.format(v):>8s}   target {fmt.format(lo)}–{fmt.format(hi)}")
print(f"games {len(G)}")
print("FOUR FACTORS + PACE (per team-game)")
row('Points per game',m(ppg),112,116,'{:.1f}');row('Pace (BBRef poss)',m(poss),97,101,'{:.1f}');row('Offensive rating',m(ortg),112,117,'{:.1f}');row('eFG%',m(efg),.53,.55);row('TOV% (per play)',m([t2 for t2 in tovp]),.12,.14);row('OREB%',m(orb),.24,.28);row('FTA/FGA',m(ftr),.22,.27);row('3PA rate',m(tpar),.38,.44);row('AST/FGM',m(astr),.58,.65);row('Credited REB / missed FG',m(reb_ratio),.85,.95)
mar=[abs(g['hs']-g['as']) for g in G];hw=sum(g['hs']>g['as'] for g in G)/len(G)
Z=[0]*8
for g in G:
  for me in (g['h'],g['a']):
    Z[0]+=tm(me,'RA');Z[1]+=tm(me,'RM');Z[2]+=tm(me,'FGA')-tm(me,'TPA')-tm(me,'RA');Z[3]+=tm(me,'FGM')-tm(me,'TPM')-tm(me,'RM');Z[4]+=tm(me,'TPA');Z[5]+=tm(me,'TPM');Z[6]+=tm(me,'FGA');Z[7]+=tm(me,'FTM')/max(1,tm(me,'FTA'))/len(G)/2
print("SHOT ZONES");row('Rim share of FGA',Z[0]/Z[6],.26,.33);row('Rim FG%',Z[1]/Z[0],.62,.67);row('Other 2s share',Z[2]/Z[6],.25,.32);row('Other 2s FG%',Z[3]/Z[2],.41,.46);row('3PT share',Z[4]/Z[6],.38,.44);row('3P%',Z[5]/Z[4],.35,.37)
print("GAME SPREAD");row('Decided by 3 or fewer',sum(x<=3 for x in mar)/len(mar),.11,.15);row('Decided by 5 or fewer',sum(x<=5 for x in mar)/len(mar),.19,.26);row('Decided by 20+',sum(x>=20 for x in mar)/len(mar),.17,.25);row('Overtime games',sum(g['ot']>0 for g in G)/len(G),.05,.07);row('Home win %',hw,.53,.57)
print("WIN SPREAD per season")
for s in d['seasons']: w=sorted(s['wins']);print(f"     best {w[-1]}  worst {w[0]}  sd {st.pstdev(w):.1f}")
print("LEADER TAILS (last season, 50+ games)")
pl=d['seasons'][-1]['pl']
for k,lo,hi in [('ppg',28,34),('rpg',13,15),('apg',9,11.5),('spg',1.7,2.3),('bpg',2.0,3.5),('ts',.62,.70)]:
    top=sorted(pl,key=lambda x:-x[k])[:5];print(f"     {k}: top5 {[round(x[k],1 if k!='ts' else 3) for x in top]}  target leader {lo}–{hi}")
rb=sorted(pl,key=lambda x:-x['rpg'])[:3];print('     top rebounders ppg:',[(round(x['rpg'],1),round(x['ppg'],1),x['reb']) for x in rb])
