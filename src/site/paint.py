"""Paint the website backdrop (docs/dusk.jpg). Needs opencv-python-headless.

  python src/site/paint.py
"""
import numpy as np,cv2
rng=np.random.default_rng(7); W,H=2000,1250
def noise(sx,sy,oct=5,seed=0):
    r=np.random.default_rng(seed); o=np.zeros((H,W),np.float32);a=1
    for i in range(oct):
        g=r.random((int(sy*2**i)+2,int(sx*2**i)+2)).astype(np.float32); o+=a*cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC);a*=.5
    return (o-o.min())/(o.max()-o.min())
Y,X=np.mgrid[0:H,0:W].astype(np.float32); y=Y/H;x=X/W
def ramp(t,st):
    p=[s[0] for s in st]; return np.stack([np.interp(t,p,[s[1][c] for s in st]) for c in range(3)],-1).astype(np.float32)
img=ramp(y+.05*(noise(3,3,3,1)-.5),[(0,(5,24,28)),(.2,(9,44,44)),(.42,(24,82,72)),(.6,(88,142,106)),(.72,(206,212,146)),(1,(218,220,156))])
glow=np.exp(-(((x-.60)/.34)**2+((y-.70)/.22)**2)); img+=glow[...,None]*np.array([34,36,14])
# cumulus built from lit puffs, back to front
def cloud(cx,base,w,h,n,seed,lit,sh):
    global img
    r=np.random.default_rng(seed); P=[]
    for _ in range(n):
        u=r.normal(0,.36); env=max(.08,1-abs(u)**1.5*1.5); v=r.random()**1.1*env
        P.append((cx+u*w,base-v*h,(.055+.13*r.random()**1.8)*h*(1.1-.4*v)))
    for px,py,rad in sorted(P,key=lambda p:p[1]):
        x0,x1,y0,y1=[int(v) for v in(max(0,px-rad-2),min(W,px+rad+2),max(0,py-rad-2),min(H,py+rad+2))]
        if x1<=x0 or y1<=y0: continue
        dx=(X[y0:y1,x0:x1]-px)/rad; dy=(Y[y0:y1,x0:x1]-py)/rad; d2=dx*dx+dy*dy
        nz=np.sqrt(np.clip(1-d2,0,1)); L=np.clip(.28+.35*nz-(-.55*dx*np.sign(W*.6-px))*.75+.3*dy,0,1)
        a=(np.clip((1-d2)*1.7,0,1)*.72)[...,None]
        c=np.array(sh)*(1-L[...,None])+np.array(lit)*L[...,None]
        img[y0:y1,x0:x1]=img[y0:y1,x0:x1]*(1-a)+c*a
cloud(330,640,620,470,330,2,(158,192,160),(18,62,58))
cloud(1640,600,640,520,370,5,(164,198,164),(16,58,56))
cloud(1010,790,900,210,260,9,(222,224,172),(66,120,98))
def ridge(base,amp,seed,col,lit=None,f=4):
    n=noise(f,1,6,seed)[H//2]; prof=(base-(n-.35)*amp)*H; m=Y>prof[None,:]
    c=np.array(col,np.float32)*np.ones((H,W,3),np.float32)
    if lit is not None:
        t=np.clip((Y-prof[None,:])/(H*.16),0,1)[...,None]; c=np.array(lit)*(1-t)+c*t
    img[m]=c[m]; return prof
ridge(.70,.22,21,(62,116,94),(112,156,116),3); ridge(.74,.20,22,(112,46,46),(158,78,66),4); ridge(.785,.18,23,(62,13,24),(112,26,34),5)
def draw_poly(pts,col,tx,ty,s,flip=1):
    p=np.array([[tx+flip*a*s,ty+b*s] for a,b in pts],np.float32); cv2.fillPoly(tmp,[np.round(p*8).astype(np.int32)],col,cv2.LINE_AA,3)
def smooth(p,n=10):
    p=np.array(p,float);N=len(p);o=[]
    for i in range(N):
        a,b,c,e=p[i-1],p[i],p[(i+1)%N],p[(i+2)%N]
        for t in np.linspace(0,1,n,endpoint=False): o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-e)*t*t+(-a+3*b-3*c+e)*t**3))
    return o
