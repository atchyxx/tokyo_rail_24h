# 公開データ → 路線・駅・全列車の位置データ   python3 -I prepare.py <取得したJSONのフォルダー> <出力先>
import json,sys,os,glob,math,struct,collections
SRC,OUT=sys.argv[1:3]
L=lambda f:json.load(open(os.path.join(SRC,f),encoding='utf8'))
LON0,LAT0=139.76,35.685;KX=math.cos(math.radians(LAT0))*111.32;KY=110.95
xy=lambda p:((p[0]-LON0)*KX,(p[1]-LAT0)*KY)          # 1 = 1km、東が+x、北が+y
BOX=(*xy((139.55,35.525)),*xy((139.968,35.838)));inbox=lambda p:BOX[0]<=p[0]<=BOX[2] and BOX[1]<=p[1]<=BOX[3]
STEP=.04;W=.085;DEPTH=.055                            # 点の間隔km / 並走路線のずらし幅km / 深さ1mを何kmで描くか
# 路線ごとの代表的な深さ(m)。駅ごとの実測ではなく、見分けるための目安
DEEP=dict(zip('Ginza Marunouchi MarunouchiBranch Hibiya Tozai Asakusa Mita Shinjuku Yurakucho Chiyoda Namboku Hanzomon Fukutoshin Oedo'.split(),(9,13,13,15,17,14,18,20,21,23,26,29,31,34)))
RW={r['id']:r for r in L('railways.json')};CO={r['id']:r for r in L('coordinates.json')['railways']};ST={s['id']:s for s in L('stations.json')}
dist=math.dist
def near(P,q):
    b=(9e9,0,0)
    for i in range(len(P)-1):
        a,c=P[i],P[i+1];dx,dy=c[0]-a[0],c[1]-a[1];n=dx*dx+dy*dy
        t=0 if n==0 else max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/n));d=math.hypot(a[0]+dx*t-q[0],a[1]+dy*t-q[1])
        if d<b[0]:b=(d,i,t)
    return b
RAW={};SHIFT={};SEG={}
def segs(i):                                          # 並走区間は端の点しかないので、相手の線をなぞって補う
    if i in SEG:return SEG[i]
    out=[];SEG[i]=[[xy(c) for c in s['coords']] for s in CO[i]['sublines']]
    for s in CO[i]['sublines']:
        c=[xy(p) for p in s['coords']];r=s.get('start',{}).get('railway')
        if s['type']=='sub' and r in CO and r==s.get('end',{}).get('railway') and len(c)<30:
            R=raw(r);N=len(R);loop=CO[r].get('loop');n=[c[0]];H=[near(R,q) for q in c]
            for (d0,i0,t0),(d1,i1,t1),q in zip(H,H[1:],c[1:]):
                a=R[i0+1:i1+1] if (i0,t0)<=(i1,t1) else R[i1+1:i0+1][::-1]
                if loop:
                    b=R[i0::-1]+R[:i1:-1] if (i0,t0)<=(i1,t1) else R[i0+1:]+R[:i1+1]
                    ln=lambda x:sum(dist(u,v) for u,v in zip([n[-1]]+x,x+[q]))
                    if ln(b)<ln(a):a=b
                n+=a+[q]
            c=n
        out.append(c)
    SEG[i]=out;return out
def raw(i):
    if i not in RAW:RAW[i]=[c for s in segs(i) for c in s]
    return RAW[i]
def shift(i,stack=()):                                # 並走する相手の線に対する横ずれ
    if i in SHIFT:return SHIFT[i]
    out=[]
    for s,c in zip(CO[i]['sublines'],segs(i)):
        A,B=s.get('start'),s.get('end')
        def off(e,q):
            if not e or e.get('railway') not in CO or e['railway'] in stack+(i,):return (0,0)
            R=raw(e['railway']);d,k,t=near(R,q);S=shift(e['railway'],stack+(i,));dx,dy=R[k+1][0]-R[k][0],R[k+1][1]-R[k][1];h=math.hypot(dx,dy) or 1;o=e.get('offset',0)*W
            return (S[k][0]*(1-t)+S[k+1][0]*t+dy/h*o,S[k][1]*(1-t)+S[k+1][1]*t-dx/h*o)
        cum=[0]
        for a,b in zip(c,c[1:]):cum.append(cum[-1]+dist(a,b))
        T=cum[-1] or 1
        if s['type']=='main':
            a,b=off(A,c[0]),off(B,c[-1]);r=min(.5,T/2) or 1;e=lambda u:(lambda v:v*v*(3-2*v))(max(0,min(1,u)))
            out+=[tuple(a[j]*e(1-x/r)+b[j]*e(1-(T-x)/r) for j in (0,1)) for x in cum]
        else:
            for p,x in zip(c,cum):
                a,b=off(A,p),off(B or A,p);f=x/T;out.append((a[0]*(1-f)+b[0]*f,a[1]*(1-f)+b[1]*f))
    SHIFT[i]=out
    return out
