import csv,sys,json,glob,re,os,collections,random,statistics as st
kagsb,seasons,profiles,snapdir,games,players,out=sys.argv[1:8]
def norm(n):
    n=re.sub(r'[*+]','',n).strip();k=re.sub(r"[.'’]",'',n.lower());k=re.sub(r'\s+(jr|sr|ii|iii|iv|v)$','',k)
    return n,re.sub(r'[^a-z]','',k)
OLD={'LVR':'LV','PHO':'ARI','CRD':'ARI','RAM':'LAR','BOS':'NE','NWE':'NE','OAK':'LV','RAI':'LV','SDG':'LAC','GNB':'GB','KAN':'KC','NOR':'NO','SFO':'SF','TAM':'TB','NYT':'NYJ','CLT':'IND','OTI':'TEN','RAV':'BAL','HTX':'HOU'}
CUR={'ARI','ATL','BAL','BUF','CAR','CHI','CIN','CLE','DAL','DEN','DET','GB','HOU','IND','JAX','KC','LAC','LAR','LV','MIA','MIN','NE','NO','NYG','NYJ','PHI','PIT','SEA','SF','TB','TEN','WAS'}
def oldfr(t,s):
    if t=='STL': return 'ARI' if s<=1987 else 'LAR'
    if t=='BAL': return 'IND' if s<=1983 else 'BAL'
    if t=='HOU': return 'TEN' if s<=1996 else 'HOU'
    if t=='DTX': return 'KC' if s>=1960 else None
    f=OLD.get(t,t);return f if f in CUR else None
NEW={'LA':'LAR','STL':'LAR','OAK':'LV','SD':'LAC'}
NICK={'ARI':'Cardinals','ATL':'Falcons','BAL':'Ravens','BUF':'Bills','CAR':'Panthers','CHI':'Bears','CIN':'Bengals','CLE':'Browns','DAL':'Cowboys','DEN':'Broncos','DET':'Lions','GB':'Packers','HOU':'Texans','IND':'Colts','JAX':'Jaguars','KC':'Chiefs','LAC':'Chargers','LAR':'Rams','LV':'Raiders','MIA':'Dolphins','MIN':'Vikings','NE':'Patriots','NO':'Saints','NYG':'Giants','NYJ':'Jets','PHI':'Eagles','PIT':'Steelers','SEA':'Seahawks','SF':'49ers','TB':'Buccaneers','TEN':'Titans','WAS':'Washington'}
prof={p['player_id']:p for p in json.load(open(profiles,encoding='utf-8'))}
# people: key = ('k',kaggle id) or ('p',pfr id)
P={}
def person(key,name,pos):
    return P.setdefault(key,{'n':name,'pos':pos,'tm':collections.defaultdict(set),'w':[],'l':[]})
kteam=collections.defaultdict(lambda:collections.defaultdict(set))
for r in csv.DictReader(open(seasons)):
    s=int(r['year']);f=oldfr(r['team'],s)
    if f: kteam[int(r['pid'])][f].add(s)
# Super Bowls through the 2016 season
sbrows=list(csv.DictReader(open(kagsb)))
win={};
for r in sbrows:
    if r['won']=='1': win[int(r['season'])]=r['team']
credited=collections.defaultdict(dict)
for r in sbrows: credited[int(r['season'])][int(r['pid'])]=(r['team'],r['won']=='1')
# Super Bowls I-IV: the logs list only players with a box-score stat, so add everyone who played for either team that season
early=collections.defaultdict(set)
for r in csv.DictReader(open(seasons)):
    s=int(r['year'])
    if s<=1969: early[(s,r['team'])].add(int(r['pid']))
added=0
for s in (1966,1967,1968,1969):
    teams={t:w for t,w in credited[s].values()}
    for t,w in teams.items():
        for pid in early[(s,t)]:
            if pid not in credited[s]: credited[s][pid]=(t,w);added+=1
for s,d in credited.items():
    for pid,(t,w) in d.items():
        p=prof.get(pid)
        if not p: continue
        e=person(('k',pid),p['name'].strip(),(p['position'] or '').split('-')[0])
        (e['w'] if w else e['l']).append((s,oldfr(t,s)))
# kaggle index for joining modern players
kidx=collections.defaultdict(list)
for pid,p in prof.items(): kidx[(norm(p['name'])[1],p['birth_date'] or '')].append(pid)
pl={r['pfr_id']:r for r in csv.DictReader(open(players,encoding='utf-8')) if r.get('pfr_id')}
def key_for(pfr,name):
    r=pl.get(pfr)
    if r and r['birth_date']:
        c=kidx.get((norm(r['display_name'])[1],r['birth_date']),[])
        if len(c)==1: return ('k',c[0])
    return ('p',pfr)