# foreground hill, high at both sides with a gap in the middle
prof=(.845+.055*np.sin(x[0]*np.pi)-.02*noise(6,1,5,31)[H//2]+.01)*H; m=Y>prof[None,:]
gt=np.clip((Y-prof[None,:])/(H*.17),0,1)[...,None]; ground=np.array([134,22,30],np.float32)*(1-gt)+np.array([30,7,11],np.float32)*gt; img[m]=ground[m]
tmp=np.clip(img,0,255).astype(np.uint8).copy()
D=(5,18,16)
# rainforest at the left and a lower treeline to the right
r=np.random.default_rng(4)
def tree(tx,ty,h,col=D):
    cv2.line(tmp,(int(tx),int(ty+30)),(int(tx+h*.04),int(ty-h*.7)),col,max(3,int(h*.035)),cv2.LINE_AA)
    for _ in range(26): 
        a=r.normal(0,.2)*h;b=r.normal(0,.06)*h;q=r.uniform(.06,.13)*h
        cv2.ellipse(tmp,(int(tx+h*.04+a),int(ty-h*.78+b)),(int(q*1.4),int(q*.8)),0,0,360,col,-1,cv2.LINE_AA)
for tx in np.linspace(-20,430,17): tree(tx,prof[int(np.clip(tx,0,W-1))]+15,r.uniform(230,560)*(1-.55*max(0,tx)/520))
for tx in np.linspace(1880,2010,5): tree(tx,prof[int(min(tx,W-1))]+15,r.uniform(160,330))
for tx in range(-10,200,14): cv2.ellipse(tmp,(tx,int(prof[max(tx,0)]-40)),(46,int(90+40*r.random())),0,0,360,D,-1,cv2.LINE_AA)
for tx in range(1890,2010,14): cv2.ellipse(tmp,(tx,int(prof[min(tx,W-1)]-30)),(34,int(70+40*r.random())),0,0,360,D,-1,cv2.LINE_AA)
G=D; D=(44,8,15)
def palm(tx,ty,h,lean):
    pts=np.array([[tx+lean*h*(t**2),ty-h*t] for t in np.linspace(0,1,20)],np.int32); cv2.polylines(tmp,[pts],False,D,7,cv2.LINE_AA); a=pts[-1]
    for ang in np.linspace(-2.9,-.2,11).tolist()+[.25,-3.35]:
        L=h*.36; q=np.array([[a[0]+np.cos(ang)*L*t,a[1]+np.sin(ang)*L*t+L*.75*t*t] for t in np.linspace(0,1,14)],np.int32)
        cv2.polylines(tmp,[q],False,D,4,cv2.LINE_AA)
        for j in range(3,14): cv2.line(tmp,tuple(int(v) for v in q[j]),(int(q[j][0]+4*np.sign(np.cos(ang))),int(q[j][1]+L*.2*(1-j/18))),D,3,cv2.LINE_AA)
palm(1800,prof[1800]+10,330,-.12); palm(1500,prof[1500]+10,215,.12)
# hut on stilts with lamp light
hx,hy=1640,prof[1640]+8
for a in(-78,-28,28,78): cv2.line(tmp,(int(hx+a),int(hy+18)),(int(hx+a),int(hy-60)),D,8,cv2.LINE_AA)
cv2.rectangle(tmp,(hx-92,int(hy-138)),(hx+92,int(hy-54)),(74,14,22),-1)
draw_poly([(-126,-128),(-62,-222),(62,-222),(126,-128)],D,hx,hy,1)
cv2.rectangle(tmp,(hx-60,int(hy-118)),(hx-22,int(hy-74)),(255,196,104),-1); cv2.rectangle(tmp,(hx+20,int(hy-122)),(hx+50,int(hy-56)),(255,176,84),-1)
cv2.line(tmp,(hx-41,int(hy-118)),(hx-41,int(hy-74)),(52,10,16),4)
cv2.line(tmp,(hx+60,int(hy-56)),(hx+100,int(hy+16)),D,5,cv2.LINE_AA)
# elephant facing right (units: body about 200 wide)
def ele(ex,ey,s,col,rim):
    body=[(-98,-96),(-88,-132),(-55,-152),(-10,-158),(30,-150),(50,-146),(66,-164),(88,-168),(106,-156),(116,-134),(121,-108),(126,-80),(128,-50),(134,-26),(148,-18),(150,-26),(158,-22),(154,-8),(138,-6),(124,-16),(115,-42),(110,-70),(104,-86),(92,-82),(78,-88),(66,-84),(40,-68),(0,-58),(-50,-60),(-84,-70)]
    legs=[[(-98,-100),(-98,-50),(-90,-26),(-92,0),(-62,0),(-60,-24),(-52,-62),(-48,-100)],[(-62,-90),(-52,-50),(-34,-28),(-30,0),(-4,0),(-8,-28),(-20,-66),(-22,-96)],[(14,-90),(10,-48),(4,-24),(0,0),(28,0),(32,-28),(42,-66),(44,-92)],[(38,-92),(44,-48),(56,-26),(58,0),(86,0),(82,-28),(76,-60),(72,-94)]]
    tail=[(-94,-118),(-108,-96),(-111,-62),(-106,-46),(-104,-62),(-101,-90),(-90,-106)]
    for off,c in((rim and(-3,-4) or(0,0),rim or col),((0,0),col)):
        for q in legs+[tail,body]: draw_poly(smooth(q),c,ex+off[0]*-1,ey+off[1],s)
    draw_poly(smooth([(56,-140),(38,-128),(30,-104),(38,-82),(54,-78),(66,-92),(72,-116),(70,-136)]),(180,42,42),ex,ey,s)
    draw_poly(smooth([(104,-88),(116,-74),(134,-70),(120,-66),(106,-74)],6),(230,226,198),ex,ey,s)
    cv2.circle(tmp,(int(ex+98*s),int(ey-132*s)),max(2,int(2.4*s)),(206,218,156),-1,cv2.LINE_AA)
before=tmp.copy()
ele(560,prof[560]+14,1.72,(150,27,33),(246,132,100)); ele(275,prof[275]+22,1.02,(118,21,28),(206,86,72))
mk=np.any(tmp!=before,2); sh=np.clip(1.08-(Y-H*.68)/(H*.21)*.62,.42,1.08)[...,None]; tmp[mk]=np.clip(tmp*sh,0,255).astype(np.uint8)[mk]
src=tmp.copy()
# oil-paint pass: strokes follow the image contours, coarse to fine
out=cv2.GaussianBlur(src,(0,0),14); 
for bw,n,ln in((34,9000,5),(17,26000,5),(9,60000,4),(5,90000,4)):
    ref=cv2.GaussianBlur(src,(0,0),bw*.35); g=cv2.cvtColor(ref,cv2.COLOR_RGB2GRAY).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),bw*.5+1)
    gx=cv2.Sobel(g,cv2.CV_32F,1,0);gy=cv2.Sobel(g,cv2.CV_32F,0,1); 
    flow=noise(4,4,3,bw)*3-1.5
    err=np.abs(ref.astype(np.int16)-out).sum(2)
    xs=rng.integers(0,W,n);ys=rng.integers(0,H,n)
    for a,b in zip(xs,ys):
        if bw<30 and err[b,a]<(16 if bw>9 else 26): continue
        c=ref[b,a].astype(int); v=int(rng.normal(0,5 if c.sum()>90 else 2)); col=tuple(int(np.clip(q+v,0,255)) for q in c)
        p=[(a,b)];px,py=float(a),float(b)
        for _ in range(ln):
            iy,ix=int(np.clip(py,0,H-1)),int(np.clip(px,0,W-1)); u,w=-gy[iy,ix],gx[iy,ix]; m_=np.hypot(u,w)
            if m_<1.2: u,w=np.cos(flow[iy,ix]),np.sin(flow[iy,ix])
            else: u,w=u/m_,w/m_
            px+=u*bw*.8;py+=w*bw*.8
            if np.abs(ref[int(np.clip(py,0,H-1)),int(np.clip(px,0,W-1))].astype(int)-c).sum()>70: break
            p.append((int(px),int(py)))
        if len(p)>1: cv2.polylines(out,[np.array(p,np.int32)],False,col,bw if bw>5 else 3,cv2.LINE_AA)
        else: cv2.circle(out,(int(a),int(b)),max(1,bw//3),col,-1,cv2.LINE_AA)
# canvas relief
L=cv2.cvtColor(out,cv2.COLOR_RGB2GRAY).astype(np.float32); e=cv2.filter2D(L,-1,np.array([[-1,-1,0],[-1,0,1],[0,1,1]],np.float32))
weave=(np.sin(X*1.6)+np.sin(Y*1.6))*1.0
o=np.clip(out+np.clip(e*.10,-9,9)[...,None]+weave[...,None],0,255).astype(np.uint8)
cv2.imwrite('docs/dusk.jpg',cv2.cvtColor(o,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,80])