def project(P,cum,stns):                              # 駅の並び順を守って線路上の位置を決める
    C=[]
    for q in stns:
        c=[]
        for i in range(len(P)-1):
            a,b=P[i],P[i+1];dx,dy=b[0]-a[0],b[1]-a[1];n=dx*dx+dy*dy
            if n==0:continue
            t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/n));c.append((math.hypot(a[0]+dx*t-q[0],a[1]+dy*t-q[1]),cum[i]+t*math.sqrt(n)))
        m=min(c)[0];C.append(sorted((x for x in c if x[0]<m+.35),key=lambda x:x[1]))
    best=[(d,s,None) for d,s in C[0]];H=[best]
    for c in C[1:]:
        cur=[];j=0;bb=(9e9,None)
        for d,s in c:
            while j<len(best) and best[j][1]<=s+1e-6:
                if best[j][0]<bb[0]:bb=(best[j][0],j)
                j+=1
            cur.append((bb[0]+d,s,bb[1]))
        best=cur;H.append(cur)
    k=min(range(len(best)),key=lambda k:best[k][0]);cost=best[k][0];r=[]
    for h in reversed(H):r.append(h[k][1]);k=h[k][2] if h[k][2] is not None else 0
    return cost,r[::-1]
def sec(t):h,m=map(int,t.split(':'));return (h+(24 if h<3 else 0))*3600+m*60-10800
def day(t):                                           # 末尾の .1 .2 は、途中で種別が変わる・分割する列車を2つに分けた記録
    p=t['id'].split('.');return p[-2] if p[-1] in('1','2') else p[-1]
