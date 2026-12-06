import json,math,os,statistics,sys
N=lambda v:[0,v][isinstance(v,(int,float))]
def rank(t):
 j=t.get("games")or[];c=[];fa=la=fe=le=0;r=[]
 for g in j:
  d=g.get("daily_visits")or[]
  if not N(g.get("visits"))>=25000:
   n=len(d)
   if not((l:=statistics.median(d[-3:])if n>2 else sum(d)/n if n else 0)<=0 or(q:=d[-1]/max(d))<.5 or(m:=statistics.median([x for x in d[-4:-1]if x>0]or[0]))>=50 and d[-1]/m>3.5):
    p=[(i,math.log(x+1))for i,x in enumerate(d)if x>0];w=len(p)
    h=max(-.1,min(.35,statistics.median((v-y)/(u-x)for a,(x,y)in enumerate(p)for u,v in p[a+1:])))*min(1,w/7)if w>2 else 0
    if w<7:h=min(h,.05)
    v=N(g.get("visits"));e=g.get("avg_session_min")
    if e is None:e=13
    c+=[(-(math.log(l/max(1,(1e5-v)/30))+14*h+.5*math.log(max(.01,min(.2,N(g.get("favorites"))/max(1,v)))/.05)+.5*math.log(max(1,e)/13)+.5*(sum(x>=y for y,x in zip(d[-7:],d[-7:][1:]))/max(1,min(6,n-1))-.5)-(q<.7)),g["id"])]
 for g in j:
  if len(d:=g.get("daily_visits")or[])>6:
   f=sum(d[:7]);z=sum(d[-7:]);fa+=f;la+=z
   if N(g.get("visits"))>=25000:fe+=f;le+=z;r+=[z/f]if f>500 else[]
 c.sort()
 if(R:=len(r))<10:
  if fe>0 and le/fe<.99 and(-c[1][0]if c[1:]else 0)<1:return[]
 else:
  s=sorted(s for s,_ in c);be=sum(((-s[1]if s[1:]else 0)<.4,(-sum(s[:3])/(len(s[:3])or 1))<.45,sum(-s>.3 for s in s)<=1));dr=sum((sum(r>1 for r in r)/R<.225,la/max(1,fa)<1.075,statistics.median(r)<.89))
  if be*dr>1:return[]
 return[i for s,i in c if -s>.3][:10]
def P(a,b):
 r=rank(json.load(open(a,encoding="utf8")));os.makedirs(os.path.dirname(b)or".",exist_ok=1);open(b,"w",encoding="utf8").write(json.dumps({"ranked":r},separators=",:")+"\n")
if __name__=="__main__":
 if len(v:=sys.argv)>2:P(*v[1:3])
 else:
  a,b=os.getenv("INPUT_DIR","/input"),os.getenv("OUTPUT_DIR","/output")
  try:n=sorted(n for n in os.listdir(a)if n[-3:]==".in")
  except OSError:n=[]
  if n:P(os.path.join(a,n[0]),os.path.join(b,n[0][:-2]+"out"))
