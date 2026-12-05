import json,math,os,statistics,sys
md=statistics.median;lg=math.log
GW=14.0
FW=0.5
SW=0.5
MW=0.5
PT=0.3
LH=0.5
LP=-1.0
SK=7.0
LC=0.05
SJ=3.5
SB=50.0
VS=0.4
VT=0.45
VH=0.225
VD=1.075
VM=0.89
VE=10
DT=0.99
ST=1.0
def N(g,k):
 v=g.get(k)
 return v if isinstance(v,(int,float))else 0
def T(d):
 p=[(i,lg(x+1.0))for i,x in enumerate(d)if x>0]
 if len(p)<3:return 0.0
 e=[]
 for a in range(len(p)):
  xa,ya=p[a]
  for b in range(a+1,len(p)):xb,yb=p[b];e.append((yb-ya)/(xb-xa))
 return md(e)
def D(gs):
 fa=0;la=0
 for g in gs:
  d=g.get("daily_visits")or[]
  if N(g,"visits")>=25000 and len(d)>=7:
   fa+=sum(d[:7])
   la+=sum(d[-7:])
 if fa<=0:return 1.0
 return la/fa
def G(g):
 d=g.get("daily_visits")or[]
 n=len(d)
 if n==0:return None
 lv=md(d[-3:])if n>=3 else sum(d)/n
 if lv<=0:return None
 mx=max(d)
 if mx<=0:return None
 if d[-1]/mx<LH:return None
 pv=[x for x in d[-4:-1]if x>0]
 if pv:
  mp=md(pv)
  if mp>=SB and d[-1]/mp>SJ:return None
 nz=sum(x>0 for x in d)
 sl=T(d)
 sl=max(-0.1,min(0.35,sl))*min(1.0,nz/SK)
 if nz<7:sl=min(sl,LC)
 ml=max(1,n-6)
 up=sum(d[j]>=d[j-1]for j in range(ml,n))
 mo=up/max(1,n-ml)
 vi=N(g,"visits")
 fv=N(g,"favorites")/max(1,vi)
 se=g.get("avg_session_min")
 if se is None:se=13.0
 nd=(100000-vi)/30.0
 s=(lg(lv/max(1.0,nd))+GW*sl
  +FW*lg(max(0.01,min(0.2,fv))/0.05)
  +SW*lg(max(1.0,se)/13.0)
  +MW*(mo-0.5))
 if d[-1]/mx<0.7:s+=LP
 return s
def W(gs,sc):
 es=[g for g in gs if N(g,"visits")>=25000]
 fa=0;la=0
 for g in gs:
  d=g.get("daily_visits")or[]
  if len(d)>=7:
   fa+=sum(d[:7])
   la+=sum(d[-7:])
 rs=[]
 for g in es:
  d=g.get("daily_visits")or[]
  if len(d)>=7:
   f=sum(d[:7])
   if f>500:rs.append(sum(d[-7:])/f)
 if len(rs)<VE:return None
 ss=sorted((s for s,_ in sc),reverse=True)
 se=ss[1]if len(ss)>1 else-99.0
 t3=(sum(ss[:3])/min(3,len(ss)))if ss else-99.0
 ns=sum(s>PT for s in ss)
 be=(se<VS)+(t3<VT)+(ns<=1)
 da=la/max(1,fa)
 mdv=md(rs)
 su=sum(r>1.0 for r in rs)/len(rs)
 dr=(su<VH)+(da<VD)+(mdv<VM)
 return be+dr>=3 and be>=1 and dr>=1
def F(gs,sc):
 if D(gs)<DT:
  se=sc[1][0]if len(sc)>1 else-99.0
  return se<ST
 return False
def rank(sn):
 gs=sn.get("games")or[]
 sc=[]
 for g in gs:
  if N(g,"visits")>=25000:continue
  s=G(g)
  if s is None:continue
  sc.append((s,g["id"]))
 sc.sort(key=lambda t:(-t[0],t[1]))
 vo=W(gs,sc)
 if vo is None and F(gs,sc):return[]
 if vo:return[]
 return[i for s,i in sc if s>PT][:10]
def P(a,b):
 with open(a,"r",encoding="utf-8")as fh:sn=json.load(fh)
 r=rank(sn)
 od=os.path.dirname(b)
 if od:os.makedirs(od,exist_ok=True)
 with open(b,"w",encoding="utf-8")as fh:fh.write(json.dumps({"ranked":r},separators=(",",":"))+"\n")
 return 0
def C():
 di=os.environ.get("INPUT_DIR","/input")
 do=os.environ.get("OUTPUT_DIR","/output")
 try:
  ns=sorted(n for n in os.listdir(di)if n.endswith(".in"))
 except OSError:return 0
 if not ns:return 0
 return P(os.path.join(di,ns[0]),os.path.join(do,ns[0][:-3]+".out"))
def M(av):
 if len(av)>=3:return P(av[1],av[2])
 return C()
if __name__=="__main__":
 sys.exit(M(sys.argv))