DAYS=[('trips',('Weekday',)),('trips_holiday',('SaturdayHoliday','Saturday'))]   # 都電荒川線だけ土曜と休日が別なので、土曜を使う
lines=[];S0=[];TR=[[] for _ in DAYS];hub=collections.Counter();skipped=collections.Counter()
for f in sorted(glob.glob(SRC+'/tt/*.json')):
    T=json.load(open(f,encoding='utf8'));rid=T[0]['r'];R=RW[rid];P=raw(rid);S=shift(rid)
    alt=[a for s,c in zip(CO[rid]['sublines'],segs(rid)) for a in [s.get('altitude',CO[rid].get('altitude') or 0)]*len(c)]
    ids=R['stations'];pts=[xy(ST[i]['coord']) for i in ids];cum=[0]
    for a,b in zip(P,P[1:]):cum.append(cum[-1]+dist(a,b))
    cost,pos=project(P,cum,pts);c2,p2=project([*reversed(P)],[cum[-1]-c for c in reversed(cum)],pts)
    if c2<cost:cost,pos=c2,[cum[-1]-p for p in p2]
    if cost/len(ids)>.15:print('!! 駅と線路のずれ',rid,round(cost/len(ids),3))
    n=max(2,math.ceil(cum[-1]/STEP-1e-9)+1);Q=[];j=0             # 等間隔に取り直す
    dm=DEEP.get(rid.split('.')[-1],18) if rid.split('.')[0] in('TokyoMetro','Toei') else 18
    for k in range(n):
        x=k*STEP
        while j<len(cum)-2 and cum[j+1]<x:j+=1
        g=max(0,min(1,(x-cum[j])/((cum[j+1]-cum[j]) or 1)));q=[(P[j][m]+S[j][m])*(1-g)+(P[j+1][m]+S[j+1][m])*g for m in (0,1)]
        Q.append((*q,-dm*DEPTH if alt[j if g<.5 else j+1]<0 else 0.))
    for _ in range(2):
        z=[q[2] for q in Q];Q=[(q[0],q[1],sum(z[max(0,i-9):i+10])/len(z[max(0,i-9):i+10])) for i,q in enumerate(Q)]
    Q=[(*[sum(v[m] for v in Q[max(0,i-2):i+3])/len(Q[max(0,i-2):i+3]) for m in (0,1)],q[2]) for i,q in enumerate(Q)]
    I=[k for k,q in enumerate(Q) if inbox(q)]
    if not I:print('範囲外',rid);continue
    a,b=I[0],I[-1];s0,s1=a*STEP,b*STEP;li=len(lines);names=[ST[i]['title']['ja'] for i in ids]
    lines.append(dict(id=rid,name=R['title']['ja'],op=rid.split('.')[0],color=R['color'],cars=R.get('carComposition',10),path=[round(v*1000) for q in Q[a:b+1] for v in q],
        st=[[nm,round((p-s0)*1000),i] for nm,p,i in zip(names,pos,ids) if s0<=p<=s1]))
    S0.append(s0);where=collections.defaultdict(list);tot=[0]*len(DAYS)
    for i,p in zip(ids,pos):where[i].append(p)
    for t in T:
        w=next((k for k,(_,d) in enumerate(DAYS) if day(t) in d),None)
        if w is None:continue
        trips=TR[w];seq=[x for x in t['tt'] if x['s'] in where and (x.get('a') or x.get('d'))]
        if len(seq)<2:skipped[rid]+=1;continue
        cand=[where[x['s']] for x in seq];mid=[c[0] for c in cand if len(c)==1];sgn=len(mid)>1 and mid[-1]>mid[0];ev=[]
        for k,(x,c) in enumerate(zip(seq,cand)):
            p=c[0] if len(c)==1 else (min(c) if (k==0)==sgn else max(c))   # 山手線の大崎は線の両端にある
            A,D=x.get('a'),x.get('d');A=sec(A) if A else None;D=sec(D) if D else None
            if A is None:A=D-(20 if ev else 30)
            if D is None:D=A+20
            if D-A<20:h=(20-(D-A))/2;A,D=A-h,D+h
            if ev:g=abs(p-ev[-1][1]);A=max(A,ev[-1][0]+max(8,g/(.022 if g<3 else .036)))   # 1分単位の時刻表による速すぎを防ぐ
            D=max(D,A+4);ev+=[(A,p),(D,p)]
            if w==0 and s0<=p<=s1:hub[x['s']]+=1
        cur=[]
        for (ta,pa),(tb,pb) in zip(ev,ev[1:]):       # 地図の外に出た部分を切り落とす
            lo,hi=0.,1.
            if pa==pb:
                if not s0<=pa<=s1:continue
            else:
                u,v=sorted(((s0-pa)/(pb-pa),(s1-pa)/(pb-pa)));lo,hi=max(lo,u),min(hi,v)
                if hi<=lo:
                    if len(cur)>1:trips.append((li,cur))
                    cur=[];continue
            if not cur:cur=[(ta+(tb-ta)*lo,pa+(pb-pa)*lo)]
            cur.append((ta+(tb-ta)*hi,pa+(pb-pa)*hi))
            if hi<1:trips.append((li,cur));cur=[]
        if len(cur)>1:trips.append((li,cur))
        tot[w]+=1
    lines[-1]['n']=tot[0];lines[-1]['nh']=tot[1]
for (fn,_),trips in zip(DAYS,TR):
    trips.sort(key=lambda t:t[1][0][0])
    off=[0];tt=[];ss=[]
    for li,e in trips:
        for t,p in e:tt.append(max(0,min(65535,round(t/2))));ss.append(max(0,min(65535,round((p-S0[li])*1000))))
        off.append(len(tt))
    with open(OUT+'/'+fn+'.bin','wb') as f:              # [列車数,点数] 開始位置u32 時刻u16(3時からの秒/2) 位置u16(m) 線番号u8
        f.write(struct.pack('<2I',len(trips),len(tt)));f.write(struct.pack(f'<{len(off)}I',*off));f.write(struct.pack(f'<{len(tt)}H',*tt));f.write(struct.pack(f'<{len(ss)}H',*ss));f.write(bytes(t[0] for t in trips))
    print(fn,len(trips),'列車',len(tt),'点')
