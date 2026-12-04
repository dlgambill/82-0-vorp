import ijson,sys,csv,collections,glob
d,out=sys.argv[1:3]
cand=collections.defaultdict(list)
for g in ijson.items(open(glob.glob(d+'/games_*.json')[0],'rb'),'item'):
    y=int(g['year'])
    if y<1966 or y>2016: continue
    if g['date'][5:7] in('01','02'): cand[y].append((g['date'],g['player_id'],g['team'],g['opponent'],bool(g['game_won']),g['player_team_score'],g['opponent_score']))
w=csv.writer(open(out,'w',newline=''));w.writerow(['season','date','pid','team','won'])
for y in sorted(cand):
    last=max(r[0] for r in cand[y]);rows=[r for r in cand[y] if r[0]==last]
    teams=collections.Counter((r[2],r[4],r[5],r[6]) for r in rows)
    print(y,last,sorted(teams.items()))
    for r in rows: w.writerow([y,r[0],r[1],r[2],int(r[4])])
