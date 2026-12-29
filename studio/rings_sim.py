"""Space Rings (look rings-space): a small 2D water physics simulation, made with Soaad on 25 Dec. Rings sink slowly, the air buttons push water jets up
from the bottom corners, rings tumble, bump off the rockets, and land when they come down flat over a nose.
A gentle hidden 'director' steers one ring per try, so the story is: near misses through the focus round,
and the last ring lands right at the end."""
import math, random, json
SW,SH=1320,820
R=38                                    # ring radius on screen
FLOOR=SH-34
RS=.78                                  # rocket scale
POLES=[dict(x=SW*.3,base=SH-46,h=300),dict(x=SW*.7,base=SH-46,h=250)]
for p in POLES:
    p['top']=p['base']-p['h']; p['nose']=p['top']-62*RS; p['body_bot']=p['top']+11*RS; p['stack']=[]
BODY_R=19*RS+2
JX=None                                 # where the air jets come from (None: the two bottom corners)
COLS=['#FF9AD1','#7FE7FF','#FFD66B','#B79AFF','#8DF0B0']
class Ring:
    def __init__(s,i,x,y,rnd):
        s.i=i; s.x=x; s.y=y; s.vx=0; s.vy=0; s.ang=rnd.uniform(-.3,.3); s.w=0; s.spin=rnd.uniform(0,6); s.ws=rnd.uniform(-1,1)
        s.col=COLS[i%len(COLS)]; s.caught=None; s.slot=0; s.flat=0
def seg_dist(px,py,ax,ay,bx,by):
    dx,dy=bx-ax,by-ay; t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy+1e-9)))
    cx,cy=ax+dx*t,ay+dy*t; return math.hypot(px-cx,py-cy),cx,cy