G=[]                                                  # 同じ名前で近い駅をまとめる
for k,l in enumerate(lines):
    for nm,p,i in l['st']:
        j=min(p//40,len(l['path'])//3-1)*3;q=[v/1000 for v in l['path'][j:j+3]]
        g=next((g for g in G if g['name']==nm and dist(g['q'],q[:2])<.8),None)
        if not g:g=dict(name=nm,q=q[:2],pts=[],n=0,ids=set());G.append(g)
        g['pts'].append((*q,k))
        if i not in g['ids']:g['ids'].add(i);g['n']+=hub[i]
stations=[dict(name=g['name'],x=round(sum(p[0] for p in g['pts'])/len(g['pts']),3),y=round(sum(p[1] for p in g['pts'])/len(g['pts']),3),n=g['n'],lines=sorted({p[3] for p in g['pts']}),z=round(min(p[2] for p in g['pts']),3)) for g in G]
stations.sort(key=lambda s:-s['n'])
def chains(W):                                        # 陸地と川
    st=collections.defaultdict(list)
    for w in W:st[w[0]].append(w)
    ends={w[-1] for w in W};used=set();r=[]
    for w in sorted(W,key=lambda w:w[0] in ends):
        if id(w) in used:continue
        c=list(w);used.add(id(w))
        while c[-1]!=c[0]:
            n=[x for x in st[c[-1]] if id(x) not in used]
            if not n:break
            used.add(id(n[0]));c+=n[0][1:]
        r.append(c)
    return r
def simp(P,e):
    if len(P)<3:return P
    a,b=P[0],P[-1];n=dist(a,b);d=[abs((b[0]-a[0])*(a[1]-p[1])-(a[0]-p[0])*(b[1]-a[1]))/n if n else dist(a,p) for p in P];k=max(range(len(P)),key=d.__getitem__)
    return simp(P[:k+1],e)[:-1]+simp(P[k:],e) if d[k]>e else [a,b]
geo=lambda es:[[(g['lon'],g['lat']) for g in e['geometry']] for e in es]
cs=chains(geo(L('coast.json')['elements']));main=max(cs,key=len)
area=lambda c:sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(c,c[1:]+c[:1]))/2*1e4
land=[main+[(140.06,35.645),(140.06,35.96),(139.42,35.96),(139.42,35.4788)]]+[c[:-1] for c in cs if c[0]==c[-1] and area(c)>.015]
rnd=lambda P:[round(v,3) for p in P for v in p]
land=[rnd(simp([xy(p) for p in c],.012)) for c in land]
WID={'荒川':.5,'多摩川':.28,'江戸川':.3,'隅田川':.16,'旧江戸川':.2,'中川':.16,'新中川':.13,'綾瀬川':.06,'神田川':.05}
E=L('river.json')['elements'];rivers=[dict(name=nm,w=w,p=rnd(simp([xy(p) for p in c],.02))) for nm,w in WID.items() for c in chains(geo(e for e in E if e['tags'].get('name')==nm)) if len(c)>3]
act,acth=[[sum(e[0][0]<=k*600<=e[-1][0] for _,e in trips) for k in range(145)] for trips in TR]   # 走っている本数（10分ごと）
json.dump(dict(lines=lines,stations=stations,land=land,rivers=rivers,active=act,activeHoliday=acth,box=[round(b,3) for b in BOX],depth=DEPTH),open(OUT+'/network.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
print(len(lines),'路線',len(stations),'駅','/ 除外',dict(skipped));print('本数(3時から1時間ごと)',act[::6],'土休日',acth[::6]);print([(s['name'],s['n'],len(s['lines'])) for s in stations[:25]])
for l in lines:
    P=l['path'];m=max(dist(P[i:i+2],P[i+3:i+5]) for i in range(0,len(P)-3,3))
    if m>75:print('線路に飛び',l['id'],round(m))
fast=collections.Counter()
for li,e in TR[0]+TR[1]:
    for a,b in zip(e,e[1:]):
        if abs(b[1]-a[1])/(b[0]-a[0])*3600>170:fast[lines[li]['id']]+=1
print('時速170km超の区間',fast.most_common(12))