G={int(r['season']):r for r in csv.DictReader(open(games,encoding='utf-8')) if r['game_type']=='SB'}
snapteam=collections.defaultdict(lambda:collections.defaultdict(set));newsb=[];lastreg={};fixed=collections.Counter()
for f in sorted(glob.glob(snapdir+'/*.csv')):
    for r in csv.DictReader(open(f,encoding='utf-8')):
        s=int(r['season'])
        if s<2017 or not r['pfr_player_id']: continue
        t=NEW.get(r['team'],r['team'])
        if r['game_type']=='REG':
            snapteam[r['pfr_player_id']][t].add(s)
            wk=int(r['week'])
            if wk>=lastreg.get((r['pfr_player_id'],s),(0,''))[0]: lastreg[(r['pfr_player_id'],s)]=(wk,t)
        elif r['game_type']=='SB': newsb.append((s,r['pfr_player_id'],r['player'],r['position'],t))
for s,pfr,name,pos,t in newsb:
    g=G[s];wt=g['home_team'] if int(g['home_score'])>int(g['away_score']) else g['away_team'];wt=NEW.get(wt,wt)
    # the snap file's team label is unreliable for some Super Bowls, so use the team he finished the regular season with
    both={NEW.get(g['home_team'],g['home_team']),NEW.get(g['away_team'],g['away_team'])};rt=lastreg.get((pfr,s),(0,''))[1]
    if rt in both and rt!=t: fixed[s]+=1;t=rt
    k=key_for(pfr,name);e=person(k,P[k]['n'] if k in P else name,pos);e.setdefault('pfr',set()).add(pfr)
    (e['w'] if t==wt else e['l']).append((s,t))
# team histories
for k,e in P.items():
    if k[0]=='k':
        for t,ys in kteam[k[1]].items(): e['tm'][t]|=ys
# modern seasons for kaggle-keyed players: find their pfr id through the players file
pfr_by_k={}
for pfr,r in pl.items():
    if r['birth_date']:
        c=kidx.get((norm(r['display_name'])[1],r['birth_date']),[])
        if len(c)==1 and ('k',c[0]) in P: pfr_by_k[c[0]]=pfr
for k,e in P.items():
    ids=set(e.get('pfr',()))
    if k[0]=='k' and k[1] in pfr_by_k: ids.add(pfr_by_k[k[1]])
    if k[0]=='p': ids.add(k[1])
    for pfr in ids:
        for t,ys in snapteam.get(pfr,{}).items(): e['tm'][t]|=ys
    for s,t in e['w']+e['l']:
        if t: e['tm'][t].add(s)
def lst(a): return a[0] if len(a)==1 else ' and '.join(a) if len(a)==2 else ', '.join(a[:-1])+' and '+a[-1]
rows=[]
for k,e in P.items():
    if not e['tm']: continue
    w=sorted(set(e['w']));l=sorted(set(e['l']))
    if w:
        by=collections.OrderedDict()
        for s,t in w: by.setdefault(t,[]).append(str(s))
        det='Won with the '+'; the '.join('%s (%s)'%(NICK[t],', '.join(v)) for t,v in by.items())+('. Lost %d more.'%len(l) if l else '.')
    else: det='Played in %d Super Bowl%s and lost %s.'%(len(l),'' if len(l)==1 else 's','it' if len(l)==1 else 'them all')
    rows.append([e['n'],len(w),det,[[t,min(v),max(v)] for t,v in sorted(e['tm'].items(),key=lambda z:min(z[1]))],e['pos']])
rows.sort(key=lambda r:(-r[1],r[0]))
os.makedirs(os.path.dirname(out),exist_ok=True)
json.dump(rows,open(out,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
c=collections.Counter(r[1] for r in rows)
print('team labels corrected by season:',dict(fixed))
print(len(rows),'players who appeared in a Super Bowl |',os.path.getsize(out)//1024,'KB | early-era roster additions',added,'| wins distribution',sorted(c.items()))
for r in rows[:14]: print(' ',r[0],r[4],r[1],'|',r[2][:110])
for r in rows:
    if r[0] in('Jim Kelly','Peyton Manning','Rob Gronkowski','Forrest Gregg','Marv Fleming','Patrick Mahomes','Fran Tarkenton','Matt Millen'): print(' ',r[0],r[4],r[1],'|',r[2],'|',[t[0] for t in r[3]])