class Sim:
    def __init__(s,n=10,seed=3):
        for p in POLES: p['stack']=[]
        s.rnd=random.Random(seed); s.t=0
        s.rings=[Ring(i,s.rnd.uniform(90,SW-90),FLOOR-s.rnd.uniform(0,30),s.rnd) for i in range(n)]
        s.press=[0.0,0.0]; s.bubbles=[]; s.events=[]; s.target=None
    def jet(s,side,amt): s.press[side]=amt
    def step(s,dt):
        s.t+=dt; rnd=s.rnd
        for side in (0,1):
            p=s.press[side]
            if p>0 and rnd.random()<p*0.9:
                for _ in range(3):
                    jx=JX[side] if JX else (70 if side==0 else SW-70)
                    s.bubbles.append([jx+rnd.uniform(-25,25),SH-20,(1 if side==0 else -1)*rnd.uniform(20,90),-rnd.uniform(250,520),rnd.uniform(2,7),0])
        for b in s.bubbles:
            b[0]+=b[2]*dt+math.sin(s.t*8+b[4])*0.6; b[1]+=b[3]*dt; b[3]*=0.995; b[5]+=dt
        s.bubbles=[b for b in s.bubbles if b[1]>-10 and b[5]<3]
        for r in s.rings:
            if r.caught is not None:
                p=POLES[r.caught]; goal=p['base']-16-r.slot*16
                if r.y<goal: r.vy=min(r.vy+500*dt,260); r.y=min(goal,r.y+r.vy*dt)
                r.x+= (p['x']-r.x)*min(1,dt*12); r.ang*=0.8; r.flat=min(1,r.flat+dt*3); continue
            ax,ay=0,150                              # sinking slowly in water
            for side in (0,1):
                p=s.press[side]
                if p<=0: continue
                jx=JX[side] if JX else (70 if side==0 else SW-70)
                d=abs(r.x-jx); h=(SH-r.y)
                f=p*2100*math.exp(-(d/260)**2)*math.exp(-h/520)
                ay-=f; ax+=(1 if side==0 else -1)*f*.32 + rnd.uniform(-1,1)*f*.25
                r.w+=rnd.uniform(-1,1)*f*0.004*dt*60
            # the director: steer this try's ring a little (aim at the nose, or just off it)
            if s.target and s.target['ring'] is r and s.t>=s.target['t0']:
                tg=s.target; p=POLES[tg['pole']]; gx=p['x']+tg['off']
                if r.y<p['nose']+10: ax+=(gx-r.x)*6-r.vx*3
                if r.y>p['nose']-150 and s.t<tg['t0']+tg['lift'] and not tg.get('up'): ay-=520; ax+=(gx-r.x)*2.2-r.vx*.8
                if r.y<=p['nose']-150: tg['up']=True
                if r.y<p['nose']-190 and r.vy<0: ay+=900
                if tg['ok']: r.w+=(-r.ang*6-r.w*2.5)*dt
            r.vx+=ax*dt; r.vy+=ay*dt
            k=math.exp(-1.7*dt); r.vx*=k; r.vy*=k; r.w*=math.exp(-1.2*dt)
            nx,ny=r.x+r.vx*dt,r.y+r.vy*dt
            # landing: coming down over a nose, close to flat
            for pi,p in enumerate(POLES):
                if r.y<=p['nose']<ny and abs(nx-p['x'])<R-BODY_R-3 and abs(r.ang)<.55 and r.vy>0:
                    r.caught=pi; r.slot=len(p['stack']); p['stack'].append(r.i); r.vy=60
                    s.events.append((s.t,'land',pi)); break
            r.x,r.y=nx,ny; r.ang+=r.w*dt; r.ang=((r.ang+math.pi/2)%math.pi)-math.pi/2; r.spin+=r.ws*dt*(1+abs(r.vy)/120)
            if r.caught is not None: continue
            # bumping into the rockets: test both ends of the ring
            for p in POLES:
                for sgn in (-1,1):
                    ex=r.x+sgn*R*math.cos(r.ang); ey=r.y+sgn*R*math.sin(r.ang)
                    for (a,b,rad) in (((p['x'],p['nose']+8),(p['x'],p['body_bot']),BODY_R),((p['x'],p['body_bot']),(p['x'],p['base']),5)):
                        dd,cx,cy=seg_dist(ex,ey,a[0],a[1],b[0],b[1],)
                        if dd<rad:
                            nxn,nyn=(ex-cx)/(dd+1e-6),(ey-cy)/(dd+1e-6); push=rad-dd
                            r.x+=nxn*push; r.y+=nyn*push
                            vn=r.vx*nxn+r.vy*nyn
                            if vn<0:
                                r.vx-=1.5*vn*nxn; r.vy-=1.5*vn*nyn
                                r.w+=sgn*(-nyn*math.cos(r.ang)+nxn*math.sin(r.ang))*vn*0.02
                                if abs(vn)>25 and (not s.events or s.t-s.events[-1][0]>.4): s.events.append((s.t,'bump',0))
            # walls and floor
            if r.x<R: r.x=R; r.vx=abs(r.vx)*.4
            if r.x>SW-R: r.x=SW-R; r.vx=-abs(r.vx)*.4
            if r.y<R*.6: r.y=R*.6; r.vy=abs(r.vy)*.3
            if r.y>FLOOR: r.y=FLOOR; r.vy=-abs(r.vy)*.2; r.vx*=.9; r.w+=(-r.ang*3)*dt
        # rings gently push each other apart
        fr=[r for r in s.rings if r.caught is None]
        for i,a in enumerate(fr):
            for b in fr[i+1:]:
                dx,dy=b.x-a.x,b.y-a.y; d=math.hypot(dx,dy)
                if d<46 and d>0:
                    f=(46-d)*.5; a.x-=dx/d*f; a.y-=dy/d*f; b.x+=dx/d*f; b.y+=dy/d*f

    def asleep(s):
        """nothing is moving: no bubbles, no presses, rings resting"""
        if s.bubbles or any(s.press): return False
        for r in s.rings:
            if r.caught is not None:
                if r.y < POLES[r.caught]['base']-16-r.slot*16-.5: return False
            elif abs(r.vx)+abs(r.vy)>4 or r.y<FLOOR-1: return False
        return True
    def settle(s):
        """end of a busy moment: put everything exactly at rest (tiny moves only)"""
        s.bubbles=[]; s.press=[0,0]
        for r in s.rings:
            r.vx=r.vy=r.w=0
            if r.caught is not None:
                p=POLES[r.caught]; r.y=p['base']-16-r.slot*16; r.x=p['x']; r.ang=0; r.flat=1
            else: r.y=FLOOR
    def release_all(s,rnd):
        """the break's bubble reset: every ring lets go of the rockets"""
        for p in POLES: p['stack']=[]
        for r in s.rings:
            r.caught=None; r.flat=0; r.vy=-rnd.uniform(200,420); r.vx=rnd.uniform(-160,160); r.w=rnd.uniform(-3,3)
    def landed(s): return sum(len(p['stack']) for p in POLES)
