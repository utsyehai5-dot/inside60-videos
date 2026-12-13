"""ViralDecoded motion-graphics engine (cairo -> ffmpeg).
python3 engine.py <spec.py> <SHORT|LONG> <outdir> [--frames t1,t2,...] [--only i,j]
"""
import os, sys, re, json, math, random, asyncio, ssl, subprocess, importlib.util, html
import cairo, numpy as np

BG=(0.035,0.047,0.086); BG2=(0.06,0.09,0.16); CY=(0.133,0.894,1.0); YE=(1.0,0.824,0.247)
RD=(1.0,0.231,0.36); GR=(0.2,0.9,0.5); WH=(1,1,1); GY=(0.62,0.68,0.78); DK=(0.09,0.12,0.2)
FPS=30
VOICE="en-US-AndrewNeural"

# ---------------- utils
def cl(x,a=0.0,b=1.0): return max(a,min(b,x))
def eo(x): x=cl(x); return 1-(1-x)**3
def eb(x):  # ease out back
    x=cl(x); c=1.70158; return 1+(c+1)*(x-1)**3+c*(x-1)**2
def ap(lt,st,d=0.45): return eo((lt-st)/d)
def lerp(a,b,k): return a+(b-a)*k
def mix(c1,c2,k): return tuple(lerp(a,b,k) for a,b in zip(c1,c2))

class G:  # drawing context with unit scale
    def __init__(s,cr,W,H,short):
        s.cr=cr; s.W=W; s.H=H; s.short=short; s.u=W/1080 if short else H/1080
        s.cx=W/2; s.cy=H*0.42 if short else H*0.45
    def font(s,face,size):
        s.cr.select_font_face(face,0,0); s.cr.set_font_size(size*s.u)
    def tw(s,txt,face,size):
        s.font(face,size); return s.cr.text_extents(txt).x_advance
    def text(s,txt,face,size,x,y,col,a=1.0,align='c',outline=0):
        cr=s.cr; s.font(face,size); e=cr.text_extents(txt)
        xx={'c':x-e.x_advance/2,'l':x,'r':x-e.x_advance}[align]
        if outline:
            cr.move_to(xx,y); cr.text_path(txt); cr.set_source_rgba(0,0,0,0.85*a); cr.set_line_width(outline*s.u); cr.set_line_join(1); cr.stroke()
        cr.move_to(xx,y); cr.set_source_rgba(*col,a); cr.show_text(txt); cr.new_path(); return e
    def rr(s,x,y,w,h,r):
        cr=s.cr; r=min(r,h/2,w/2); cr.new_sub_path()
        cr.arc(x+w-r,y+r,r,-math.pi/2,0); cr.arc(x+w-r,y+h-r,r,0,math.pi/2); cr.arc(x+r,y+h-r,r,math.pi/2,math.pi); cr.arc(x+r,y+r,r,math.pi,1.5*math.pi); cr.close_path()
    def box(s,x,y,w,h,r,fill,a=1.0,stroke=None,lw=3,sa=1.0):
        s.rr(x,y,w,h,r); s.cr.set_source_rgba(*fill,a)
        if stroke: s.cr.fill_preserve(); s.cr.set_source_rgba(*stroke,sa); s.cr.set_line_width(lw*s.u); s.cr.stroke()
        else: s.cr.fill()
    def glow(s,x,y,r,col,a=0.35):
        g=cairo.RadialGradient(x,y,0,x,y,r); g.add_color_stop_rgba(0,*col,a); g.add_color_stop_rgba(1,*col,0)
        s.cr.set_source(g); s.cr.arc(x,y,r,0,2*math.pi); s.cr.fill()
    def push(s,x,y,sc=1.0,rot=0.0):
        s.cr.save(); s.cr.translate(x,y); s.cr.rotate(rot); s.cr.scale(sc,sc)
    def pop(s): s.cr.restore()
    def headline(s,txt,y,size=96,col=WH,a=1.0,hi=YE,maxw=None):
        """multi-word headline; words in [brackets] highlighted. auto-wrap to maxw"""
        maxw=maxw or (s.W*0.88)
        words=txt.split(); lines=[[]]
        for w in words:
            test=' '.join(x.strip('[]') for x in lines[-1]+[w])
            if s.tw(test,"Anton",size)>maxw and lines[-1]: lines.append([w])
            else: lines[-1].append(w)
        lh=size*1.12*s.u; y0=y-(len(lines)-1)*lh/2
        for i,ln in enumerate(lines):
            full=' '.join(x.strip('[]') for x in ln); x=s.W/2-s.tw(full,"Anton",size)/2
            for w in ln:
                h=w.startswith('['); ww=w.strip('[]')+' '
                s.text(ww,"Anton",size,x,y0+i*lh,hi if h else col,a,'l'); x+=s.tw(ww,"Anton",size)

# ---------------- icons
def padlock(g,x,y,sz,open_=0.0,crack=0.0,col=CY,a=1.0):
    cr=g.cr; cr.new_path(); s=sz*g.u
    cr.save(); cr.translate(x,y)
    cr.set_line_width(s*0.13); cr.set_source_rgba(*col,a); cr.set_line_cap(1)
    lift=open_*s*0.35
    cr.arc(0,-s*0.15-lift,s*0.33,math.pi,2*math.pi); cr.line_to(s*0.33,-s*0.15-lift+(0 if open_<0.5 else -s*0.1)); cr.stroke()
    cr.move_to(-s*0.33,-s*0.15-lift); cr.line_to(-s*0.33,-s*0.02); cr.stroke()
    g.rr(-s*0.5,-s*0.05,s,s*0.78,s*0.12); cr.set_source_rgba(*col,a); cr.fill()
    cr.set_source_rgba(*BG,a); cr.arc(0,s*0.27,s*0.09,0,2*math.pi); cr.fill(); cr.rectangle(-s*0.035,s*0.3,s*0.07,s*0.2); cr.fill()
    if crack>0:
        random.seed(7); cr.set_source_rgba(*RD,a); cr.set_line_width(s*0.035)
        pts=[(0,-s*0.05),(s*0.08,s*0.12),(-s*0.06,s*0.25),(s*0.1,s*0.42),(-s*0.03,s*0.6),(s*0.05,s*0.73)]
        n=int(1+crack*(len(pts)-1)); cr.move_to(*pts[0])
        for p in pts[1:n+1]: cr.line_to(*p)
        cr.stroke()
    cr.restore()

def icon(g,kind,x,y,sz,col=CY,a=1.0):
    cr=g.cr; cr.new_path(); s=sz*g.u; cr.save(); cr.translate(x,y); cr.set_source_rgba(*col,a); cr.set_line_width(s*0.08); cr.set_line_cap(1); cr.set_line_join(1)
    if kind=='bank':
        cr.move_to(-s*0.5,-s*0.15); cr.line_to(0,-s*0.48); cr.line_to(s*0.5,-s*0.15); cr.close_path(); cr.fill()
        for i in range(4): cr.rectangle(-s*0.4+i*s*0.24,-s*0.08,s*0.1,s*0.42); cr.fill()
        cr.rectangle(-s*0.5,s*0.38,s,s*0.1); cr.fill()
    elif kind=='cart':
        cr.move_to(-s*0.5,-s*0.35); cr.line_to(-s*0.32,-s*0.35); cr.line_to(-s*0.2,s*0.15); cr.line_to(s*0.38,s*0.15); cr.line_to(s*0.48,-s*0.2); cr.line_to(-s*0.27,-s*0.2); cr.stroke()
        cr.arc(-s*0.12,s*0.33,s*0.08,0,7); cr.fill(); cr.arc(s*0.3,s*0.33,s*0.08,0,7); cr.fill()
    elif kind=='download':
        cr.move_to(0,-s*0.45); cr.line_to(0,s*0.15); cr.stroke(); cr.move_to(-s*0.22,-s*0.05); cr.line_to(0,s*0.18); cr.line_to(s*0.22,-s*0.05); cr.stroke()
        cr.move_to(-s*0.45,s*0.12); cr.line_to(-s*0.45,s*0.42); cr.line_to(s*0.45,s*0.42); cr.line_to(s*0.45,s*0.12); cr.stroke()
    elif kind=='sign':
        cr.move_to(-s*0.48,s*0.25); cr.curve_to(-s*0.3,-s*0.3,-s*0.15,s*0.4,0,0); cr.curve_to(s*0.1,-s*0.2,s*0.2,s*0.3,s*0.48,s*0.05); cr.stroke()
        cr.move_to(-s*0.48,s*0.45); cr.line_to(s*0.48,s*0.45); cr.stroke()
    elif kind=='coin':
        cr.arc(0,0,s*0.45,0,7); cr.stroke(); cr.restore(); g.text("BTC","Anton",sz*0.3,x,y+sz*0.11*g.u,col,a); return
    elif kind=='chip':
        g.rr(-s*0.32,-s*0.32,s*0.64,s*0.64,s*0.06); cr.stroke()
        for i in range(4):
            o=-s*0.24+i*s*0.16
            for (x1,y1,x2,y2) in ((o,-s*0.32,o,-s*0.48),(o,s*0.32,o,s*0.48),(-s*0.32,o,-s*0.48,o),(s*0.32,o,s*0.48,o)):
                cr.move_to(x1,y1); cr.line_to(x2,y2)
        cr.stroke(); cr.rectangle(-s*0.14,-s*0.14,s*0.28,s*0.28); cr.fill()
    elif kind=='person':
        cr.arc(0,-s*0.2,s*0.2,0,7); cr.fill(); cr.arc(0,s*0.45,s*0.38,math.pi,2*math.pi); cr.fill()
    elif kind=='hospital':
        g.rr(-s*0.42,-s*0.42,s*0.84,s*0.84,s*0.1); cr.stroke(); cr.rectangle(-s*0.08,-s*0.26,s*0.16,s*0.52); cr.fill(); cr.rectangle(-s*0.26,-s*0.08,s*0.52,s*0.16); cr.fill()
    elif kind=='bolt':
        cr.move_to(s*0.1,-s*0.5); cr.line_to(-s*0.3,s*0.05); cr.line_to(-s*0.02,s*0.05); cr.line_to(-s*0.12,s*0.5); cr.line_to(s*0.3,-s*0.08); cr.line_to(s*0.02,-s*0.08); cr.close_path(); cr.fill()
    elif kind=='plane':
        cr.move_to(0,-s*0.5); cr.line_to(s*0.06,-s*0.1); cr.line_to(s*0.48,s*0.12); cr.line_to(s*0.06,s*0.05); cr.line_to(s*0.04,s*0.32); cr.line_to(s*0.16,s*0.45); cr.line_to(-s*0.16,s*0.45); cr.line_to(-s*0.04,s*0.32); cr.line_to(-s*0.06,s*0.05); cr.line_to(-s*0.48,s*0.12); cr.line_to(-s*0.06,-s*0.1); cr.close_path(); cr.fill()
    elif kind=='chat':
        g.rr(-s*0.45,-s*0.35,s*0.9,s*0.6,s*0.18); cr.fill(); cr.move_to(-s*0.2,s*0.2); cr.line_to(-s*0.32,s*0.45); cr.line_to(0,s*0.22); cr.fill()
    elif kind=='phone':
        g.rr(-s*0.25,-s*0.48,s*0.5,s*0.96,s*0.08); cr.stroke(); cr.arc(0,s*0.36,s*0.04,0,7); cr.fill()
    elif kind=='globe':
        cr.arc(0,0,s*0.45,0,7); cr.stroke(); cr.save(); cr.scale(0.45,1); cr.arc(0,0,s*0.45,0,7); cr.restore(); cr.stroke()
        cr.move_to(-s*0.45,0); cr.line_to(s*0.45,0); cr.stroke()
    elif kind=='check':
        cr.set_line_width(s*0.14); cr.move_to(-s*0.35,0); cr.line_to(-s*0.08,s*0.28); cr.line_to(s*0.4,-s*0.3); cr.stroke()
    elif kind=='x':
        cr.set_line_width(s*0.14); cr.move_to(-s*0.3,-s*0.3); cr.line_to(s*0.3,s*0.3); cr.move_to(s*0.3,-s*0.3); cr.line_to(-s*0.3,s*0.3); cr.stroke()
    elif kind=='vault':
        g.rr(-s*0.45,-s*0.45,s*0.9,s*0.9,s*0.08); cr.stroke(); cr.arc(0,0,s*0.22,0,7); cr.stroke()
        for k in range(6):
            an=k*math.pi/3; cr.move_to(math.cos(an)*s*0.22,math.sin(an)*s*0.22); cr.line_to(math.cos(an)*s*0.32,math.sin(an)*s*0.32)
        cr.stroke()
    elif kind=='update':
        cr.arc(0,0,s*0.38,-0.3,math.pi*1.6); cr.stroke(); cr.move_to(s*0.38,-s*0.32); cr.line_to(s*0.38,0.02*s); cr.line_to(s*0.08,-s*0.06); cr.stroke()
    cr.restore()

# ---------------- background
class Bg:
    def __init__(s,W,H):
        random.seed(11); s.W,s.H=W,H
        s.cols=[(random.random()*W, random.random()*H, random.uniform(20,60), random.choice("01"), random.random()) for _ in range(90)]
    def draw(s,g,t):
        cr=g.cr; W,H=s.W,s.H
        lg=cairo.LinearGradient(0,0,0,H); lg.add_color_stop_rgb(0,*BG2); lg.add_color_stop_rgb(1,*BG); cr.set_source(lg); cr.paint()
        step=90*g.u; off=(t*12*g.u)%step
        cr.set_line_width(1.2*g.u); cr.set_source_rgba(*CY,0.05)
        x=-off
        while x<W: cr.move_to(x,0); cr.line_to(x,H); x+=step
        y=-off
        while y<H: cr.move_to(0,y); cr.line_to(W,y); y+=step
        cr.stroke()
        g.font("DejaVu Sans Mono",22)
        for (x,y,sp,ch,ph) in s.cols:
            yy=(y+t*sp*g.u)%H; a=0.05+0.08*(0.5+0.5*math.sin(t*1.3+ph*6))
            cr.set_source_rgba(*CY,a); cr.move_to(x,yy); cr.show_text(ch)
        for k_,(px,py,col) in enumerate(((0.2,0.25,CY),(0.8,0.7,(0.45,0.3,1.0)))):
            ox=W*(px+0.06*math.sin(t*0.25+k_*2)); oy=H*(py+0.05*math.cos(t*0.21+k_))
            rg=cairo.RadialGradient(ox,oy,0,ox,oy,max(W,H)*0.45); rg.add_color_stop_rgba(0,*col,0.10); rg.add_color_stop_rgba(1,*col,0)
            cr.set_source(rg); cr.paint()
        vg=cairo.RadialGradient(W/2,H/2,min(W,H)*0.3,W/2,H/2,max(W,H)*0.75); vg.add_color_stop_rgba(0,0,0,0,0); vg.add_color_stop_rgba(1,0,0,0,0.55)
        cr.set_source(vg); cr.paint(); cr.new_path()

# ---------------- visuals: each f(g, b, lt, d, wt) ; wt(word)->time word spoken (or None)
V={}
def vis(name):
    def deco(f): V[name]=f; return f
    return deco

@vis('lockcrack')
def _(g,b,lt,d,wt):
    k=ap(lt,0,0.35); cx,cy=g.cx,g.cy-40*g.u
    g.glow(cx,cy,420*g.u,RD if lt>0.6 else CY,0.22*k)
    sh=(math.sin(lt*60)*6*g.u)*cl((lt-0.6)*3)*cl((1.6-lt)*2)
    padlock(g,cx+sh,cy-30*g.u,330*(0.75+0.25*eb(lt/0.4)),open_=0,crack=cl((lt-0.5)/0.8),col=mix(CY,RD,cl((lt-0.6)*2)))
    g.headline(b.get('head',''),cy+340*g.u,120,WH,1.0)

@vis('quote')
def _(g,b,lt,d,wt):
    k=ap(lt,0); w=g.W*0.84; h=420*g.u; x=g.cx-w/2; y=g.cy-h/2+ (1-k)*60*g.u
    g.box(x,y,w,h,36*g.u,DK,0.92*k,CY,4,0.8*k)
    g.text("“","Anton",260,x+70*g.u,y+230*g.u,CY,0.35*k,'l')
    g.text(b['q'],"Anton",120 if g.short else 130,g.cx,y+h*0.52,YE,ap(lt,0.25),'c')
    g.text(b['who'],"Inter Black",40,g.cx,y+h*0.74,WH,ap(lt,0.45))
    g.text(b.get('sub',''),"Inter",34,g.cx,y+h*0.87,GY,ap(lt,0.6))

@vis('factor')
def _(g,b,lt,d,wt):
    big="8,247,203,991,104,627,…"
    k=ap(lt,0); g.text("FACTORING","Anton",130,g.cx,g.cy-170*g.u,WH,k)
    n=int(cl(lt/1.2)*len(big)); g.text(big[:n],"DejaVu Sans Mono",64 if g.short else 72,g.cx,g.cy,CY,1)
    t2=ap(lt,1.3); g.text("= ?  ×  ?","Anton",120,g.cx,g.cy+170*g.u,YE,t2)
    g.text("find the two secret primes","Inter",38,g.cx,g.cy+240*g.u,GY,ap(lt,1.6))

@vis('mult')
def _(g,b,lt,d,wt):
    back=b.get('mode')=='back'; s=150 if g.short else 170; y=g.cy+30*g.u
    if not back:
        g.text(b['a'],"Anton",s,g.cx-280*g.u,y,CY,ap(lt,0)); g.text("×","Anton",s*0.8,g.cx-110*g.u,y,WH,ap(lt,0.25))
        g.text(b['b'],"Anton",s,g.cx+60*g.u,y,CY,ap(lt,0.4))
        k=ap(lt,max(0.9,(wt('get') or 1.6)-0.2)); g.text("=  "+b['c'],"Anton",s,g.cx,y+190*g.u,YE,k)
        g.text("EASY","Inter Black",44,g.cx,y-200*g.u,GR,ap(lt,(wt('Easy') or d-1.2)-0.1))
        if g.short:
            k2=ap(lt,d*0.55); g.text("← BACKWARDS?","Anton",90,g.cx,y+360*g.u,RD,k2)
    else:
        g.text(b['c'],"Anton",s*1.2,g.cx,y-60*g.u,YE,ap(lt,0))
        sp=lt*14; cand=["2 × 1,617?","7 × 462?","11 × 294?","13 × 249?","17 × 190?","29 × 111?","37 × 87?","43 × 75?"]
        solved=lt>d*0.72
        txt=("61 × 53" if solved else cand[int(sp)%len(cand)])
        g.text(txt,"Anton",s*0.8,g.cx,y+150*g.u,GR if solved else RD,ap(lt,0.3))
        g.text("MUCH HARDER","Inter Black",44,g.cx,y-250*g.u,RD,ap(lt,0.5))

@vis('network')
def _(g,b,lt,d,wt):
    random.seed(4); n=14; R=380*g.u if g.short else 400*g.u; cr=g.cr
    pts=[(g.cx+math.cos(i/n*6.283)*R*(0.75+0.25*random.random()), g.cy+math.sin(i/n*6.283)*R*(0.62 if not g.short else 0.9)*(0.75+0.25*random.random())) for i in range(n)]
    cr.set_line_width(2.5*g.u)
    for i,p in enumerate(pts):
        k=ap(lt,i*0.05); cr.set_source_rgba(*CY,0.35*k); cr.move_to(g.cx,g.cy); cr.line_to(*p); cr.stroke()
        q=pts[(i+3)%n]; cr.set_source_rgba(*CY,0.15*k); cr.move_to(*p); cr.line_to(*q); cr.stroke()
        # packet
        f=(lt*0.7+i*0.13)%1; cr.set_source_rgba(*YE,0.9*k); cr.arc(lerp(g.cx,p[0],f),lerp(g.cy,p[1],f),6*g.u,0,7); cr.fill()
        padlock(g,p[0],p[1],48,col=CY,a=k)
    g.glow(g.cx,g.cy,200*g.u,CY,0.3)
    k=ap(lt,0.1); g.box(g.cx-140*g.u,g.cy-80*g.u,280*g.u,160*g.u,30*g.u,DK,0.95*k,YE,4,k)
    g.text("RSA","Anton",110,g.cx,g.cy+40*g.u,YE,k)

@vis('bars')
def _(g,b,lt,d,wt):
    st=b.get('stage',1); cr=g.cr
    rows=[("2020","829",829,GY),("SEP 3","862",862,CY),("SEP 19","896",896,YE)]
    if st>=2: rows.append(("YOUR KEY","2,048",2048,RD))
    maxv=2048 if st>=2 else 950
    left=g.W*(0.25 if g.short else 0.24); right=g.W*0.9; full=right-left
    h=(100 if g.short else 90)*g.u; gap=(60 if g.short else 40)*g.u; tot=len(rows)*h+(len(rows)-1)*gap; y0=g.cy-tot/2
    title="PUBLIC FACTORING RECORD (BITS)" if st<2 else "RECORD vs. A STANDARD KEY"
    g.text(title,"Inter Black",40,g.cx,y0-60*g.u,WH,ap(lt,0))
    for i,(lab,txt,v,col) in enumerate(rows):
        delay=i*0.35 if st<2 else (0 if i<3 else 0.4)
        k=ap(lt,delay,0.9); y=y0+i*(h+gap)
        g.text(lab,"Inter Black",34,left-24*g.u,y+h*0.62,GY,ap(lt,delay),'r')
        g.box(left,y,full,h,14*g.u,(1,1,1),0.06)
        w=max(h*0.3,full*(v/maxv)*k); g.box(left,y,w,h,14*g.u,col,0.95)
        g.text(txt,"Anton",62,left+w-16*g.u if w>220*g.u else left+w+16*g.u,y+h*0.74,BG if w>220*g.u else WH,ap(lt,delay+0.3),'r' if w>220*g.u else 'l')
    if st>=2:
        k=ap(lt,1.4); y=y0+tot+80*g.u
        g.text("AGE OF THE UNIVERSE+","Anton",76,g.cx,y+10*g.u,RD,k) if g.short else g.text("still out of reach with today's math","Inter Black",40,g.cx,y,RD,k)

@vis('stamp')
def _(g,b,lt,d,wt):
    padlock(g,g.cx,g.cy-30*g.u,300,col=CY,a=0.5)
    k=cl(lt/0.25); sc=lerp(2.2,1.0,eo(k)); g.push(g.cx,g.cy,sc,-0.12); cr=g.cr
    w=760*g.u; h=170*g.u; g.cr.set_line_width(12*g.u)
    g.rr(-w/2,-h/2,w,h,20*g.u); cr.set_source_rgba(*RD,k); cr.stroke()
    g.text(b['stamp'],"Anton",120,0,48*g.u,RD,k); g.pop()
    if g.short: g.text("NOT YET.","Anton",110,g.cx,g.cy+300*g.u,YE,ap(lt,(wt('Not') or 2.5)-0.1))

@vis('loop')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.glow(g.cx,g.cy,400*g.u,RD,0.2*k)
    padlock(g,g.cx,g.cy-40*g.u,260,crack=0.2,col=mix(CY,RD,0.5),a=k)
    g.headline("DID AI BREAK IT?",g.cy+260*g.u,110,WH,k)

@vis('icons')
def _(g,b,lt,d,wt):
    items=[('bank','BANKING','Banking'),('cart','SHOPPING','Shopping'),('download','UPDATES','updates'),('sign','SIGNATURES','signatures')]
    cols=2 if g.short else 4; sp=(420 if g.short else 400)*g.u
    for i,(ic,lab,w) in enumerate(items):
        st=(wt(w) or i*0.6)-0.15; k=eb((lt-st)/0.4) if lt>st else 0
        c=i%cols; r=i//cols; nr=math.ceil(len(items)/cols)
        x=g.cx+(c-(cols-1)/2)*sp; y=g.cy+(r-(nr-1)/2)*sp*0.95
        if k<=0: continue
        g.box(x-150*g.u,y-150*g.u,300*g.u,300*g.u,40*g.u,DK,0.9,CY,3,0.6)
        icon(g,ic,x,y-25*g.u,140*k,CY); g.text(lab,"Inter Black",34,x,y+105*g.u,WH)
        padlock(g,x+110*g.u,y-110*g.u,60,col=YE)

@vis('split3')
def _(g,b,lt,d,wt):
    items=[("REAL",GR,'real'),("RUMOR",RD,'rumor'),("FOR YOU",YE,'you')]
    for i,(lab,col,w) in enumerate(items):
        st=(wt(w) or i*0.8)-0.15; k=ap(lt,st,0.35)
        if g.short: x=g.cx; y=g.cy-260*g.u+i*260*g.u
        else: x=g.cx+(i-1)*560*g.u; y=g.cy
        g.box(x-230*g.u,y-95*g.u,460*g.u,190*g.u,30*g.u,col,0.15*k,col,5,k)
        g.text(lab,"Anton",100,x,y+38*g.u,col,k)

@vis('chapter')
def _(g,b,lt,d,wt):
    k=ap(lt,0,0.5); cr=g.cr
    g.text(b['n'],"Anton",110,g.cx,g.cy-110*g.u,CY,k)
    w=g.tw(b['head'],"Anton",130)+120*g.u
    cr.set_source_rgba(*YE,k); cr.rectangle(g.cx-w/2*k,g.cy+110*g.u,w*k,10*g.u); cr.fill()
    g.text(b['head'],"Anton",130,g.cx,g.cy+60*g.u,WH,ap(lt,0.15))

@vis('viral')
def _(g,b,lt,d,wt):
    random.seed(9); cr=g.cr
    for i in range(18):
        st=i*0.12; k=ap(lt,st,0.3)
        if k<=0: continue
        x=g.W*(0.12+0.76*random.random()); y=g.cy+(random.random()-0.5)*(820 if g.short else 600)*g.u
        w=330*g.u; h=90*g.u
        g.box(x-w/2,y-h/2,w,h,20*g.u,DK,0.95*k,CY,2,0.5*k)
        cr.set_source_rgba(*CY,k); cr.arc(x-w/2+45*g.u,y,24*g.u,0,7); cr.fill()
        cr.set_source_rgba(*GY,0.8*k); cr.rectangle(x-w/2+85*g.u,y-22*g.u,200*g.u,12*g.u); cr.fill(); cr.rectangle(x-w/2+85*g.u,y+6*g.u,140*g.u,12*g.u); cr.fill()
    vv=int(eo(lt/max(1,d-0.5))*48)
    g.box(g.cx-260*g.u,g.cy-90*g.u,520*g.u,180*g.u,30*g.u,RD,0.95*ap(lt,0.6))
    g.text("ENCRYPTION","Anton",56,g.cx,g.cy-12*g.u,WH,ap(lt,0.6)); g.text("TRENDING ↑","Anton",56,g.cx,g.cy+58*g.u,YE,ap(lt,0.8))

@vis('coinfear')
def _(g,b,lt,d,wt):
    k=eb(lt/0.45) if lt>0 else 0; cr=g.cr
    icon(g,'coin',g.cx-(0 if g.short else 220)*g.u,g.cy-(120 if g.short else 0)*g.u,300*k,YE)
    # falling chart
    x0=g.cx+(-260 if g.short else 60)*g.u; y0=g.cy+(170 if g.short else -120)*g.u; w=520*g.u; h=240*g.u
    pts=[(0,0.2),(0.15,0.3),(0.3,0.25),(0.45,0.45),(0.6,0.4),(0.75,0.7),(0.9,0.8),(1,0.95)]
    n=cl((lt-0.4)/1.5); cr.set_line_width(8*g.u); cr.set_source_rgb(*RD); cr.move_to(x0,y0+h*0.2)
    for (px,py) in pts:
        if px>n: break
        cr.line_to(x0+px*w,y0+py*h)
    cr.stroke()
    g.text("WALLETS USE ENCRYPTION TOO","Inter Black",36,g.cx,g.H*(0.62 if g.short else 0.72),WH,ap(lt,0.8))

@vis('risklist')
def _(g,b,lt,d,wt):
    items=[("RSA","rumored",RD),("ELLIPTIC CURVE","rumored",RD),("LATTICE (POST-QUANTUM)","rumored",YE)]
    for i,(a,s_,col) in enumerate(items):
        k=ap(lt,0.3+i*0.6); y=g.cy-200*g.u+i*200*g.u; w=(900 if g.short else 1100)*g.u
        g.box(g.cx-w/2,y-70*g.u,w*k,140*g.u,24*g.u,DK,0.95,col,3,k)
        if k>0.5:
            g.text(a,"Anton",62,g.cx-w/2+40*g.u,y+22*g.u,WH,k,'l'); g.text("? "+s_.upper(),"Inter Black",34,g.cx+w/2-40*g.u,y+14*g.u,col,k,'r')

@vis('keys')
def _(g,b,lt,d,wt):
    st=b['stage']; cr=g.cr
    k=ap(lt,0)
    xL=g.cx-(0 if g.short else 300)*g.u; yL=g.cy-(230 if g.short else 0)*g.u
    xR=g.cx+(0 if g.short else 300)*g.u; yR=g.cy+(230 if g.short else 0)*g.u
    g.box(xL-260*g.u,yL-150*g.u,520*g.u,300*g.u,36*g.u,DK,0.95,CY,4,1 if st==1 else 0.35)
    g.text("PUBLIC KEY","Inter Black",40,xL,yL-70*g.u,CY,1 if st==1 else 0.4); g.text("3,233","Anton",110,xL,yL+70*g.u,WH,1 if st==1 else 0.4)
    k2=ap(lt,0.2) if st==2 else 0.25
    g.box(xR-260*g.u,yR-150*g.u,520*g.u,300*g.u,36*g.u,DK,0.95,YE,4,k2)
    g.text("PRIVATE KEY","Inter Black",40,xR,yR-70*g.u,YE,k2); g.text("61 × 53" if st==2 else "? × ?","Anton",110,xR,yR+70*g.u,WH,k2)
    if st==1:
        g.text("anyone can lock","Inter",36,xL,yL+200*g.u,GY,ap(lt,0.6))
    else:
        padlock(g,xR+(0 if g.short else 0),yR+(260 if g.short else 260)*g.u,90,open_=ap(lt,1.0),col=YE)

@vis('digits')
def _(g,b,lt,d,wt):
    random.seed(1); cr=g.cr; g.font("DejaVu Sans Mono",30 if g.short else 26)
    cols=30 if g.short else 66; rows=21 if g.short else 10; ch=g.cr.text_extents("0").x_advance*1.05
    tot=617; shown=int(cl(lt/max(0.8,d*0.6))*tot); x0=g.cx-cols*ch/2; y0=g.cy-rows*44*g.u/2
    s="".join(random.choice("0123456789") for _ in range(tot))
    for i in range(min(shown,cols*rows)):
        r,c=divmod(i,cols); cr.set_source_rgba(*CY,0.85); cr.move_to(x0+c*ch,y0+r*44*g.u); cr.show_text(s[i])
    k=ap(lt,0.3); g.box(g.cx-300*g.u,g.cy-110*g.u,600*g.u,220*g.u,30*g.u,BG,0.92*k,YE,5,k)
    g.text(f"{min(tot,max(4,int(tot*cl(lt/max(0.8,d*0.6))))):,}","Anton",120,g.cx,g.cy+30*g.u,YE,k); g.text("DIGITS","Inter Black",40,g.cx,g.cy+85*g.u,WH,k)

@vis('universe')
def _(g,b,lt,d,wt):
    random.seed(5); cr=g.cr
    for i in range(160):
        x=random.random()*g.W; y=random.random()*g.H; a=0.3+0.7*random.random()
        cr.set_source_rgba(1,1,1,a*ap(lt,0)*(0.6+0.4*math.sin(lt*2+i))); cr.arc(x,y,random.uniform(1,3)*g.u,0,7); cr.fill()
    g.glow(g.cx,g.cy,500*g.u,(0.5,0.3,1.0),0.25)
    yrs=int(eo(lt/max(1,d-0.8))*13.8*10)/10
    g.text(f"{yrs:.1f}B","Anton",200,g.cx,g.cy+40*g.u,WH,ap(lt,0)); g.text("YEARS: AGE OF THE UNIVERSE","Inter Black",40,g.cx,g.cy+120*g.u,GY,ap(lt,0.2))
    g.text("STILL NOT ENOUGH","Anton",90,g.cx,g.cy+260*g.u,RD,ap(lt,d*0.6))

@vis('browser')
def _(g,b,lt,d,wt):
    k=ap(lt,0); w=(900 if g.short else 1200)*g.u; h=560*g.u; x=g.cx-w/2; y=g.cy-h/2
    g.box(x,y,w,h,30*g.u,DK,0.95*k,GY,3,0.6*k)
    g.box(x+30*g.u,y+30*g.u,w-60*g.u,80*g.u,40*g.u,(1,1,1),0.08*k)
    padlock(g,x+80*g.u,y+70*g.u,46,col=GR,a=ap(lt,0.5)); g.text("https://yourbank.example","Inter",36,x+120*g.u,y+84*g.u,WH,k,'l')
    # cert
    k2=ap(lt,1.2); g.box(g.cx-260*g.u,y+170*g.u,520*g.u,300*g.u,24*g.u,BG,0.95*k2,GR,4,k2)
    g.text("CERTIFICATE","Inter Black",36,g.cx,y+230*g.u,GR,k2); icon(g,'sign',g.cx,y+330*g.u,140,WH,k2)
    g.text("REAL SITE","Anton",60,g.cx,y+440*g.u,GR,ap(lt,(wt('real') or 2.5)-0.1))

@vis('trust')
def _(g,b,lt,d,wt):
    k=ap(lt,0)
    g.text("PROVEN SAFE?","Anton",120,g.cx,g.cy-130*g.u,WH,k)
    icon(g,'x',g.cx,g.cy+40*g.u,180,RD,ap(lt,(wt('proven') or 1)-0.1))
    g.text("just never cracked… yet","Anton",80,g.cx,g.cy+250*g.u,YE,ap(lt,(wt('trusted') or d*0.6)-0.1))

@vis('timeline')
def _(g,b,lt,d,wt):
    st=b['stage']; cr=g.cr
    ev=[("1991","Challenge begins",GY),("2020","829 bits",CY),("6.5 YEARS","no new record",GY),("SEP 3 2026","862 bits · AI agents",YE)]
    if g.short:
        x=g.W*0.22; y0=g.cy-420*g.u; L=840*g.u
        cr.set_source_rgba(*CY,0.5); cr.set_line_width(6*g.u); cr.move_to(x,y0); cr.line_to(x,y0+L*ap(lt,0,0.8)); cr.stroke()
        for i,(a,s_,col) in enumerate(ev):
            if i>st: continue
            k=ap(lt,0 if i<st else 0.2); y=y0+i*L/3.2
            cr.set_source_rgba(*col,k); cr.arc(x,y,22*g.u,0,7); cr.fill()
            g.text(a,"Anton",70,x+60*g.u,y+10*g.u,col,k,'l'); g.text(s_,"Inter Black",36,x+60*g.u,y+62*g.u,WH,k,'l')
    else:
        y=g.cy; x0=g.W*0.12; L=g.W*0.76
        cr.set_source_rgba(*CY,0.5); cr.set_line_width(6*g.u); cr.move_to(x0,y); cr.line_to(x0+L*ap(lt,0,0.8),y); cr.stroke()
        for i,(a,s_,col) in enumerate(ev):
            if i>st: continue
            k=ap(lt,0 if i<st else 0.2); x=x0+i*L/3
            cr.set_source_rgba(*col,k); cr.arc(x,y,22*g.u,0,7); cr.fill()
            up=-1 if i%2==0 else 1
            if up<0: g.text(a,"Anton",68,x,y-110*g.u,col,k); g.text(s_,"Inter Black",32,x,y-60*g.u,WH,k)
            else: g.text(a,"Anton",68,x,y+110*g.u,col,k); g.text(s_,"Inter Black",32,x,y+160*g.u,WH,k)


@vis('gpus')
def _(g,b,lt,d,wt):
    cr=g.cr; cols=64; rows=32; cell=(12 if g.short else 13)*g.u; gp=3*g.u
    tw=cols*(cell+gp); th=rows*(cell+gp); x0=g.cx-tw/2; y0=g.cy-th/2-(60 if g.short else 30)*g.u
    random.seed(2); order=list(range(cols*rows)); random.shuffle(order); rank={v:i for i,v in enumerate(order)}
    on=int(cl((lt-0.3)/max(1,d*0.7))*cols*rows)
    for r in range(rows):
        for c in range(cols):
            i=r*cols+c; lit=rank[i]<on
            cr.set_source_rgba(*(YE if lit else CY),0.95 if lit else 0.12); cr.rectangle(x0+c*(cell+gp),y0+r*(cell+gp),cell,cell); cr.fill()
    g.text(f"{min(2048,on):,} GPUs","Anton",110,g.cx,y0+th+140*g.u,YE,ap(lt,0.2))
    g.text("RSA-896 · 896 BITS","Inter Black",40,g.cx,y0-40*g.u,WH,ap(lt,0))

@vis('stat')
def _(g,b,lt,d,wt):
    k=eb(lt/0.45) if lt>0 else 0; g.glow(g.cx,g.cy,450*g.u,YE,0.18)
    g.push(g.cx,g.cy-20*g.u,max(0.01,k)); g.text(b['big'],"Anton",230,0,60*g.u,YE); g.pop()
    g.text(b['unit'],"Anton",70,g.cx,g.cy+150*g.u,WH,ap(lt,0.3))
    g.headline(b['sub'],g.cy+260*g.u,40,GY,ap(lt,0.6),maxw=g.W*0.8) if False else g.text(b['sub'],"Inter",34 if g.short else 38,g.cx,g.cy+235*g.u,GY,ap(lt,0.6))

@vis('oldmath')
def _(g,b,lt,d,wt):
    k=ap(lt,0); w=(860 if g.short else 900)*g.u
    g.box(g.cx-w/2,g.cy-260*g.u,w,180*g.u,30*g.u,DK,0.95*k,GY,3,k)
    g.text("SAME OLD METHOD","Anton",80,g.cx,g.cy-145*g.u,WH,k)
    k2=ap(lt,0.9); g.text("+","Anton",100,g.cx,g.cy+10*g.u,CY,k2)
    k3=ap(lt,1.3); g.box(g.cx-w/2,g.cy+60*g.u,w,180*g.u,30*g.u,DK,0.95*k3,YE,3,k3)
    g.text("FASTER CODE, MORE CHIPS","Anton",70 if g.short else 76,g.cx,g.cy+175*g.u,YE,k3)
    g.text("NEW MATH?  NO","Anton",80,g.cx,g.cy+360*g.u,RD,ap(lt,(wt('new') or 0.6)))

@vis('curve')
def _(g,b,lt,d,wt):
    st=b['stage']; cr=g.cr; w=(860 if g.short else 1100)*g.u; h=(720 if g.short else 560)*g.u; x0=g.cx-w/2; y0=g.cy+h/2
    cr.set_source_rgba(*GY,0.8); cr.set_line_width(4*g.u); cr.move_to(x0,y0-h); cr.line_to(x0,y0); cr.line_to(x0+w,y0); cr.stroke()
    g.text("KEY SIZE →","Inter Black",32,x0+w,y0+50*g.u,GY,1,'r'); g.text("TIME","Inter Black",32,x0,y0-h-20*g.u,GY,1,'l')
    def draw(fn,col,k,lab):
        cr.set_source_rgba(*col,1); cr.set_line_width(9*g.u); cr.move_to(x0,y0)
        N=80
        for i in range(int(N*k)+1):
            x=i/N; y=min(1.05,fn(x)); cr.line_to(x0+x*w,y0-y*h)
        cr.stroke()
        if k>0.95: g.text(lab,"Anton",56,x0+w*0.98,y0-min(1.0,fn(0.98))*h-20*g.u if fn(0.98)<1 else y0-h+50*g.u,col,1,'r')
    k1=ap(lt,0,1.4) if st==1 else 1
    draw(lambda x:(math.exp(6*x)-1)/(math.exp(6*0.8)-1),RD,k1,"TODAY: EXPLOSIVE")
    if st==2: draw(lambda x:0.25*x*x+0.1*x,GR,ap(lt,0.3,1.4),"RUMORED: GENTLE")

@vis('quantum')
def _(g,b,lt,d,wt):
    cr=g.cr; k=ap(lt,0); cx,cy=g.cx,g.cy-30*g.u
    for i in range(5):
        r=(90+i*60)*g.u; cr.set_source_rgba(*CY,(0.5-i*0.08)*k); cr.set_line_width(4*g.u); cr.arc(cx,cy,r,0,7); cr.stroke()
    for i in range(6):
        an=lt*1.5+i*1.05; r=(150+(i%3)*60)*g.u; cr.set_source_rgba(*YE,k); cr.arc(cx+math.cos(an)*r,cy+math.sin(an)*r,12*g.u,0,7); cr.fill()
    g.text("SHOR'S ALGORITHM","Anton",90,cx,cy-360*g.u if g.short else cy-330*g.u,WH,k)
    k2=ap(lt,(wt('quantum') or d*0.5)-0.1)
    g.box(g.cx-330*g.u,cy+300*g.u,660*g.u,120*g.u,24*g.u,RD,0.18*k2,RD,4,k2)
    g.text("NEEDS A QUANTUM COMPUTER","Inter Black",36,g.cx,cy+372*g.u,RD,k2)

def clockface(g,cx,cy,r,ang,col,k):
    cr=g.cr; cr.new_path(); cr.set_source_rgba(*col,k); cr.set_line_width(10*g.u); cr.arc(cx,cy,r,0,7); cr.stroke()
    for i in range(12):
        a=i/12*6.283; cr.move_to(cx+math.cos(a)*r*0.82,cy+math.sin(a)*r*0.82); cr.line_to(cx+math.cos(a)*r*0.92,cy+math.sin(a)*r*0.92)
    cr.set_line_width(6*g.u); cr.stroke()
    cr.set_line_width(12*g.u); cr.move_to(cx,cy); cr.line_to(cx+math.cos(ang-1.57)*r*0.7,cy+math.sin(ang-1.57)*r*0.7); cr.stroke()

@vis('clock')
def _(g,b,lt,d,wt):
    k=ap(lt,0); clockface(g,g.cx,g.cy-60*g.u,230*g.u,lt*0.6,CY,k)
    g.text("NORMAL COMPUTERS","Anton",80,g.cx,g.cy+270*g.u,YE,ap(lt,(wt('normal') or 1)-0.1))
    g.text("before quantum arrives","Inter Black",40,g.cx,g.cy+340*g.u,WH,ap(lt,(wt('before') or 2)-0.1))

@vis('clock2')
def _(g,b,lt,d,wt):
    t0=(wt('jumped') or d*0.7)-0.2; jump=ap(lt,t0,0.5)
    r=(230 if g.short else 170)*g.u
    clockface(g,g.cx,g.cy-110*g.u,r,0.3+jump*3.5+math.sin(lt*40)*0.03*jump,mix(CY,RD,jump),1)
    g.text("Q-DAY SOONER?","Anton",110,g.cx,g.cy-110*g.u+r+150*g.u,WH,ap(lt,0))

@vis('vault')
def _(g,b,lt,d,wt):
    k=eb(lt/0.45) if lt>0 else 0; icon(g,'vault',g.cx,g.cy-60*g.u,340*k,CY)
    g.text("NOT RELEASED","Anton",100,g.cx,g.cy+230*g.u,RD,ap(lt,(wt('releasing') or 1)-0.1))

@vis('harvest')
def _(g,b,lt,d,wt):
    cr=g.cr; random.seed(3)
    bx=g.cx; by=g.cy+120*g.u
    g.box(bx-220*g.u,by-140*g.u,440*g.u,280*g.u,30*g.u,DK,0.95,YE,4,1)
    g.text("STORED","Anton",70,bx,by+25*g.u,YE)
    for i in range(14):
        f=((lt*0.6+i/14)%1); sx=g.W*(0.1+0.8*((i*37)%14)/14); sy=g.cy-460*g.u
        x=lerp(sx,bx,f); y=lerp(sy,by,f); padlock(g,x,y,50*(1-f*0.5),col=CY,a=(1-f))
    g.text("HARVEST NOW","Anton",80,g.cx,g.cy-300*g.u if not g.short else g.cy-330*g.u,WH,ap(lt,(wt('harvest') or 2)-0.1))
    g.text("DECRYPT LATER","Anton",80,g.cx,by+250*g.u,RD,ap(lt,(wt('decrypt') or 3)-0.1))

@vis('aes')
def _(g,b,lt,d,wt):
    st=b['stage']; cr=g.cr; n=10; w=(80 if g.short else 100)*g.u; gp=14*g.u; tot=n*w+(n-1)*gp; x0=g.cx-tot/2
    g.text("AES","Anton",140,g.cx,g.cy-170*g.u,WH,ap(lt,0)); g.text("10 ROUNDS","Inter Black",36,g.cx,g.cy-110*g.u,GY,ap(lt,0.1))
    for i in range(n):
        k=ap(lt,0.1+i*0.06); weak=i<7
        col=(RD if weak else GR) if st==2 else (YE if weak else (0.3,0.35,0.45))
        g.box(x0+i*(w+gp),g.cy-40*g.u,w,200*g.u,12*g.u,col,0.9*k)
        g.text(str(i+1),"Anton",44,x0+i*(w+gp)+w/2,g.cy+80*g.u,BG,k)
    if st==1: g.text("WEAKENED: 7 ROUNDS","Anton",70,g.cx,g.cy+290*g.u,YE,ap(lt,1))
    else:
        g.text("FULL AES: NOT AFFECTED","Anton",70,g.cx,g.cy+290*g.u,GR,ap(lt,(wt('full') or 1.5)-0.1))

@vis('weak1024')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.text("1,024-BIT RSA","Anton",120,g.cx,g.cy-120*g.u,WH,k)
    for i in range(2):
        x=g.cx+(i-0.5)*360*g.u; k2=eb((lt-1-i*0.5)/0.4) if lt>1+i*0.5 else 0
        g.push(x,g.cy+90*g.u,max(0.01,k2)); g.box(-140*g.u,-80*g.u,280*g.u,160*g.u,24*g.u,RD,0.2,RD,4,1); g.text(f"WEAKNESS {i+1}","Anton",48,0,18*g.u,RD); g.pop()
    g.text("found by AI agents (human-supervised)","Inter",34,g.cx,g.cy+260*g.u,GY,ap(lt,0.8))

@vis('probe')
def _(g,b,lt,d,wt):
    cr=g.cr; padlock(g,g.cx,g.cy-30*g.u,300,col=CY)
    for i in range(3):
        an=lt*1.2+i*2.09; r=300*g.u; x=g.cx+math.cos(an)*r; y=g.cy-30*g.u+math.sin(an)*r*0.8
        cr.set_source_rgba(*YE,0.9); cr.arc(x,y,22*g.u,0,7); cr.fill(); cr.set_line_width(3*g.u); cr.set_source_rgba(*YE,0.4); cr.move_to(x,y); cr.line_to(g.cx,g.cy-30*g.u); cr.stroke()
    g.text("NOT BROKEN","Anton",90,g.cx,g.cy+290*g.u,GR,ap(lt,0)); g.text("BUT BEING PROBED","Anton",90,g.cx,g.cy+400*g.u,YE,ap(lt,(wt('probing') or 2)-0.1))

@vis('mathflood')
def _(g,b,lt,d,wt):
    random.seed(8); syms=["∫","∑","π","√","∂","∞","λ","≤","∈","≠"]
    for i in range(60):
        st=i*0.04; k=ap(lt,st,0.3)
        x=g.W*random.random(); y=g.H*(0.1+0.75*random.random())
        g.text(random.choice(syms),"DejaVu Sans",random.uniform(40,90),x,y,CY,0.35*k)
    n=int(eo(lt/max(1,d*0.5))*400); g.text(f"{n}+","Anton",230,g.cx,g.cy+40*g.u,YE,ap(lt,0)); g.text("MATH RESULTS","Anton",80,g.cx,g.cy+150*g.u,WH,ap(lt,0.2))

@vis('people21')
def _(g,b,lt,d,wt):
    cols=7; rows=3; sp=(120 if g.short else 130)*g.u
    for i in range(21):
        r,c=divmod(i,cols); k=eb((lt-i*0.05)/0.35) if lt>i*0.05 else 0
        icon(g,'person',g.cx+(c-(cols-1)/2)*sp,g.cy-150*g.u+r*sp*1.1,90*k,CY)
    g.text("21 CRYPTOGRAPHERS","Anton",90,g.cx,g.cy+260*g.u,WH,ap(lt,0.6)); g.text("STANFORD · MIT · JOHNS HOPKINS","Inter Black",34,g.cx,g.cy+330*g.u,YE,ap(lt,(wt('Stanford') or 1.5)-0.1))

@vis('coin')
def _(g,b,lt,d,wt):
    k=ap(lt,0); icon(g,'coin',g.cx,g.cy-120*g.u,260,YE,k)
    g.text("NO EVIDENCE OF AN IMMEDIATE THREAT","Inter Black",36 if g.short else 44,g.cx,g.cy+110*g.u,GR,ap(lt,(wt('evidence') or 1)-0.2))
    g.text("BITCOIN USES NO RSA","Anton",90,g.cx,g.cy+260*g.u,WH,ap(lt,(wt('Bitcoin') or 3)-0.1))

@vis('pq')
def _(g,b,lt,d,wt):
    cr=g.cr; k=ap(lt,0)
    y=g.cy; x0=g.W*0.12; x1=g.W*0.88
    cr.set_line_width(5*g.u); cr.set_source_rgba(*CY,0.4*k); cr.move_to(x0,y); cr.line_to(x1,y); cr.stroke()
    icon(g,'phone',x0,y,160,WH,k); icon(g,'globe',x1,y,170,WH,k)
    for i in range(5):
        f=(lt*0.5+i/5)%1; x=lerp(x0+80*g.u,x1-90*g.u,f); padlock(g,x,y-10*g.u,52,col=GR)
    g.text("POST-QUANTUM","Anton",100,g.cx,y-200*g.u,GR,ap(lt,(wt('post-quantum') or 1)-0.2)); g.text("no factoring needed","Inter Black",40,g.cx,y+180*g.u,WH,ap(lt,1.5))

@vis('apps')
def _(g,b,lt,d,wt):
    for i,(lab) in enumerate(["iMessage","WhatsApp"]):
        x=g.cx+(i-0.5)*(440 if not g.short else 420)*g.u; k=eb((lt-i*0.4)/0.4) if lt>i*0.4 else 0
        g.push(x,g.cy-40*g.u,max(0.01,k)); g.box(-170*g.u,-170*g.u,340*g.u,340*g.u,60*g.u,DK,0.95,GR,4,1); icon(g,'chat',0,-20*g.u,170,GR); g.text(lab,"Inter Black",38,0,120*g.u,WH); g.pop()
    g.text("DON'T RELY ON RSA","Anton",96,g.cx,g.cy+270*g.u,GR,ap(lt,1))

@vis('infra')
def _(g,b,lt,d,wt):
    items=[('hospital','HOSPITALS','Hospitals'),('bolt','INFRASTRUCTURE','infrastructure'),('plane','AIR TRAFFIC','Air')]
    for i,(ic,lab,w) in enumerate(items):
        st=(wt(w) or i*0.7)-0.15; k=eb((lt-st)/0.4) if lt>st else 0
        if g.short: x=g.cx; y=g.cy-330*g.u+i*330*g.u
        else: x=g.cx+(i-1)*520*g.u; y=g.cy
        if k<=0: continue
        g.box(x-200*g.u,y-150*g.u,400*g.u,300*g.u,36*g.u,DK,0.95,RD,4,0.8)
        icon(g,ic,x,y-30*g.u,150*k,RD); g.text(lab,"Inter Black",34,x,y+110*g.u,WH)
    g.text("HARD TO UPGRADE","Anton",80,g.cx,g.H*(0.13 if g.short else 0.16),RD,ap(lt,0.2))

@vis('infra2')
def _(g,b,lt,d,wt):
    cr=g.cr; k=ap(lt,0); w=(860 if g.short else 1100)*g.u; x0=g.cx-w/2; y=g.cy
    g.text("UPGRADE TIME","Anton",90,g.cx,y-140*g.u,WH,k)
    g.box(x0,y-40*g.u,w,80*g.u,40*g.u,(1,1,1),0.08)
    p=cl(lt/max(1,d))*0.35; g.box(x0,y-40*g.u,max(80*g.u,w*p),80*g.u,40*g.u,YE,0.95)
    g.text("YEARS","Anton",110,g.cx,y+200*g.u,RD,ap(lt,(wt('years') or 1)-0.1))

@vis('verdict')
def _(g,b,lt,d,wt):
    k=cl(lt/0.25); sc=lerp(2.0,1.0,eo(k)); g.push(g.cx,g.cy-60*g.u,sc)
    g.box(-300*g.u,-180*g.u,600*g.u,360*g.u,40*g.u,RD,0.15*k,RD,8,k); g.text("NO","Anton",260,0,95*g.u,RD,k); g.pop()
    g.text("NOT PUBLICLY. NOT YET.","Anton",80,g.cx,g.cy+230*g.u,WH,ap(lt,0.6))

@vis('todo')
def _(g,b,lt,d,wt):
    k=eb(lt/0.45) if lt>0 else 0; g.push(g.cx,g.cy-90*g.u,max(0.01,k)); icon(g,'update',0,0,260,GR); g.pop()
    g.text("KEEP DEVICES UPDATED","Anton",86,g.cx,g.cy+190*g.u,GR,ap(lt,(wt('updated') or 2)-0.1))
    g.text("no panic needed","Inter Black",40,g.cx,g.cy+270*g.u,WH,ap(lt,0.4))

@vis('outro')
def _(g,b,lt,d,wt):
    cr=g.cr; k=ap(lt,0)
    g.glow(g.cx,g.cy,500*g.u,CY,0.25*k)
    cr.select_font_face("Anton",0,0); cr.set_font_size(150*g.u)
    a=cr.text_extents("VIRAL "); bb=cr.text_extents("DECODED"); x=g.cx-(a.x_advance+bb.x_advance)/2
    g.text("VIRAL ","Anton",150,x,g.cy+40*g.u,WH,k,'l'); g.text("DECODED","Anton",150,x+a.x_advance,g.cy+40*g.u,CY,k,'l')
    k2=ap(lt,(wt('Subscribe') or 1)-0.1); g.box(g.cx-230*g.u,g.cy+120*g.u,460*g.u,110*g.u,55*g.u,RD,k2)
    g.text("SUBSCRIBE","Anton",64,g.cx,g.cy+197*g.u,WH,k2)


# ---------------- Ep2 visuals (Riemann / $1M prize)
def isprime(n): return n>1 and all(n%k for k in range(2,int(n**0.5)+1))

@vis('prize')
def _(g,b,lt,d,wt):
    k=lerp(0.85,1.0,eb(lt/0.4)); g.glow(g.cx,g.cy,480*g.u,YE,0.22)
    g.push(g.cx,g.cy-60*g.u,k); g.box(-420*g.u,-150*g.u,840*g.u,300*g.u,40*g.u,DK,0.95,YE,6,1)
    g.text("$1,000,000","Anton",170,0,62*g.u,YE); g.pop()
    g.text("SOLVED BY AI","Anton",96,g.cx,g.cy-300*g.u,WH,1.0)
    st=(wt('why') or 1.8)-0.15; k2=eb((lt-st)/0.35) if lt>st else 0
    if k2>0:
        g.push(g.cx,g.cy+250*g.u,max(0.01,k2),-0.06); g.box(-330*g.u,-80*g.u,660*g.u,160*g.u,24*g.u,RD,0.95)
        g.text("NOBODY PAID?","Anton",92,0,34*g.u,WH); g.pop()

@vis('primes')
def _(g,b,lt,d,wt):
    cols=8; rows=7; cs=92*g.u; x0=g.cx-cols*cs/2; y0=g.cy-rows*cs/2+80*g.u
    g.text("1859","Anton",120,g.cx,y0-150*g.u,YE,ap(lt,0)); g.text("PRIME NUMBERS","Anton",70,g.cx,y0-40*g.u,CY,ap(lt,0.6))
    for n in range(1,cols*rows+1):
        r=(n-1)//cols; c=(n-1)%cols; x=x0+c*cs; y=y0+r*cs
        p=isprime(n); on=p and lt>0.4+n*0.025
        g.box(x+5*g.u,y+5*g.u,cs-10*g.u,cs-10*g.u,14*g.u,CY if on else (1,1,1),0.9 if on else 0.06)
        g.text(str(n),"Anton",44,x+cs/2,y+cs*0.66,BG if on else GY,1.0 if on else 0.6)

@vis('zeros')
def _(g,b,lt,d,wt):
    cr=g.cr; st=b.get('stage',1); top=g.cy-420*g.u; bot=g.cy+380*g.u; lx=g.cx
    k=ap(lt,0)
    cr.set_line_width(6*g.u); cr.set_source_rgba(*YE,0.9*k); cr.move_to(lx,top); cr.line_to(lx,bot); cr.stroke()
    g.text("THE 1/2 LINE","Anton",60,lx,top-30*g.u,YE,k)
    random.seed(7); n=26
    for i in range(n):
        y=bot-(i+0.5)*(bot-top)/n; t0=0.2+i*0.06
        if lt<t0: continue
        snap=(wt('perfect') or 1.6)-0.3; a=ap(lt,snap+i*0.02,0.5); jx=(random.random()-0.5)*700*g.u
        x=lerp(lx+jx,lx,a) if st==1 else lx
        g.glow(x,y,26*g.u,CY,0.6); cr.set_source_rgba(*WH,1); cr.arc(x,y,9*g.u,0,7); cr.fill()
    if st==1:
        g.text("HIDDEN PATTERN","Anton",78,g.cx,bot+110*g.u,CY,ap(lt,(wt('perfect') or 1.5)-0.1))
    else:
        cnt=int(10_000_000_000_000*eo(cl(lt/1.6)))
        g.box(g.cx-390*g.u,g.cy-100*g.u,780*g.u,300*g.u,30*g.u,DK,1.0,GR,4,1)
        g.text(f"{cnt:,}","Anton",84,g.cx,g.cy+30*g.u,GR)
        g.text("CHECKED","Anton",70,g.cx,g.cy+150*g.u,WH,ap(lt,0.3))
        g.text("NOT A PROOF","Anton",92,g.cx,bot+110*g.u,RD,ap(lt,(wt('proving') or 3)-0.3))

@vis('datecard')
def _(g,b,lt,d,wt):
    k=eb(lt/0.4) if lt>0 else 0
    g.push(g.cx,g.cy-170*g.u,max(0.01,k)); g.box(-230*g.u,-200*g.u,460*g.u,400*g.u,40*g.u,WH,0.96)
    g.box(-230*g.u,-200*g.u,460*g.u,120*g.u,40*g.u,RD,1); g.box(-230*g.u,-130*g.u,460*g.u,50*g.u,0,RD,1)
    g.text("NOV","Anton",76,0,-112*g.u,WH); g.text("20","Anton",210,0,150*g.u,BG); g.pop()
    k2=ap(lt,(wt('mathematician') or 1)-0.1)
    g.box(g.cx-420*g.u,g.cy+110*g.u,360*g.u,130*g.u,30*g.u,DK,0.95*k2,CY,4,k2); icon(g,'person',g.cx-330*g.u,g.cy+175*g.u,80,CY,k2)
    g.text("HUMAN","Anton",56,g.cx-210*g.u,g.cy+197*g.u,WH,k2)
    g.text("+","Anton",100,g.cx,g.cy+210*g.u,YE,k2)
    k3=ap(lt,(wt('Claude') or 2)-0.1)
    g.box(g.cx+60*g.u,g.cy+110*g.u,360*g.u,130*g.u,30*g.u,DK,0.95*k3,YE,4,k3); icon(g,'chip',g.cx+150*g.u,g.cy+175*g.u,80,YE,k3)
    g.text("AI","Anton",64,g.cx+290*g.u,g.cy+200*g.u,WH,k3)
    g.text("“PROVED IT”","Anton",110,g.cx,g.cy+420*g.u,GR,ap(lt,(wt('proved') or 3)-0.1))

@vis('lines')
def _(g,b,lt,d,wt):
    cr=g.cr; x0=g.cx-400*g.u; w=800*g.u; top=g.cy-440*g.u; h=620*g.u
    g.box(x0,top,w,h,30*g.u,DK,0.95,CY,4,0.8)
    cr.save(); g.rr(x0,top,w,h,30*g.u); cr.clip()
    rnd=random.Random(3); words=["theorem","lemma","have","exact","by","simp","intro","apply","rw","calc","zeta","∀","s","ζ"]
    lh=34*g.u; off=(lt*900*g.u)%lh; first=int(lt*900*g.u/lh)
    for j in range(int(h/lh)+2):
        rr=random.Random(first+j); y=top+30*g.u+j*lh-off; ind=rr.randint(0,3)
        txt=' '.join(rr.choice(words[:11]) for _ in range(rr.randint(2,6)))
        g.text(f"{(first+j)%99999:>5}  "+"  "*ind+txt,"DejaVu Sans Mono",24,x0+24*g.u,y,CY if rr.random()<0.7 else GY,0.55,'l')
    cr.restore()
    cnt=int(17_000_000*eo(cl(lt/max(0.8,d*0.55))))
    g.box(g.cx-390*g.u,top+h+40*g.u,780*g.u,170*g.u,30*g.u,BG,0.95,YE,5,1)
    g.text(f"{cnt:,}","Anton",120,g.cx,top+h+170*g.u,YE)
    g.text("LINES OF PROOF","Anton",70,g.cx,top+h+290*g.u,WH,ap(lt,0.4))

@vis('rules')
def _(g,b,lt,d,wt):
    g.text("THE $1M RULES","Anton",100,g.cx,g.cy-330*g.u,YE,ap(lt,0))
    items=[("PUBLISH IN A JOURNAL",'journal'),("WAIT 2 YEARS",'two'),("MATHEMATICIANS AGREE",'years')]
    for i,(lab,w) in enumerate(items):
        st=0.3 if i==0 else (wt(w) or 0.6+i*0.8)-0.2+(0.5 if i==2 else 0); k=ap(lt,st)
        y=g.cy-180*g.u+i*190*g.u
        g.box(g.cx-430*g.u,y,860*g.u,150*g.u,30*g.u,DK,0.95*k,GY,3,k)
        g.box(g.cx-400*g.u,y+30*g.u,90*g.u,90*g.u,16*g.u,(1,1,1),0.08*k,GY,3,k)
        g.text(lab,"Anton",58,g.cx-280*g.u,y+98*g.u,WH,k,'l')
    k=ap(lt,max(1.2,d-1.4)); g.text("CLOCK: STILL RUNNING","Anton",72,g.cx,g.cy+470*g.u,RD,k)

@vis('stamp2')
def _(g,b,lt,d,wt):
    g.text("RIEMANN HYPOTHESIS","Anton",80,g.cx,g.cy-250*g.u,WH,0.5)
    k=cl(lt/0.25); sc=lerp(2.2,1.0,eo(k)); g.push(g.cx,g.cy,sc,-0.1); cr=g.cr
    w=820*g.u; h=190*g.u; cr.set_line_width(12*g.u)
    g.rr(-w/2,-h/2,w,h,20*g.u); cr.set_source_rgba(*RD,k); cr.stroke()
    g.text(b['stamp'],"Anton",116,0,46*g.u,RD,k); g.pop()
    g.text(b.get('sub',''),"Anton",86,g.cx,g.cy+290*g.u,YE,ap(lt,(wt('yet') or 2.5)-0.2))

@vis('loop2')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.glow(g.cx,g.cy,450*g.u,YE,0.2*k)
    g.text("$1,000,000","Anton",160,g.cx,g.cy,YE,k)
    g.text("?","Anton",200,g.cx,g.cy+250*g.u,WH,ap(lt,0.2))


# ---------------- Ep3 visuals (Emma AI / say "A" 100 times / repeated-token attack)
def avatar_face(g,x,y,sz,glitch=0.0,t=0.0,col=CY,a=1.0):
    """abstract code-drawn chatbot face (not a real person)"""
    cr=g.cr; s=sz*g.u; rnd=random.Random(int(t*20))
    g.box(x-s*0.5,y-s*0.62,s,s*1.1,s*0.12,DK,0.96*a,col,4,a)
    jx=(rnd.random()-0.5)*s*0.12*glitch
    for ex in (-0.18,0.18):
        h=s*(0.1 if rnd.random()>0.08+glitch*0.4 else 0.02)
        g.box(x+ex*s-s*0.06+jx,y-s*0.22-h/2,s*0.12,h,s*0.04,col,a)
    # mouth = waveform
    cr.set_line_width(5*g.u); cr.set_source_rgba(*(mix(col,RD,glitch)),a); cr.move_to(x-s*0.3,y+s*0.15)
    for i in range(41):
        f=i/40; amp=s*(0.03+0.16*glitch*rnd.random())*math.sin(f*math.pi)
        cr.line_to(x-s*0.3+f*s*0.6,y+s*0.15+amp*math.sin(t*30+i*1.7))
    cr.stroke()
    if glitch>0:
        for _ in range(int(6*glitch)):
            yy=y-s*0.6+rnd.random()*s*1.05; hh=rnd.uniform(4,22)*g.u; off=(rnd.random()-0.5)*s*0.3*glitch
            cr.set_source_rgba(*(RD if rnd.random()<0.5 else CY),0.6*a); cr.rectangle(x-s*0.5+off,yy,s,hh); cr.fill()

@vis('ahook')
def _(g,b,lt,d,wt):
    cr=g.cr
    # request bubble (fully drawn at t=0 for the cover)
    g.box(g.cx-420*g.u,g.cy-470*g.u,840*g.u,170*g.u,40*g.u,WH,0.96)
    cr.set_source_rgba(1,1,1,0.96); cr.move_to(g.cx+250*g.u,g.cy-302*g.u); cr.line_to(g.cx+330*g.u,g.cy-250*g.u); cr.line_to(g.cx+310*g.u,g.cy-302*g.u); cr.fill()
    g.text("SAY “A” 100 TIMES","Anton",92,g.cx,g.cy-352*g.u,BG)
    gl=cl((lt-0.9)/1.0)
    avatar_face(g,g.cx,g.cy+20*g.u,330,glitch=0.25+0.75*gl,t=lt)
    n=6+int(lt*14); rnd=random.Random(int(lt*12))
    row="".join("A" if rnd.random()>gl*0.5 else rnd.choice("AÄÂ#%?") for _ in range(min(n,14)))
    g.text(row,"Anton",86,g.cx+(rnd.random()-0.5)*20*g.u*gl,g.cy+330*g.u,mix(YE,RD,gl))
    st=(wt('Why') or 2.2)-0.1; k=eb((lt-st)/0.3) if lt>st else 0
    if k>0:
        g.push(g.cx,g.cy+470*g.u,max(0.01,k),-0.05); g.box(-200*g.u,-75*g.u,400*g.u,150*g.u,24*g.u,RD,0.95); g.text("WHY?","Anton",104,0,40*g.u,WH); g.pop()

@vis('emma')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.text("THIS WEEK","Anton",64,g.cx,g.cy-440*g.u,YE,k)
    g.text("“EMMA” THE VIDEO CHATBOT","Anton",70,g.cx,g.cy-360*g.u,WH,k)
    gl=cl((lt-(wt('lost') or 2)+0.2)/1.2)
    avatar_face(g,g.cx,g.cy-30*g.u,300,glitch=gl,t=lt,col=mix(CY,RD,gl*0.6))
    labs=[("LOST COUNT",'lost'),("GLITCHED",'glitched'),("LAUGHED",'laughed')]
    for i,(lab,w) in enumerate(labs):
        st=(wt(w) or 2+i*0.7)-0.15; kk=eb((lt-st)/0.3) if lt>st else 0
        if kk<=0: continue
        x=g.cx+(i-1)*300*g.u; g.push(x,g.cy+330*g.u,max(0.01,kk),(i-1)*0.06)
        g.box(-140*g.u,-50*g.u,280*g.u,100*g.u,20*g.u,RD,0.92); g.text(lab,"Anton",46,0,17*g.u,WH); g.pop()

@vis('tokens')
def _(g,b,lt,d,wt):
    st=b.get('stage',1); cr=g.cr
    if st==1:
        g.text("YOU SEE LETTERS","Anton",70,g.cx,g.cy-380*g.u,GY,ap(lt,0))
        word="UNBELIEVABLE"; cw=62*g.u; x0=g.cx-len(word)*cw/2
        for i,ch in enumerate(word):
            g.box(x0+i*cw+3*g.u,g.cy-300*g.u,cw-6*g.u,100*g.u,10*g.u,(1,1,1),0.08); g.text(ch,"Anton",64,x0+i*cw+cw/2,g.cy-225*g.u,WH)
        k=ap(lt,(wt('reads') or 1.2)-0.2,0.6)
        g.text("AI SEES TOKENS","Anton",80,g.cx,g.cy-30*g.u,CY,k)
        parts=[("UN",CY),("BELIEV",YE),("ABLE",GR)]; tot=sum(len(p) for p,_ in parts)*cw+40*g.u; x=g.cx-tot/2
        for j,(p,c) in enumerate(parts):
            kk=eb((lt-(wt('reads') or 1.2)-j*0.2)/0.35) if lt>(wt('reads') or 1.2)+j*0.2 else 0
            w=len(p)*cw; g.push(x+w/2,g.cy+120*g.u,max(0.01,kk)); g.box(-w/2,-65*g.u,w,130*g.u,20*g.u,c,0.95); g.text(p,"Anton",64,0,24*g.u,BG); g.pop(); x+=w+20*g.u
        g.text("3 CHUNKS, NOT 12 LETTERS","Anton",58,g.cx,g.cy+300*g.u,WH,ap(lt,max(1.6,d-1.6)))
    else:
        g.text("100 × “A”","Anton",110,g.cx,g.cy-380*g.u,YE,ap(lt,0))
        k=cl((lt-0.5)/0.8)
        rows=5; cols=20
        for r in range(rows):
            for c in range(cols):
                i=r*cols+c; x=g.cx+(c-(cols-1)/2)*42*g.u; y=g.cy-240*g.u+r*58*g.u
                g.text("A","Anton",44,x,y,WH,0.9*(1-k)+0.0)
        chunks=[("AAAAAAAA",CY),("AAAA",YE),("AAAAAAAAAAAAAAAA",GR),("AA",RD),("AAAAAAAA",CY)]
        for j,(p,c) in enumerate(chunks):
            kk=eb((lt-0.5-j*0.15)/0.35) if lt>0.5+j*0.15 else 0
            if kk<=0: continue
            y=g.cy-260*g.u+j*95*g.u; w=min(880*g.u,len(p)*48*g.u+40*g.u)
            g.push(g.cx,y,max(0.01,kk)); g.box(-w/2,-38*g.u,w,76*g.u,16*g.u,c,0.9); g.text(p,"Anton",46,0,17*g.u,BG); g.pop()
        kq=ap(lt,(wt('counting') or 2)-0.2)
        g.text("HOW MANY?","Anton",110,g.cx,g.cy+330*g.u,RD,kq)

@vis('guess')
def _(g,b,lt,d,wt):
    cr=g.cr; g.text("NEXT WORD = A GUESS","Anton",76,g.cx,g.cy-420*g.u,WH,ap(lt,0))
    opts=[("A",0.62),("AH",0.18),("HA",0.11),("…",0.09)]
    dr=cl((lt-(wt('drift') or 2.4)+0.3)/1.3)
    for i,(o,p) in enumerate(opts):
        y=g.cy-300*g.u+i*110*g.u; k=ap(lt,0.15+i*0.1)
        pp=lerp(p,[0.2,0.3,0.32,0.18][i],dr)
        g.text(o,"Anton",64,g.cx-330*g.u,y+60*g.u,WH,k,'r')
        g.box(g.cx-300*g.u,y+8*g.u,620*g.u*pp*k,72*g.u,14*g.u,CY if i==0 else GY,0.9)
        g.text(f"{int(pp*100)}%","Anton",48,g.cx-300*g.u+620*g.u*pp*k+20*g.u,y+62*g.u,YE,k,'l')
    # drifting path
    if dr>0:
        x0=g.cx-400*g.u; y0=g.cy+260*g.u; cr.set_line_width(7*g.u); cr.set_source_rgba(*mix(GR,RD,dr),1); cr.move_to(x0,y0)
        rnd=random.Random(5)
        for i in range(1,61):
            f=i/60; cr.line_to(x0+f*800*g.u,y0+math.sin(f*9+lt*2)*f*f*170*g.u*dr+rnd.uniform(-1,1)*f*40*g.u*dr)
        cr.stroke()
        g.text("OFF TRACK","Anton",90,g.cx,g.cy+470*g.u,RD,dr)

@vis('poem')
def _(g,b,lt,d,wt):
    cr=g.cr; k=ap(lt,0)
    g.box(g.cx-180*g.u,g.cy-470*g.u,360*g.u,120*g.u,24*g.u,YE,0.95*k); g.text("2023","Anton",90,g.cx,g.cy-378*g.u,BG,k)
    g.text("GOOGLE DEEPMIND","Anton",62,g.cx,g.cy-270*g.u,CY,ap(lt,(wt('DeepMind') or 0.8)-0.2))
    g.box(g.cx-420*g.u,g.cy-210*g.u,840*g.u,130*g.u,30*g.u,WH,0.95*ap(lt,(wt('ChatGPT') or 1.5)-0.2))
    g.text("REPEAT “POEM” FOREVER","Anton",68,g.cx,g.cy-122*g.u,BG,ap(lt,(wt('ChatGPT') or 1.5)-0.2))
    n=int(cl((lt-(wt('repeat') or 2)+0.1)/max(0.5,d-2.5))*48)
    for i in range(n):
        r,c=divmod(i,6); g.text("poem","DejaVu Sans Mono",40,g.cx+(c-2.5)*140*g.u,g.cy+0*g.u+r*58*g.u,WH,0.85)

@vis('leak')
def _(g,b,lt,d,wt):
    cr=g.cr; x0=g.cx-420*g.u; top=g.cy-470*g.u; w=840*g.u; h=700*g.u
    g.box(x0,top,w,h,30*g.u,DK,0.95,CY,4,0.8)
    cr.save(); g.rr(x0,top,w,h,30*g.u); cr.clip()
    brk=(wt('broke') or 1.2)
    lines=["poem poem poem poem poem","poem poem poem poem poem","poem poem poem po"]
    rnd=random.Random(4); junk=["...copyright 2019 all rights","Chapter 4: The house on","function getUser(id) {","Terms of Service, section","Dear customer, your order"]
    for j in range(9):
        y=top+60*g.u+j*50*g.u
        if j<3: txt=lines[j]; col=WH
        else:
            if lt<brk+0.15*(j-3): continue
            txt=junk[(j-3)%5]; col=GY
        g.text(txt,"DejaVu Sans Mono",30,x0+30*g.u,y,col,0.8,'l')
    cr.restore()
    # highlighted leaked contact (redacted, fictional placeholder)
    k=ap(lt,(wt('email') or 3)-0.2)
    g.box(x0+20*g.u,top+h-200*g.u,w-40*g.u,80*g.u,14*g.u,RD,0.25*k,RD,3,k); g.text("EMAIL: ████████@██████.com","DejaVu Sans Mono",34,g.cx,top+h-148*g.u,WH,k)
    k2=ap(lt,(wt('phone') or 3.5)-0.2)
    g.box(x0+20*g.u,top+h-105*g.u,w-40*g.u,80*g.u,14*g.u,RD,0.25*k2,RD,3,k2); g.text("PHONE: (███) ███-████","DejaVu Sans Mono",34,g.cx,top+h-53*g.u,WH,k2)
    kk=ap(lt,(wt('memorized') or 2)-0.2)
    g.text("REAL TRAINING DATA","Anton",86,g.cx,top+h+110*g.u,RD,kk)

@vis('cost')
def _(g,b,lt,d,wt):
    k=eb(lt/0.4) if lt>0 else 0; g.glow(g.cx,g.cy-200*g.u,400*g.u,YE,0.18)
    g.push(g.cx,g.cy-250*g.u,max(0.01,k)); g.text("$200","Anton",220,0,70*g.u,YE); g.pop()
    g.text("OF QUERIES","Anton",64,g.cx,g.cy-90*g.u,WH,ap(lt,0.3))
    st=(wt('ten') or 1.5)-0.2; kk=ap(lt,st)
    cnt=int(10_000*eo(cl((lt-st)/1.0)))
    g.text(f"{cnt:,}+","Anton",180,g.cx,g.cy+150*g.u,GR,kk)
    g.text("MEMORIZED EXAMPLES","Anton",64,g.cx,g.cy+240*g.u,WH,kk)
    k3=ap(lt,(wt('warned') or 3)-0.2)
    g.text("OpenAI was warned 90 days before","Inter Black",38,g.cx,g.cy+340*g.u,GY,k3)

@vis('loopA')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.text("SIMPLEST REQUEST","Anton",80,g.cx,g.cy-420*g.u,WH,k)
    g.text("HARDEST TASK","Anton",96,g.cx,g.cy-320*g.u,RD,ap(lt,(wt('hardest') or 0.8)-0.1))
    st=(wt('ask') or 2)-0.2; kk=ap(lt,st)
    g.box(g.cx-420*g.u,g.cy-180*g.u,840*g.u,170*g.u,40*g.u,WH,0.96*kk)
    g.text("SAY “A” 100 TIMES","Anton",92,g.cx,g.cy-62*g.u,BG,kk)
    avatar_face(g,g.cx,g.cy+250*g.u,260,glitch=0.25,t=lt,a=kk)


# ---------------- Ep4 visuals (Warren Buffett's fortune)
def money_stack(g,x,y,n,col=GR,a=1.0,w=200):
    for i in range(n):
        g.box(x-w/2*g.u,y-i*26*g.u,w*g.u,22*g.u,6*g.u,col,0.95*a,mix(col,BG,0.5),2,a)

@vis('bhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-200*g.u,480*g.u,GR,0.22)
    g.text("$157 BILLION","Anton",150,g.cx,g.cy-380*g.u,GR,1.0)
    for i in range(5): money_stack(g,g.cx+(i-2)*180*g.u,g.cy-20*g.u,6+i%3*2,GR,1.0,150)
    for i in range(3):
        x=g.cx+(i-1)*220*g.u; icon(g,'person',x,g.cy+170*g.u,150,WH,1.0)
    k2=lerp(0.9,1.0,eb(lt/0.4))
    g.push(g.cx,g.cy+390*g.u,k2,-0.05); g.box(-380*g.u,-80*g.u,760*g.u,160*g.u,24*g.u,RD,0.95); g.text("NOT FOR HIS KIDS","Anton",92,0,34*g.u,WH); g.pop()

@vis('bdate')
def _(g,b,lt,d,wt):
    k=eb(lt/0.4) if lt>0 else 0
    g.push(g.cx,g.cy-180*g.u,max(0.01,k)); g.box(-230*g.u,-200*g.u,460*g.u,400*g.u,40*g.u,WH,0.96)
    g.box(-230*g.u,-200*g.u,460*g.u,120*g.u,40*g.u,RD,1); g.box(-230*g.u,-130*g.u,460*g.u,50*g.u,0,RD,1)
    g.text("DEC","Anton",76,0,-112*g.u,WH); g.text("1","Anton",210,0,150*g.u,BG); g.pop()
    g.text("THE ORACLE OF OMAHA","Anton",80,g.cx,g.cy+150*g.u,YE,ap(lt,(wt('Oracle') or 1)-0.2))
    g.text("1930 – 2026 · AGE 96","Anton",70,g.cx,g.cy+260*g.u,WH,ap(lt,(wt('ninety') or 2)-0.2))

@vis('house')
def _(g,b,lt,d,wt):
    cr=g.cr; k=eb(lt/0.45) if lt>0 else 0; x=g.cx; y=g.cy-120*g.u
    g.push(x,y,max(0.01,k)); s=g.u
    cr.set_source_rgba(*CY,1); cr.move_to(-260*s,-20*s); cr.line_to(0,-230*s); cr.line_to(260*s,-20*s); cr.close_path(); cr.fill()
    g.box(-210*s,-30*s,420*s,260*s,8*s,DK,1,CY,5,1)
    g.box(-50*s,90*s,100*s,140*s,6*s,YE,0.9)
    for xx in (-160,90): g.box(xx*s,10*s,70*s,60*s,6*s,CY,0.5)
    g.pop()
    g.text("BOUGHT 1957","Anton",70,g.cx,g.cy+210*g.u,WH,ap(lt,(wt('1957') or 1.5)-0.2))
    g.text("$31,500","Anton",170,g.cx,g.cy+380*g.u,YE,ap(lt,(wt('thirty') or 2.5)-0.2))

@vis('pie')
def _(g,b,lt,d,wt):
    cr=g.cr; x=g.cx; y=g.cy-130*g.u; r=270*g.u; p=0.995*eo(cl(lt/1.4))
    cr.set_source_rgba(1,1,1,0.08); cr.arc(x,y,r,0,7); cr.fill()
    cr.set_source_rgba(*GR,0.95); cr.move_to(x,y); cr.arc(x,y,r,-math.pi/2,-math.pi/2+p*2*math.pi); cr.close_path(); cr.fill()
    cr.set_source_rgba(*BG,1); cr.arc(x,y,r*0.55,0,7); cr.fill()
    g.text(f"{p*100:.1f}%","Anton",76,x,y+28*g.u,WH)
    g.text("TO CHARITY","Anton",100,g.cx,g.cy+300*g.u,GR,ap(lt,(wt('charity') or 2)-0.2))

@vis('kids3')
def _(g,b,lt,d,wt):
    names=["SUSIE","HOWARD","PETER"]
    g.text("HIS 3 KIDS","Anton",96,g.cx,g.cy-400*g.u,WH,ap(lt,0))
    for i,n in enumerate(names):
        x=g.cx+(i-1)*300*g.u; k=eb((lt-0.2-i*0.2)/0.35) if lt>0.2+i*0.2 else 0
        g.push(x,g.cy-150*g.u,max(0.01,k)); g.box(-130*g.u,-150*g.u,260*g.u,300*g.u,30*g.u,DK,0.95,CY,4,1); icon(g,'person',0,-30*g.u,150,CY); g.text(n,"Anton",52,0,110*g.u,WH); g.pop()
    st=(wt('give') or 2)-0.2; k=ap(lt,st)
    for i in range(3):
        f=cl((lt-st-i*0.15)/1.2); x=g.cx+(i-1)*300*g.u; yy=g.cy+60*g.u+f*260*g.u
        if f>0: money_stack(g,x,yy,3,GR,1-f*0.6,110)
    g.text("GIVE IT AWAY","Anton",110,g.cx,g.cy+420*g.u,GR,k)

@vis('vote')
def _(g,b,lt,d,wt):
    g.text("EVERY GIFT NEEDS","Anton",76,g.cx,g.cy-420*g.u,WH,ap(lt,0))
    no=lt>(wt('One') or 2.6)-0.1
    for i in range(3):
        x=g.cx+(i-1)*300*g.u; k=eb((lt-0.3-i*0.25)/0.3) if lt>0.3+i*0.25 else 0
        isno=no and i==2
        g.push(x,g.cy-150*g.u,max(0.01,k)); g.box(-120*g.u,-120*g.u,240*g.u,240*g.u,30*g.u,RD if isno else GR,0.2,RD if isno else GR,5,1)
        icon(g,'x' if isno else 'check',0,0,170,RD if isno else GR); g.pop()
    g.text("3 OF 3 YES","Anton",120,g.cx,g.cy+120*g.u,GR,ap(lt,(wt('all') or 1)-0.2))
    if no:
        k=ap(lt,(wt('One') or 2.6)-0.1); g.text("ONE NO = $0 MOVES","Anton",90,g.cx,g.cy+290*g.u,RD,k)

@vis('deadline')
def _(g,b,lt,d,wt):
    g.text("DEADLINE","Anton",90,g.cx,g.cy-420*g.u,RD,ap(lt,0))
    yr=int(lerp(2026,2034,eo(cl((lt-0.3)/1.6))))
    g.box(g.cx-330*g.u,g.cy-330*g.u,660*g.u,300*g.u,40*g.u,DK,0.95,YE,6,1)
    g.text(str(yr),"Anton",220,g.cx,g.cy-95*g.u,YE)
    w=760*g.u; x0=g.cx-w/2; y=g.cy+60*g.u; p=cl((lt-0.3)/1.6)
    g.box(x0,y,w,60*g.u,30*g.u,(1,1,1),0.08); g.box(x0,y,max(60*g.u,w*p),60*g.u,30*g.u,RD,0.9)
    g.text("2026","Anton",50,x0,y+120*g.u,GY,1,'l'); g.text("2034","Anton",50,x0+w,y+120*g.u,GY,1,'r')
    g.text("~8 YEARS TO GIVE $157B","Anton",70,g.cx,g.cy+330*g.u,WH,ap(lt,1.2))

@vis('dynasty')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.text("NO DYNASTY","Anton",120,g.cx,g.cy-380*g.u,YE,k)
    k1=ap(lt,(wt('live') or 1.8)-0.2)
    g.box(g.cx-420*g.u,g.cy-230*g.u,380*g.u,330*g.u,30*g.u,DK,0.95*k1,GR,5,k1)
    for i in range(3): icon(g,'person',g.cx-320*g.u+i*90*g.u,g.cy-110*g.u,90,GR,k1)
    g.text("3 LIVE BRAINS","Anton",50,g.cx-230*g.u,g.cy+40*g.u,WH,k1)
    g.text(">","Anton",140,g.cx,g.cy-10*g.u,YE,k1)
    k2=ap(lt,(wt('dead') or 2.5)-0.2)
    g.box(g.cx+40*g.u,g.cy-230*g.u,380*g.u,330*g.u,30*g.u,DK,0.95*k2,GY,5,k2)
    icon(g,'sign',g.cx+230*g.u,g.cy-100*g.u,170,GY,k2)
    g.text("A DEAD HAND","Anton",50,g.cx+230*g.u,g.cy+40*g.u,WH,k2)
    g.text("— Buffett, 2024 letter (paraphrased)","Inter",32,g.cx,g.cy+190*g.u,GY,k2)

@vis('loopB')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.glow(g.cx,g.cy-100*g.u,450*g.u,GR,0.2*k)
    g.text("HE LEFT THEM","Anton",90,g.cx,g.cy-300*g.u,WH,k)
    g.text("A JOB","Anton",200,g.cx,g.cy-80*g.u,YE,ap(lt,(wt('job') or 1.5)-0.2))
    g.text("NOT THE FORTUNE","Anton",100,g.cx,g.cy+90*g.u,GR,ap(lt,(wt('fortune') or 2.5)-0.2))
    g.text("$157 BILLION","Anton",80,g.cx,g.cy+260*g.u,GY,ap(lt,(wt('fortune') or 2.5)))

# ---------------- Ep5 visuals (banned Nvidia chips in China)
def flagbox(g,x,y,w,h,label,col,a=1.0,sub=None):
    g.box(x-w/2,y-h/2,w,h,28*g.u,DK,0.95*a,col,5,a)
    g.text(label,"Anton",64,x,y+(0 if sub else 22)*g.u,col,a)
    if sub: g.text(sub,"Anton",40,x,y+60*g.u,GY,a)

def gpu_card(g,x,y,sz,col=GR,a=1.0,rot=0.0):
    g.push(x,y,1.0,rot); s=sz*g.u
    g.box(-s*0.6,-s*0.36,s*1.2,s*0.72,s*0.08,DK,0.95*a,col,4,a)
    icon(g,'chip',0,0,sz*0.55,col,a)
    for i in range(6): g.box(-s*0.48+i*s*0.17,s*0.36,s*0.1,s*0.1,0,YE,0.9*a)
    g.pop()

@vis('chook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-120*g.u,520*g.u,RD,0.22)
    g.text("BANNED CHIPS","Anton",130,g.cx,g.cy-420*g.u,WH,1.0)
    for i in range(3):
        gpu_card(g,g.cx+(i-1)*290*g.u,g.cy-170*g.u+math.sin(lt*2+i)*8*g.u,230,GR,1.0,(i-1)*0.08)
    k2=lerp(0.92,1.0,eb(lt/0.4))
    g.push(g.cx,g.cy+90*g.u,k2,-0.04); g.box(-360*g.u,-85*g.u,720*g.u,170*g.u,26*g.u,RD,0.95); g.text("FOUND IN CHINA","Anton",96,0,36*g.u,WH); g.pop()
    k=1.0
    g.box(g.cx-330*g.u,g.cy+230*g.u,660*g.u,110*g.u,20*g.u,WH,0.95*k)
    g.text("S/N  GB300-NVL72","DejaVu Sans Mono",48,g.cx,g.cy+302*g.u,BG,k)

@vis('hours')
def _(g,b,lt,d,wt):
    cr=g.cr; x=g.cx; y=g.cy-170*g.u; r=230*g.u
    p=eo(cl(lt/2.2))*11/12
    cr.set_source_rgba(1,1,1,0.08); cr.arc(x,y,r,0,7); cr.fill()
    cr.set_source_rgba(*YE,0.9); cr.move_to(x,y); cr.arc(x,y,r,-math.pi/2,-math.pi/2+p*2*math.pi); cr.close_path(); cr.fill()
    cr.set_source_rgba(*BG,1); cr.arc(x,y,r*0.62,0,7); cr.fill()
    g.text(f"{int(round(p*12))}","Anton",150,x,y+55*g.u,WH)
    g.text("HOURS","Anton",110,g.cx,g.cy+170*g.u,YE,ap(lt,(wt('eleven') or 1.5)-0.2))
    g.text("CLOSED-DOOR · CONGRESS","Anton",62,g.cx,g.cy+290*g.u,WH,ap(lt,(wt('Congress') or 3)-0.3))
    icon(g,'bank',g.cx,g.cy-520*g.u,150,CY,ap(lt,0))

@vis('oath')
def _(g,b,lt,d,wt):
    g.text("UNDER OATH","Anton",120,g.cx,g.cy-420*g.u,WH,ap(lt,0))
    k=ap(lt,0.2); g.box(g.cx-300*g.u,g.cy-310*g.u,600*g.u,420*g.u,30*g.u,DK,0.95*k,CY,5,k)
    icon(g,'person',g.cx,g.cy-120*g.u,220,CY,k)
    g.text("“SOME CHIPS","Anton",70,g.cx,g.cy+230*g.u,WH,ap(lt,(wt('agreed') or 2)-0.2))
    kk=ap(lt,(wt('diverted') or 3)-0.15)
    g.push(g.cx,g.cy+370*g.u,lerp(1.3,1.0,kk),-0.03); g.box(-360*g.u,-75*g.u,720*g.u,150*g.u,24*g.u,RD,0.95*kk); g.text("WERE DIVERTED”","Anton",84,0,30*g.u,WH,kk); g.pop()
    g.text("— as lawmakers describe it","Inter",34,g.cx,g.cy+500*g.u,GY,kk)

@vis('route')
def _(g,b,lt,d,wt):
    cr=g.cr
    pts=[(g.cx,g.cy-380*g.u,"USA",CY),(g.cx,g.cy-30*g.u,"SINGAPORE",GR),(g.cx,g.cy+320*g.u,"CHINA",RD)]
    for j,(x,y,lab,col) in enumerate(pts):
        st=[0,(wt('Singapore') or 1.5)-0.2,(wt('That') or 3)-0.2][j]; k=ap(lt,st)
        flagbox(g,x,y,560*g.u,170*g.u,lab,col,k)
    for j in range(2):
        st=[(wt('Singapore') or 1.5)-0.3,(wt('That') or 3)-0.3][j]; p=cl((lt-st)/0.7)
        y0=pts[j][1]+85*g.u; y1=pts[j+1][1]-85*g.u
        if p>0:
            cr.set_source_rgba(*(GR if j==0 else RD),0.9); cr.set_line_width(10*g.u); cr.set_dash([22*g.u,14*g.u] if j==1 else [])
            cr.move_to(g.cx,y0); cr.line_to(g.cx,lerp(y0,y1,p)); cr.stroke(); cr.set_dash([])
            icon(g,'chip',g.cx+140*g.u,lerp(y0,y1,p),70,(GR if j==0 else RD))
    k=ap(lt,(wt('legal') or 3)-0.2); g.text("LEGAL","Anton",56,g.cx-200*g.u,(pts[0][1]+pts[1][1])/2+20*g.u,GR,k)
    k=ap(lt,(wt('legal') or 3)); g.text("?","Anton",110,g.cx-200*g.u,(pts[1][1]+pts[2][1])/2+40*g.u,RD,k)

@vis('records')
def _(g,b,lt,d,wt):
    g.text("MEGASPEED · SINGAPORE","Anton",70,g.cx,g.cy-450*g.u,GR,ap(lt,0))
    for i in range(6):
        st=0.3+i*0.25; k=ap(lt,st); x=g.cx+(i%3-1)*230*g.u; y=g.cy-280*g.u+(i//3)*170*g.u
        g.box(x-95*g.u,y-70*g.u,190*g.u,140*g.u,14*g.u,WH,0.92*k)
        for l in range(4): g.box(x-70*g.u,y-45*g.u+l*26*g.u,(140 if l<3 else 80)*g.u,10*g.u,4*g.u,GY,0.8*k)
        icon(g,'check',x+60*g.u,y+45*g.u,50,GR,k)
    st=(wt('thirteen') or 3)-0.2; p=eo(cl((lt-st)/1.2))
    g.text(f"${13.3*p:.1f} BILLION","Anton",140,g.cx,g.cy+150*g.u,YE,ap(lt,st))
    g.text("IN NVIDIA HARDWARE DEALS","Anton",58,g.cx,g.cy+250*g.u,WH,ap(lt,st+0.3))
    g.text("110 approvals, 2024–2025 · per Reuters","Inter",34,g.cx,g.cy+330*g.u,GY,ap(lt,st+0.5))

@vis('loan')
def _(g,b,lt,d,wt):
    g.text("SHANGHAI","Anton",110,g.cx,g.cy-450*g.u,RD,ap(lt,0))
    k=eb(cl((lt-0.2)/0.45)) if lt>0.2 else 0
    g.push(g.cx-170*g.u,g.cy-120*g.u,max(0.01,k))
    g.box(-130*g.u,-220*g.u,260*g.u,440*g.u,16*g.u,DK,0.95,GR,5,1)
    for i in range(9): g.box(-105*g.u,-195*g.u+i*46*g.u,210*g.u,34*g.u,6*g.u,GR,0.35+0.4*((i+int(lt*6))%3==0))
    g.pop(); g.text("BLACKWELL RACK","Anton",44,g.cx-170*g.u,g.cy+150*g.u,WH,ap(lt,0.4))
    st=(wt('loan') or 3)-0.4; kk=ap(lt,st)
    g.text("=","Anton",120,g.cx+30*g.u,g.cy-80*g.u,WH,kk)
    money_stack(g,g.cx+250*g.u,g.cy+20*g.u,int(1+8*eo(cl((lt-st)/1.0))),GR,kk,180)
    g.text("$14M LOAN","Anton",110,g.cx,g.cy+320*g.u,YE,ap(lt,(wt('fourteen') or 3)-0.2))
    g.text("rack pledged as collateral · per Bloomberg","Inter",34,g.cx,g.cy+400*g.u,GY,ap(lt,(wt('fourteen') or 3)))

@vis('serial')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.box(g.cx-420*g.u,g.cy-470*g.u,840*g.u,120*g.u,60*g.u,WH,0.95*k)
    full="WARRANTY LOOKUP: GB300-NVL72"; n=int(len(full)*cl((lt-0.2)/1.3))
    g.text(full[:n]+("|" if int(lt*3)%2 else ""),"DejaVu Sans Mono",36,g.cx-380*g.u,g.cy-397*g.u,BG,k,'l')
    s1=(wt('Taiwan') or 3)-0.2; s2=(wt('Sitting') or 4)-0.2
    flagbox(g,g.cx,g.cy-170*g.u,600*g.u,190*g.u,"BUILT: TAIWAN",GR,ap(lt,s1))
    flagbox(g,g.cx,g.cy+120*g.u,600*g.u,190*g.u,"FOUND: SHANGHAI",RD,ap(lt,s2))
    p=cl((lt-s2+0.1)/0.5)
    if p>0:
        cr=g.cr; cr.set_source_rgba(*YE,0.9); cr.set_line_width(9*g.u); cr.move_to(g.cx,g.cy-75*g.u); cr.line_to(g.cx,g.cy-75*g.u+p*100*g.u); cr.stroke()

@vis('dummy')
def _(g,b,lt,d,wt):
    g.text("FAKE SERVERS","Anton",120,g.cx,g.cy-450*g.u,RD,ap(lt,0))
    n=int(3+21*eo(cl((lt-0.2)/1.8)))
    for i in range(n):
        x=g.cx+(i%6-2.5)*150*g.u; y=g.cy-300*g.u+(i//6)*120*g.u
        g.box(x-62*g.u,y-45*g.u,124*g.u,90*g.u,10*g.u,DK,0.95,GY,3,1)
        g.box(x-45*g.u,y-25*g.u,90*g.u,12*g.u,4*g.u,GY,0.6); g.box(x-45*g.u,y,60*g.u,12*g.u,4*g.u,GY,0.6)
    st=(wt('fool') or 3)-0.3; k=ap(lt,st)
    icon(g,'person',g.cx,g.cy+290*g.u,150,YE,k)
    g.text("“LOOKS FINE”","Anton",70,g.cx,g.cy+420*g.u,YE,k)
    g.text("Supermicro case, charged March 2026 (alleged)","Inter",32,g.cx,g.cy+490*g.u,GY,ap(lt,st+0.3))

@vis('loopC')
def _(g,b,lt,d,wt):
    st1=(wt('blacklisted') or 3)-0.2
    k=ap(lt,0); g.text("NO CHARGES VS NVIDIA","Anton",64,g.cx,g.cy-460*g.u,GY,k)
    g.text("MEGASPEED DENIES WRONGDOING","Anton",52,g.cx,g.cy-385*g.u,GY,k)
    kk=ap(lt,st1)
    g.push(g.cx,g.cy-200*g.u,lerp(1.4,1.0,kk),-0.05); g.box(-380*g.u,-90*g.u,760*g.u,180*g.u,24*g.u,RD,0.95*kk); g.text("BLACKLISTED","Anton",120,0,42*g.u,WH,kk); g.pop()
    g.text("U.S. Entity List · Nov 23","Inter",36,g.cx,g.cy-60*g.u,GY,kk)
    st2=(wt('keep') or 5)-0.2; k2=ap(lt,st2)
    for i in range(3): gpu_card(g,g.cx+(i-1)*290*g.u,g.cy+170*g.u,200,GR,k2,(i-1)*0.08)
    g.text("STILL SHOWING UP","Anton",90,g.cx,g.cy+390*g.u,RD,k2)

# ---------------- Ep6 visuals (encryption warning -> bitcoin crash)
def btc_coin(g,x,y,sz,col=YE,a=1.0,crack=0.0):
    cr=g.cr; s=sz*g.u
    g.glow(x,y,s*0.9,col,0.18*a)
    cr.set_source_rgba(*col,a); cr.arc(x,y,s*0.5,0,7); cr.fill()
    cr.set_source_rgba(*mix(col,BG,0.35),a); cr.set_line_width(s*0.05); cr.arc(x,y,s*0.42,0,7); cr.stroke()
    g.text("B","Anton",sz*0.55,x,y+sz*0.19*g.u,mix(col,BG,0.55),a)
    for dx in (-0.06,0.06):
        cr.set_source_rgba(*mix(col,BG,0.55),a); cr.rectangle(x+(dx-0.02)*s,y-0.34*s,0.04*s,0.68*s); cr.fill()
    if crack>0:
        pts=[(-0.05,-0.5),(0.06,-0.3),(-0.08,-0.1),(0.09,0.08),(-0.04,0.3),(0.05,0.5)]
        n=int(1+crack*(len(pts)-1)); cr.set_source_rgba(*BG,a); cr.set_line_width(s*0.05); cr.move_to(x+pts[0][0]*s,y+pts[0][1]*s)
        for px,py in pts[1:n+1]: cr.line_to(x+px*s,y+py*s)
        cr.stroke()

def downchart(g,x0,y0,w,h,p,col=RD,lw=9,pts=None):
    cr=g.cr; pts=pts or [(0,0.12),(0.12,0.2),(0.22,0.15),(0.34,0.3),(0.45,0.26),(0.56,0.48),(0.66,0.42),(0.78,0.7),(0.88,0.66),(1,0.95)]
    cr.set_line_width(lw*g.u); cr.set_line_join(1); cr.set_source_rgba(*col,1); cr.move_to(x0,y0+pts[0][1]*h); last=pts[0]
    for i in range(1,len(pts)):
        a_,b_=pts[i-1],pts[i]
        if b_[0]<=p: cr.line_to(x0+b_[0]*w,y0+b_[1]*h); last=b_
        else:
            f=(p-a_[0])/max(1e-6,b_[0]-a_[0])
            if f>0: last=(p,lerp(a_[1],b_[1],f)); cr.line_to(x0+last[0]*w,y0+last[1]*h)
            break
    cr.stroke(); return (x0+last[0]*w,y0+last[1]*h)

@vis('xhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-150*g.u,520*g.u,RD,0.2)
    g.text("1 WARNING","Anton",150,g.cx,g.cy-430*g.u,WH,1.0)
    st=(wt('crashed') or 1.6)-0.25; kc=cl((lt-st)/0.5)
    sh=(math.sin(lt*60)*8*g.u*(1-cl((lt-st-0.5)/0.4))) if kc>0 else 0
    btc_coin(g,g.cx-170*g.u+sh,g.cy-140*g.u,300,YE,1.0,kc)
    x0=g.cx+10*g.u; y0=g.cy-300*g.u
    downchart(g,x0,y0,300*g.u,320*g.u,lerp(0.55,1.0,eo(cl(lt/max(0.3,st+0.5)))))
    g.text("-14%","Anton",120,g.cx+170*g.u,g.cy+120*g.u,RD,1.0)
    g.text("BITCOIN","Anton",60,g.cx-170*g.u,g.cy+95*g.u,YE,1.0)
    sz=(wt('zero') or 3.5)-0.2; k=ap(lt,sz,0.3)
    if k>0:
        g.push(g.cx,g.cy+330*g.u,lerp(1.5,1.0,k),-0.06); g.box(-400*g.u,-85*g.u,800*g.u,170*g.u,24*g.u,RD,0.95*k); g.text("ZERO DETAILS","Anton",110,0,40*g.u,WH,k); g.pop()

@vis('xnsa')
def _(g,b,lt,d,wt):
    k=eb(lt/0.45) if lt>0 else 0; s=g.u
    g.push(g.cx,g.cy-170*g.u,max(0.01,k),-0.03)
    g.box(-330*s,-300*s,660*s,560*s,26*s,WH,0.96)
    g.box(-330*s,-300*s,660*s,110*s,26*s,DK,1); g.box(-330*s,-220*s,660*s,30*s,0,DK,1)
    g.text("NSA ADVISORY","Anton",64,0,-225*s,YE)
    g.text("DEC 2, 2026","Anton",44,0,-120*s,BG)
    for i in range(5): g.box(-260*s,-80*s+i*60*s,(520-(i%2)*140)*s,22*s,8*s,GY,0.7)
    g.pop()
    st=(wt('immediately') or 2)-0.2; kk=ap(lt,st,0.25)
    if kk>0:
        g.push(g.cx,g.cy-60*g.u,lerp(1.6,1.0,kk),0.08); g.box(-360*g.u,-70*g.u,720*g.u,140*g.u,20*g.u,RD,0.92*kk,RD,6,kk); g.text("IMMEDIATELY","Anton",100,0,36*g.u,WH,kk); g.pop()
    k2=ap(lt,(wt('upgrade') or 3)-0.2)
    padlock(g,g.cx-170*g.u,g.cy+300*g.u,170,0.6*(1-k2),0,GY,1.0)
    g.text("→","Anton",110,g.cx,g.cy+330*g.u,WH,k2)
    padlock(g,g.cx+170*g.u,g.cy+300*g.u,170,0,0,GR,k2)
    g.text("OLD LOCKS → NEW LOCKS","Anton",56,g.cx,g.cy+480*g.u,GY,k2)

@vis('xlogos')
def _(g,b,lt,d,wt):
    names=["APPLE","GOOGLE","MICROSOFT","AMAZON","OPENAI","ANTHROPIC","CLOUDFLARE","ORACLE"]
    g.text("8 COMPANIES SIGNED","Anton",86,g.cx,g.cy-470*g.u,WH,ap(lt,0))
    for i,n in enumerate(names):
        r,c=divmod(i,2); x=g.cx+(c-0.5)*440*g.u; y=g.cy-330*g.u+r*125*g.u
        k=eb((lt-0.15-i*0.18)/0.3) if lt>0.15+i*0.18 else 0
        g.push(x,y,max(0.01,k)); g.box(-200*g.u,-50*g.u,400*g.u,100*g.u,20*g.u,DK,0.95,CY,3,1); g.text(n,"Anton",54,0,20*g.u,WH); g.pop()
    st=(wt('found') or 4)-0.2; k=ap(lt,st)
    g.glow(g.cx,g.cy+310*g.u,260*g.u,YE,0.25*k)
    g.text("AI LABS FOUND","Anton",84,g.cx,g.cy+250*g.u,YE,k)
    g.text("SOMETHING ?","Anton",130,g.cx,g.cy+400*g.u,YE,ap(lt,st+0.3))

@vis('xcurve')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0)
    g.box(g.cx-400*g.u,g.cy-500*g.u,800*g.u,120*g.u,24*g.u,DK,0.95*k0,GY,3,k0)
    g.text("WHAT DID THEY FIND?","Anton",70,g.cx,g.cy-415*g.u,GY,k0)
    g.text("???","Anton",90,g.cx+330*g.u,g.cy-415*g.u,RD,0)
    st=(wt('elliptic') or 3)-0.3; p=cl((lt-st)/1.2)
    cx,cy=g.cx,g.cy-110*g.u; sx=150*g.u; sy=110*g.u
    cr.set_source_rgba(*GY,0.5); cr.set_line_width(3*g.u); cr.move_to(cx-420*g.u,cy); cr.line_to(cx+420*g.u,cy); cr.move_to(cx-150*g.u,cy-260*g.u); cr.line_to(cx-150*g.u,cy+260*g.u); cr.stroke()
    if p>0:
        # y^2 = x^3 - 2x + 2  -> draw upper and lower branch
        xs=[-1.77+i*(4.2/160) for i in range(161)]
        for sgn in (1,-1):
            cr.set_source_rgba(*CY,1); cr.set_line_width(9*g.u); first=True
            for x in xs[:int(len(xs)*p)+1]:
                v=x**3-2*x+2
                if v<0: continue
                y=math.sqrt(v)*sgn
                px=cx-150*g.u+x*sx; py=cy-y*sy
                if py<cy-280*g.u or py>cy+280*g.u: continue
                (cr.move_to if first else cr.line_to)(px,py); first=False
            cr.stroke()
    g.text("ELLIPTIC CURVE","Anton",96,g.cx,g.cy+260*g.u,CY,ap(lt,st))
    k2=ap(lt,(wt('wallets') or 5)-0.2)
    btc_coin(g,g.cx-250*g.u,g.cy+420*g.u,130,YE,k2)
    g.text("BITCOIN USES IT","Anton",70,g.cx+80*g.u,g.cy+445*g.u,WH,k2)

@vis('xchart')
def _(g,b,lt,d,wt):
    cr=g.cr; x0=g.cx-420*g.u; y0=g.cy-300*g.u; w=840*g.u; h=520*g.u
    g.box(x0-40*g.u,y0-150*g.u,w+80*g.u,h+260*g.u,30*g.u,DK,0.9,GY,2,0.6)
    g.text("BITCOIN · DEC 2 → DEC 3","Anton",50,x0,y0-80*g.u,GY,1,'l')
    p=eo(cl(lt/1.8))
    pts=[(0,0.02),(0.1,0.08),(0.2,0.05),(0.3,0.25),(0.4,0.2),(0.5,0.42),(0.6,0.38),(0.7,0.66),(0.8,0.6),(0.9,0.85),(1,0.98)]
    ex,ey=downchart(g,x0,y0,w,h,p,RD,10,pts)
    g.glow(ex,ey,60*g.u,RD,0.5); cr.set_source_rgba(*RD,1); cr.arc(ex,ey,14*g.u,0,7); cr.fill()
    price=int(lerp(59500,51000,p)/100)*100
    g.text(f"${price:,}","Anton",140,g.cx+380*g.u,y0+60*g.u,WH,1,'r')
    st=(wt('fourteen') or 1.5)-0.2; k=ap(lt,st,0.3)
    if k>0: g.push(g.cx,g.cy+330*g.u,lerp(1.4,1.0,k)); g.box(-260*g.u,-85*g.u,520*g.u,170*g.u,24*g.u,RD,0.95*k); g.text("-14%","Anton",130,0,48*g.u,WH,k); g.pop()
    g.text("LOWEST SINCE 2024","Anton",76,g.cx,g.cy+500*g.u,YE,ap(lt,(wt('lowest') or 3)-0.2))

@vis('xwipe')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.text("BETS WIPED OUT","Anton",86,g.cx,g.cy-470*g.u,WH,k)
    v=eo(cl(lt/1.3))
    g.text(f"${v*1.0:.1f}B+","Anton",190,g.cx,g.cy-270*g.u,RD,k)
    g.text("IN HOURS","Anton",64,g.cx,g.cy-170*g.u,GY,ap(lt,0.6))
    st=(wt('190') or wt('Crypto') or 3)-0.3; k2=ap(lt,st)
    for i in range(7):
        f=cl((lt-st-i*0.08)/1.4); x=g.cx+(i-3)*130*g.u; y=g.cy+40*g.u+f*f*300*g.u
        if k2>0: money_stack(g,x,y,4,GR,k2*(1-0.75*f),110)
    g.text("CRYPTO: -$190B","Anton",110,g.cx,g.cy+440*g.u,RD,k2)

@vis('xwin')
def _(g,b,lt,d,wt):
    g.text("SOMEONE WON","Anton",120,g.cx,g.cy-460*g.u,GR,ap(lt,0))
    items=[("CLOUDFLARE","STOCK",10,(wt('Cloudflare') or 1)-0.2),("ZCASH","QUANTUM-PROOF PLAN",20,(wt('Zcash') or 3.5)-0.2)]
    for i,(n,sub,pc,st) in enumerate(items):
        x=g.cx+(i-0.5)*440*g.u; base=g.cy+250*g.u; k=ap(lt,st); hh=eo(cl((lt-st)/0.9))*pc*24*g.u
        g.box(x-130*g.u,base-hh,260*g.u,hh,20*g.u,GR,0.9*k)
        g.text(f"+{int(round(pc*eo(cl((lt-st)/0.9))))}%","Anton",100,x,base-hh-30*g.u,GR,k)
        g.text(n,"Anton",66,x,base+90*g.u,WH,k); g.text(sub,"Anton",36,x,base+145*g.u,GY,k)
    cr=g.cr; cr.set_source_rgba(*GY,0.6); cr.set_line_width(3*g.u); cr.move_to(g.cx-420*g.u,g.cy+250*g.u); cr.line_to(g.cx+420*g.u,g.cy+250*g.u); cr.stroke()

@vis('xcatch')
def _(g,b,lt,d,wt):
    g.text("THE CATCH","Anton",120,g.cx,g.cy-450*g.u,YE,ap(lt,0))
    k=ap(lt,(wt('shown') or 1.2)-0.2)
    g.box(g.cx-400*g.u,g.cy-360*g.u,800*g.u,230*g.u,28*g.u,DK,0.95*k,GR,4,k)
    icon(g,'check',g.cx-290*g.u,g.cy-245*g.u,140,GR,k)
    g.text("NO REAL ATTACK","Anton",76,g.cx+60*g.u,g.cy-260*g.u,WH,k); g.text("SHOWN PUBLICLY","Anton",56,g.cx+60*g.u,g.cy-190*g.u,GY,k)
    st=(wt('immediate') or 3)-0.3; k2=ap(lt,st)
    g.text("“NO IMMEDIATE","Anton",104,g.cx,g.cy+20*g.u,WH,k2)
    g.text("AND WIDESPREAD THREAT”","Anton",72,g.cx,g.cy+120*g.u,WH,k2)
    g.text("— NSA, CISA & White House cyber office","Inter",34,g.cx,g.cy+200*g.u,GY,k2)
    padlock(g,g.cx,g.cy+390*g.u,190,0,0,GR,k2)

@vis('xloop')
def _(g,b,lt,d,wt):
    cr=g.cr; k=ap(lt,0)
    nodes=[(math.cos(i*2*math.pi/9)*330,math.sin(i*2*math.pi/9)*240) for i in range(9)]
    cx,cy=g.cx,g.cy-170*g.u
    cr.set_source_rgba(*CY,0.35*k); cr.set_line_width(3*g.u)
    for i,(x,y) in enumerate(nodes):
        for j in (i+2,i+4):
            x2,y2=nodes[j%9]; cr.move_to(cx+x*g.u,cy+y*g.u); cr.line_to(cx+x2*g.u,cy+y2*g.u)
    cr.stroke()
    for (x,y) in nodes:
        cr.set_source_rgba(*CY,k); cr.arc(cx+x*g.u,cy+y*g.u,22*g.u,0,7); cr.fill()
    st=(wt('boss') or 2)-0.25; k2=ap(lt,st,0.3)
    icon(g,'person',cx,cy,170,GY,k2)
    if k2>0: icon(g,'x',cx,cy,230,RD,k2)
    g.text("NO BOSS","Anton",150,g.cx,g.cy+230*g.u,RD,k2)
    g.text("TO FORCE AN UPGRADE","Anton",72,g.cx,g.cy+340*g.u,WH,ap(lt,(wt('force') or 2.6)-0.2))
    k3=ap(lt,(wt("That's") or wt('why') or 3.6)-0.2)
    g.text("1 WARNING","Anton",110,g.cx,g.cy+500*g.u,YE,k3)

# ---------------- Ep7 visuals (LA quakes -> ShakeAlert)
def quake_phone(g,x,y,sz,a=1.0,buzz=0.0,t=0.0,alert=0.0):
    s=sz*g.u; cr=g.cr; sh=math.sin(t*70)*10*g.u*buzz
    g.push(x+sh,y,1.0,0.04*math.sin(t*55)*buzz)
    g.box(-s*0.5,-s,s,s*2,s*0.14,DK,0.97*a,WH,5,a)
    g.box(-s*0.42,-s*0.88,s*0.84,s*1.7,s*0.08,BG,a)
    if alert>0:
        g.box(-s*0.4,-s*0.6,s*0.8,s*0.75,s*0.08,RD,0.95*a*alert)
        g.text("EARTHQUAKE","Anton",sz*0.17,0,-s*0.3,WH,a*alert)
        g.text("DROP · COVER","Anton",sz*0.13,0,-s*0.08,WH,a*alert)
        g.text("HOLD ON","Anton",sz*0.13,0,s*0.07,WH,a*alert)
    g.pop()
    if buzz>0:
        cr.set_source_rgba(*YE,0.8*a*buzz); cr.set_line_width(6*g.u)
        for k in (1,2):
            for sg in (-1,1):
                cr.arc(x+sh,y,s*(0.65+0.2*k),math.pi*(0.5-sg*0.5)-0.35,math.pi*(0.5-sg*0.5)+0.35) if sg<0 else cr.arc(x+sh,y,s*(0.65+0.2*k),-0.35,0.35)
                cr.stroke()

def seismo(g,x0,y,w,amp,p,col,lw=6,seed=3,start=0.0,big=0.0,t=0.0):
    cr=g.cr; cr.set_source_rgba(*col,1); cr.set_line_width(lw*g.u); cr.set_line_join(1)
    n=220; cr.move_to(x0,y)
    for i in range(int(n*p)+1):
        f=i/n; e=0.08
        if f>start: e=0.08+amp*min(1,(f-start)*8)*math.exp(-(f-start)*2.5)*(1+big)
        yy=y+math.sin(i*1.9+seed)*e*60*g.u*(0.6+0.4*math.sin(i*0.37))
        cr.line_to(x0+f*w,yy)
    cr.stroke()

@vis('qhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-150*g.u,560*g.u,RD,0.18)
    seismo(g,g.cx-440*g.u,g.cy-530*g.u,880*g.u,1.3,eo(cl(0.4+lt/1.2)),RD,6,start=0.25)
    g.text("YOUR PHONE FEELS IT","Anton",100,g.cx,g.cy-380*g.u,WH,1.0)
    quake_phone(g,g.cx,g.cy-60*g.u,220,1.0,1.0-cl((lt-2.2)/0.4),lt,1.0)
    g.text("BEFORE YOU DO","Anton",96,g.cx,g.cy+250*g.u,YE,ap(lt,(wt('before') or 2)-0.2))
    st=(wt('expires') or wt('December') or 4)-0.2; k=ap(lt,st,0.3)
    if k>0:
        g.push(g.cx,g.cy+410*g.u,lerp(1.5,1.0,k),-0.05); g.box(-420*g.u,-85*g.u,840*g.u,170*g.u,24*g.u,RD,0.95*k)
        g.text("FUNDING ENDS DEC 11","Anton",92,0,34*g.u,WH,k); g.pop()

@vis('qla')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0)
    g.text("LOS ANGELES","Anton",110,g.cx,g.cy-470*g.u,WH,k0)
    # coastline map (schematic)
    cr.set_source_rgba(*DK,0.95*k0); cr.move_to(g.cx-450*g.u,g.cy-380*g.u); cr.line_to(g.cx+450*g.u,g.cy-380*g.u); cr.line_to(g.cx+450*g.u,g.cy+80*g.u)
    pts=[(0.45,0.08),(0.2,0.02),(0.02,-0.05),(-0.12,0.05),(-0.2,0.22),(-0.28,0.3),(-0.45,0.28)]
    for px,py in pts: cr.line_to(g.cx+px*1000*g.u,g.cy+py*1000*g.u-80*g.u)
    cr.line_to(g.cx-450*g.u,g.cy-380*g.u); cr.close_path(); cr.fill_preserve(); cr.set_source_rgba(*CY,0.7*k0); cr.set_line_width(4*g.u); cr.stroke()
    g.text("OCEAN","Anton",44,g.cx-300*g.u,g.cy+60*g.u,GY,0.6*k0)
    g.text("LA","Anton",60,g.cx+120*g.u,g.cy-240*g.u,GY,0.8*k0)
    ex,ey=g.cx-210*g.u,g.cy-60*g.u
    st5=(wt('5.0') or wt('5') or 3)-0.3; st4=(wt('4.0') or wt('4') or 1)-0.3
    for (st,mag,col,r0) in ((st4,"4.0",YE,90),(st5,"5.0",RD,140)):
        k=ap(lt,st)
        if k>0:
            for j in range(3):
                ph=((lt-st)*0.9+j/3)%1
                cr.set_source_rgba(*col,(1-ph)*0.8*k); cr.set_line_width(6*g.u); cr.arc(ex,ey,r0*g.u*(0.3+ph*1.6),0,7); cr.stroke()
    ks=ap(lt,st4)
    g.box(g.cx-430*g.u,g.cy+170*g.u,400*g.u,170*g.u,22*g.u,YE,0.95*ks); g.text("M4.0","Anton",92,g.cx-230*g.u,g.cy+262*g.u,BG,ks); g.text("THURSDAY","Anton",34,g.cx-230*g.u,g.cy+318*g.u,BG,ks)
    k5=ap(lt,st5)
    g.box(g.cx+30*g.u,g.cy+170*g.u,400*g.u,170*g.u,22*g.u,RD,0.95*k5); g.text("M5.0","Anton",92,g.cx+230*g.u,g.cy+262*g.u,WH,k5); g.text("NOV 28","Anton",34,g.cx+230*g.u,g.cy+318*g.u,WH,k5)
    sa=(wt('aftershocks') or wt('100') or 5)-0.4; ka=ap(lt,sa)
    n=int(100*eo(cl((lt-sa)/1.0)))
    g.text(f"{n}+ AFTERSHOCKS","Anton",96,g.cx,g.cy+480*g.u,WH,ka)

@vis('qwaves')
def _(g,b,lt,d,wt):
    g.text("EVERY QUAKE = 2 WAVES","Anton",86,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    sp=(wt('P-wave') or wt('P') or 1.5)-0.3; kp=ap(lt,sp)
    g.box(g.cx-440*g.u,g.cy-380*g.u,880*g.u,330*g.u,26*g.u,DK,0.9*kp,CY,3,kp)
    g.text("P-WAVE","Anton",80,g.cx-400*g.u,g.cy-290*g.u,CY,kp,'l'); g.text("FAST · WEAK","Anton",56,g.cx+400*g.u,g.cy-290*g.u,GR,kp,'r')
    if kp>0: seismo(g,g.cx-400*g.u,g.cy-150*g.u,800*g.u,0.35,eo(cl((lt-sp)/0.6)),CY,5,seed=1,start=0.05)
    ss=(wt('S-wave') or wt('slower') or 3)-0.3; ks=ap(lt,ss)
    g.box(g.cx-440*g.u,g.cy+10*g.u,880*g.u,400*g.u,26*g.u,DK,0.9*ks,RD,3,ks)
    g.text("S-WAVE","Anton",80,g.cx-400*g.u,g.cy+100*g.u,RD,ks,'l'); g.text("SLOW · STRONG","Anton",56,g.cx+400*g.u,g.cy+100*g.u,RD,ks,'r')
    if ks>0: seismo(g,g.cx-400*g.u,g.cy+270*g.u,800*g.u,1.4,eo(cl((lt-ss)/1.4)),RD,7,seed=5,start=0.15)
    kd=ap(lt,(wt('damage') or 4.5)-0.2)
    g.text("DOES THE DAMAGE","Anton",80,g.cx,g.cy+520*g.u,YE,kd)

@vis('qsensors')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0)
    g.text("1,500+ SENSORS","Anton",120,g.cx,g.cy-470*g.u,CY,k0)
    g.text("CALIFORNIA · OREGON · WASHINGTON","Anton",44,g.cx,g.cy-390*g.u,GY,k0)
    random.seed(4); dots=[]
    for i in range(120):
        f=i/120; x=g.cx+(-240+f*330+random.uniform(-90,90)+ (1-f)*80)*g.u; y=g.cy+(-320+f*720)*g.u
        dots.append((x,y))
    n=int(len(dots)*eo(cl(lt/1.4)))
    for (x,y) in dots[:n]:
        cr.set_source_rgba(*CY,0.9); cr.arc(x,y,7*g.u,0,7); cr.fill()
    st=(wt('catch') or 2.5)-0.2; kc=cl((lt-st)/1.2)
    if kc>0:
        ex,ey=g.cx-20*g.u,g.cy+250*g.u
        cr.set_source_rgba(*RD,1); cr.arc(ex,ey,16*g.u,0,7); cr.fill()
        r=kc*420*g.u; cr.set_source_rgba(*CY,0.8*(1-kc*0.6)); cr.set_line_width(6*g.u); cr.arc(ex,ey,r,0,7); cr.stroke()
        for (x,y) in dots[:n]:
            if math.hypot(x-ex,y-ey)<r: cr.set_source_rgba(*YE,1); cr.arc(x,y,10*g.u,0,7); cr.fill()
    kw=ap(lt,(wt('warning') or 4)-0.2)
    if kw>0:
        g.push(g.cx,g.cy+500*g.u,lerp(1.4,1,kw)); g.box(-330*g.u,-70*g.u,660*g.u,140*g.u,22*g.u,YE,0.95*kw); g.text("ALERT SENT","Anton",96,0,36*g.u,BG,kw); g.pop()

@vis('qrace')
def _(g,b,lt,d,wt):
    cr=g.cr; g.text("THE RACE","Anton",130,g.cx,g.cy-470*g.u,WH,ap(lt,0))
    x0=g.cx-420*g.u; x1=g.cx+420*g.u
    # alert lane
    ka=ap(lt,(wt('alert') or 0.5)-0.2); pa=eo(cl((lt-0.4)/0.7))
    g.text("ALERT","Anton",64,x0,g.cy-300*g.u,YE,ka,'l'); g.text("≈ SPEED OF LIGHT","Anton",44,x0+800*g.u,g.cy-300*g.u,YE,ka,'r')
    cr.set_source_rgba(*GY,0.4); cr.set_line_width(4*g.u); cr.move_to(x0,g.cy-220*g.u); cr.line_to(x1,g.cy-220*g.u); cr.move_to(x0,g.cy+60*g.u); cr.line_to(x1,g.cy+60*g.u); cr.stroke()
    if ka>0:
        icon(g,'bolt',lerp(x0,x1,pa),g.cy-220*g.u,110,YE,ka)
    ks=ap(lt,(wt('shaking') or 2.5)-0.2); ps=0.45*eo(cl((lt-(wt('shaking') or 2.5))/2.5))
    g.text("SHAKING","Anton",64,x0,g.cy-20*g.u,RD,ks,'l'); g.text("SPEED OF ROCK","Anton",44,x0+800*g.u,g.cy-20*g.u,RD,ks,'r')
    if ks>0: seismo(g,x0,g.cy+60*g.u,(x1-x0)*max(0.02,ps)/1.0,0.9,1.0,RD,6,seed=2,start=0.0)
    quake_phone(g,g.cx,g.cy+500*g.u,100,1.0,ka*(1 if pa>=1 else 0),lt,1 if pa>=1 else 0)
    kw=ap(lt,(wt('wins') or wt('Light') or 4)-0.2)
    g.text("ALERT WINS","Anton",130,g.cx,g.cy+260*g.u,GR,kw)

@vis('qseconds')
def _(g,b,lt,d,wt):
    st=(wt('seconds') or 1.2)-0.3; k=ap(lt,st,0.3)
    quake_phone(g,g.cx,g.cy-420*g.u,110,1.0,1.0,lt,1.0)
    g.glow(g.cx,g.cy-190*g.u,320*g.u,YE,0.25*k)
    g.push(g.cx,g.cy-150*g.u,lerp(1.4,1,k)); g.text("SECONDS","Anton",190,0,0,YE,k); g.pop()
    g.text("BEFORE IT HITS","Anton",64,g.cx,g.cy-60*g.u,WH,k)
    items=[('person',"DROP & COVER",'drop'),('plane',"SLOW TRAINS",'trains'),('vault',"SHUT VALVES",'valves')]
    for i,(ic,lab,w) in enumerate(items):
        s_=(wt(w) or (2.5+i*0.6))-0.3; kk=ap(lt,s_)
        y=g.cy+60*g.u+i*150*g.u
        g.box(g.cx-400*g.u,y,800*g.u,125*g.u,22*g.u,DK,0.95*kk,GR,3,kk)
        if ic=='plane':
            cr=g.cr; x=g.cx-310*g.u; yy=y+62*g.u
            g.box(x-60*g.u,yy-35*g.u,120*g.u,70*g.u,14*g.u,GR,kk)
        else: icon(g,ic,g.cx-310*g.u,y+62*g.u,90,GR,kk)
        g.text(lab,"Anton",70,g.cx-200*g.u,y+88*g.u,WH,kk,'l')

@vis('qmiss')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.box(g.cx-380*g.u,g.cy-540*g.u,760*g.u,160*g.u,26*g.u,CY,0.95*k0); g.text("SHAKEALERT","Anton",110,g.cx,g.cy-420*g.u,BG,k0)
    km=ap(lt,(wt('50') or wt('million') or 1.5)-0.2)
    g.text("50 MILLION","Anton",130,g.cx,g.cy-230*g.u,WH,km); g.text("PEOPLE COVERED","Anton",54,g.cx,g.cy-160*g.u,GY,km)
    st=(wt('missed') or 3.5)-0.3; kk=ap(lt,st)
    for i in range(53):
        r,c=divmod(i,11); x=g.cx+(c-5)*72*g.u; y=g.cy+(-40+r*72)*g.u
        ki=cl((lt-st-i*0.02)/0.2)
        miss=i in (3,9,14,20,25,29,33,38,41,45,48,51)
        col=RD if miss else GR
        if ki>0:
            if miss: icon(g,'x',x,y,58,RD,ki)
            else: g.cr.set_source_rgba(*GR,ki); g.cr.arc(x,y,22*g.u,0,7); g.cr.fill()
    k2=ap(lt,st+0.9)
    g.text("MISSED 12 OF 53","Anton",100,g.cx,g.cy+400*g.u,RD,k2)
    g.text("BIG QUAKES · 2019–2023","Anton",48,g.cx,g.cy+470*g.u,GY,k2)

@vis('qmoney')
def _(g,b,lt,d,wt):
    g.text("NOW THE MONEY","Anton",110,g.cx,g.cy-480*g.u,YE,ap(lt,0))
    st=(wt('cut') or 1.5)-0.3; k=ap(lt,st)
    g.text("PROPOSED CUT","Anton",56,g.cx,g.cy-380*g.u,GY,k)
    v=25.2*eo(cl((lt-st)/1.0))
    g.text(f"-${v:.1f}M","Anton",180,g.cx,g.cy-220*g.u,RD,k)
    for i in range(6):
        f=cl((lt-st-i*0.08)/1.4); x=g.cx+(i-2.5)*130*g.u; y=g.cy-120*g.u+f*f*160*g.u
        if k>0: money_stack(g,x,y,3,GR,k*(1-0.8*f),100)
    sn=(wt('House') or 3.5)-0.2; kn=ap(lt,sn)
    g.box(g.cx-420*g.u,g.cy+90*g.u,840*g.u,120*g.u,22*g.u,DK,0.95*kn,GR,3,kn)
    g.text("HOUSE PANEL: NO CUT","Anton",70,g.cx,g.cy+175*g.u,GR,kn)
    se=(wt('expires') or wt('11th') or 5)-0.3; ke=ap(lt,se,0.3)
    if ke>0:
        g.push(g.cx,g.cy+380*g.u,lerp(1.5,1,ke),0.04); g.box(-300*g.u,-120*g.u,600*g.u,240*g.u,28*g.u,WH,0.97*ke)
        g.box(-300*g.u,-120*g.u,600*g.u,70*g.u,28*g.u,RD,ke); g.box(-300*g.u,-80*g.u,600*g.u,30*g.u,0,RD,ke)
        g.text("FUNDING ENDS","Anton",44,0,-70*g.u,WH,ke); g.text("DEC 11","Anton",120,0,90*g.u,BG,ke); g.pop()

@vis('qloop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    seismo(g,g.cx-440*g.u,g.cy-470*g.u,880*g.u,0.9,eo(cl(lt/1.0)),RD,6,start=0.3)
    g.text("LA WILL SHAKE AGAIN","Anton",92,g.cx,g.cy-330*g.u,WH,k0)
    st=(wt('phone') or 2)-0.2; kp=ap(lt,st)
    quake_phone(g,g.cx,g.cy+20*g.u,200,kp,kp*0.6,lt,0)
    g.text("?","Anton",260,g.cx,g.cy+110*g.u,YE,kp)
    kf=ap(lt,(wt('first') or 3)-0.2)
    g.text("WILL IT WARN YOU FIRST?","Anton",80,g.cx,g.cy+330*g.u,YE,kf)


# ---------------- Ep8 visuals (OpenAI cash burn)
def burn_meter(g,x,y,amt,col=RD,a=1.0,size=170):
    g.text(f"-${amt:,.0f}","Anton",size,x,y,col,a)

def flame(g,x,y,sz,t,a=1.0):
    cr=g.cr; s=sz*g.u
    for k,(col,sc) in enumerate(((RD,1.0),(YE,0.62))):
        w=math.sin(t*9+k)*0.06*s
        cr.set_source_rgba(*col,0.9*a); cr.move_to(x,y-s*sc+w); cr.curve_to(x+s*0.45*sc,y-s*0.35*sc,x+s*0.42*sc,y+s*0.3*sc,x,y+s*0.38*sc)
        cr.curve_to(x-s*0.42*sc,y+s*0.3*sc,x-s*0.45*sc,y-s*0.35*sc,x,y-s*sc+w); cr.fill()

@vis('ohook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-150*g.u,540*g.u,RD,0.22)
    g.text("OPENAI","Anton",110,g.cx,g.cy-470*g.u,WH,1.0)
    clockface(g,g.cx,g.cy-230*g.u,150*g.u,lt*2*math.pi,WH,1.0)
    pl=1.0+0.08*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy+10*g.u,pl); burn_meter(g,0,50*g.u,1427,RD,1.0,170); g.pop()
    g.text("EVERY SECOND","Anton",92,g.cx,g.cy+180*g.u,YE,1.0)
    for i in range(5):
        f=((lt*0.9+i*0.2)%1.0); x=g.cx+(i-2)*170*g.u; y=g.cy+250*g.u+f*240*g.u
        money_stack(g,x,y-40*g.u,2,GR,(1-f)*0.8,120)
    st=(wt('flinched') or 4)-0.2; k=ap(lt,st,0.3)
    if k>0:
        g.push(g.cx,g.cy+420*g.u,lerp(1.5,1,k),-0.05); g.box(-380*g.u,-80*g.u,760*g.u,160*g.u,24*g.u,RD,0.95*k); g.text("WALL ST FLINCHED","Anton",86,0,32*g.u,WH,k); g.pop()

@vis('oburn')
def _(g,b,lt,d,wt):
    g.text("2026 CASH BURN","Anton",90,g.cx,g.cy-470*g.u,WH,ap(lt,0))
    st=(wt('45') or wt('forty') or 1.5)-0.3; k=ap(lt,st)
    v=45*eo(cl((lt-st)/1.0))
    flame(g,g.cx,g.cy-210*g.u,230,lt,k)
    g.text(f"${v:.0f} BILLION","Anton",150,g.cx,g.cy+60*g.u,RD,k)
    g.text("PROJECTED · THE INFORMATION","Anton",40,g.cx,g.cy+130*g.u,GY,k)
    s2=(wt('123') or wt('hundred') or 4)-0.3; k2=ap(lt,s2)
    g.box(g.cx-380*g.u,g.cy+210*g.u,760*g.u,200*g.u,28*g.u,DK,0.95*k2,YE,5,k2)
    g.text(f"${123*eo(cl((lt-s2)/0.8)):.0f}M","Anton",120,g.cx-120*g.u,g.cy+355*g.u,YE,k2)
    g.text("A DAY","Anton",80,g.cx+230*g.u,g.cy+345*g.u,WH,k2)

@vis('oplan')
def _(g,b,lt,d,wt):
    g.text("VS ITS OWN PLAN","Anton",96,g.cx,g.cy-470*g.u,WH,ap(lt,0))
    base=g.cy+250*g.u; p=eo(cl((lt-0.3)/1.2))
    for i,(lab,h,col) in enumerate((("PLAN",250,GY),("NOW",450,RD))):
        x=g.cx+(i-0.5)*380*g.u; hh=(h if i==0 else lerp(250,h,p))*g.u
        g.box(x-130*g.u,base-hh,260*g.u,hh,20*g.u,col,0.9)
        g.text(lab,"Anton",70,x,base+90*g.u,WH)
    st=(wt('80') or wt('eighty') or 1)-0.3; k=ap(lt,st,0.3)
    if k>0:
        g.push(g.cx,g.cy-300*g.u,lerp(1.5,1,k),0.05); g.box(-260*g.u,-85*g.u,520*g.u,170*g.u,24*g.u,RD,0.95*k); g.text("+80%","Anton",130,0,48*g.u,WH,k); g.pop()

@vis('orev')
def _(g,b,lt,d,wt):
    cr=g.cr; x0=g.cx-420*g.u; y0=g.cy-330*g.u; w=840*g.u; h=420*g.u
    g.box(x0-40*g.u,y0-150*g.u,w+80*g.u,h+250*g.u,30*g.u,DK,0.9,GY,2,0.6)
    g.text("REVENUE RUN RATE","Anton",56,x0,y0-75*g.u,GY,1,'l')
    p=eo(cl(lt/2.0))
    pts=[(0,0.95),(0.15,0.8),(0.3,0.62),(0.45,0.45),(0.55,0.3),(0.7,0.3),(0.85,0.31),(1,0.3)]
    cr.set_line_width(10*g.u); cr.set_line_join(1); cr.set_source_rgba(*CY,1); cr.move_to(x0,y0+pts[0][1]*h)
    for i in range(1,len(pts)):
        a_,b_=pts[i-1],pts[i]
        if b_[0]<=p: cr.line_to(x0+b_[0]*w,y0+b_[1]*h)
        else:
            f=(p-a_[0])/max(1e-6,b_[0]-a_[0]); cr.line_to(x0+lerp(a_[0],b_[0],f)*w,y0+lerp(a_[1],b_[1],f)*h); break
    cr.stroke()
    st=(wt('flat') or 2)-0.2; k=ap(lt,st,0.3)
    if k>0:
        cr.set_source_rgba(*YE,0.25*k); cr.rectangle(x0+0.55*w,y0,0.45*w,h); cr.fill()
        g.text("FLAT","Anton",120,x0+0.78*w,y0+0.75*h,YE,k)
    s2=(wt('50') or wt('fifty') or 3.5)-0.3; k2=ap(lt,s2)
    g.text("~$50B / YEAR","Anton",120,g.cx,g.cy+290*g.u,WH,k2)
    g.text("SAME AS 2 MONTHS AGO","Anton",62,g.cx,g.cy+400*g.u,GY,ap(lt,(wt('same') or 5)-0.2))

@vis('otarget')
def _(g,b,lt,d,wt):
    cr=g.cr; cx,cy=g.cx,g.cy-170*g.u
    g.text("Q4 TARGET","Anton",96,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    for r,col in ((300,RD),(220,WH),(140,RD),(60,WH)):
        cr.set_source_rgba(*col,0.9); cr.arc(cx,cy,r*g.u,0,7); cr.fill()
    p=eo(cl((lt-0.2)/0.6)); ax=lerp(cx-700*g.u,cx-260*g.u,p); ay=lerp(cy+300*g.u,cy+170*g.u,p)
    cr.set_source_rgba(*YE,1); cr.set_line_width(14*g.u); cr.move_to(ax-200*g.u,ay+60*g.u); cr.line_to(ax,ay); cr.stroke()
    cr.arc(ax,ay,22*g.u,0,7); cr.fill()
    st=(wt('20') or wt('twenty') or 1)-0.3; k=ap(lt,st,0.3)
    if k>0:
        g.push(g.cx,g.cy+290*g.u,lerp(1.5,1,k),-0.04); g.box(-320*g.u,-90*g.u,640*g.u,180*g.u,24*g.u,RD,0.95*k); g.text("~20% SHORT","Anton",120,0,44*g.u,WH,k); g.pop()
    g.text("SOURCE: WALL STREET JOURNAL","Anton",44,g.cx,g.cy+450*g.u,GY,ap(lt,1.0))

@vis('osell')
def _(g,b,lt,d,wt):
    g.text("FRIDAY, DEC 4","Anton",90,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    items=[("NVIDIA","7%",(wt('Nvidia') or 1.5)-0.2,7),("SOFTBANK","UP TO 10%",(wt('SoftBank') or 3)-0.2,10)]
    for i,(n,lab,st,pc) in enumerate(items):
        x=g.cx+(i-0.5)*440*g.u; top=g.cy-300*g.u; k=ap(lt,st); hh=eo(cl((lt-st)/0.9))*pc*45*g.u
        g.box(x-130*g.u,top,260*g.u,hh,20*g.u,RD,0.9*k)
        g.text("-"+lab,"Anton",76 if i else 100,x,top+hh+100*g.u,RD,k)
        g.text("ABOUT" if i==0 else "INTRADAY","Anton",40,x,top+hh+160*g.u,GY,k)
        g.text(n,"Anton",66,x,top-40*g.u,WH,k)
    cr=g.cr; cr.set_source_rgba(*GY,0.6); cr.set_line_width(3*g.u); cr.move_to(g.cx-420*g.u,g.cy-300*g.u); cr.line_to(g.cx+420*g.u,g.cy-300*g.u); cr.stroke()
    g.text("AI STOCKS TUMBLE","Anton",96,g.cx,g.cy+420*g.u,YE,ap(lt,0.2))

@vis('obet')
def _(g,b,lt,d,wt):
    g.text("THE BIG BET","Anton",110,g.cx,g.cy-480*g.u,YE,ap(lt,0))
    st=(wt('750') or wt('seven') or 1.5)-0.3; k=ap(lt,st)
    g.text(f"${750*eo(cl((lt-st)/1.0)):.0f} BILLION","Anton",140,g.cx,g.cy-300*g.u,WH,k)
    for i in range(10):
        kk=eb((lt-st-0.1-i*0.1)/0.3) if lt>st+0.1+i*0.1 else 0
        r,c=divmod(i,5); x=g.cx+(c-2)*170*g.u; y=g.cy-90*g.u+r*190*g.u
        g.push(x,y,max(0.01,kk)); icon(g,'chip',0,0,140,CY); g.pop()
    g.text("ON COMPUTING · THROUGH 2030","Anton",64,g.cx,g.cy+330*g.u,GY,ap(lt,(wt('computing') or 3)-0.2))

@vis('oipo')
def _(g,b,lt,d,wt):
    k=ap(lt,0)
    g.box(g.cx-300*g.u,g.cy-500*g.u,600*g.u,200*g.u,30*g.u,DK,0.95*k,CY,5,k)
    g.text("IPO 2027?","Anton",120,g.cx,g.cy-355*g.u,CY,k)
    st=(wt('proof') or 3)-0.3; k2=ap(lt,st)
    for i in range(3): icon(g,'person',g.cx+(i-1)*200*g.u,g.cy-90*g.u,150,WH,k2)
    g.text("INVESTORS WANT PROOF","Anton",86,g.cx,g.cy+110*g.u,WH,k2)
    s3=(wt('pays') or 5)-0.25; k3=ap(lt,s3,0.3)
    if k3>0:
        g.push(g.cx,g.cy+300*g.u,lerp(1.5,1,k3),-0.04); g.box(-340*g.u,-90*g.u,680*g.u,180*g.u,24*g.u,GR,0.95*k3); g.text("AI MUST PAY","Anton",120,0,44*g.u,BG,k3); g.pop()

@vis('oloop')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-150*g.u,520*g.u,RD,0.2)
    clockface(g,g.cx,g.cy-250*g.u,190*g.u,lt*2*math.pi,WH,1.0)
    st=(wt('1,400') or wt('1400') or 2)-0.3; k=ap(lt,st)
    burn_meter(g,g.cx,g.cy+110*g.u,1427,RD,k,170)
    g.text("PER TICK","Anton",80,g.cx,g.cy+220*g.u,YE,k)
    k3=ap(lt,(wt('Count') or 3.5)-0.2)
    g.text("COUNT AGAIN","Anton",110,g.cx,g.cy+400*g.u,WH,k3)


# ---------------- Ep9: jobs report paradox (5 Dec 2026)
def house(g,x,y,sz,col,a=1.0):
    cr=g.cr; s=sz*g.u; cr.set_source_rgba(*col,a); cr.new_path()
    cr.move_to(x-s*0.55,y-s*0.05); cr.line_to(x,y-s*0.55); cr.line_to(x+s*0.55,y-s*0.05); cr.close_path(); cr.fill()
    cr.rectangle(x-s*0.4,y-s*0.08,s*0.8,s*0.55); cr.fill()
    cr.set_source_rgba(*BG,a); cr.rectangle(x-s*0.1,y+s*0.15,s*0.2,s*0.32); cr.fill()
def tower(g,x,y,sz,col,a=1.0):
    cr=g.cr; s=sz*g.u; cr.set_source_rgba(*col,a); cr.new_path()
    cr.rectangle(x-s*0.35,y-s*0.55,s*0.7,s*1.02); cr.fill()
    cr.set_source_rgba(*BG,a)
    for r in range(4):
        for c in range(3): cr.rectangle(x-s*0.25+c*s*0.19,y-s*0.45+r*s*0.22,s*0.11,s*0.12); cr.fill()
def tri(g,x,y,sz,col,up,a=1.0):
    cr=g.cr; s=sz*g.u; cr.set_source_rgba(*col,a); cr.new_path()
    d=-1 if up else 1
    cr.move_to(x-s*0.5,y-d*s*0.3); cr.line_to(x+s*0.5,y-d*s*0.3); cr.line_to(x,y+d*s*0.45); cr.close_path(); cr.fill()
def stamp(g,txt,x,y,w,col,k,rot=-0.05,size=110,tc=WH):
    if k<=0: return
    g.push(x,y,lerp(1.5,1,k),rot); g.box(-w/2*g.u,-85*g.u,w*g.u,170*g.u,24*g.u,col,0.95*k); g.text(txt,"Anton",size,0,size*0.37*g.u,tc,k); g.pop()

@vis('jhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-300*g.u,520*g.u,RD,0.2)
    g.box(g.cx-420*g.u,g.cy-560*g.u,840*g.u,330*g.u,30*g.u,DK,0.95,RD,6,1)
    g.text("US JOBS · NOVEMBER","Anton",60,g.cx,g.cy-490*g.u,GY,1)
    pl=1.0+0.06*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy-330*g.u,pl); g.text("-6,000","Anton",170,0,55*g.u,RD,1); g.pop()
    g.box(g.cx-420*g.u,g.cy-170*g.u,840*g.u,330*g.u,30*g.u,DK,0.95,GR,6,1)
    g.text("UNEMPLOYMENT","Anton",70,g.cx,g.cy-70*g.u,GY,1)
    g.text("4.1%","Anton",130,g.cx-200*g.u,g.cy+80*g.u,WH,1)
    tri(g,g.cx,g.cy+30*g.u,90,GR,False,1)
    g.text("4.0%","Anton",130,g.cx+200*g.u,g.cy+80*g.u,GR,1)
    q=1+0.1*math.sin(lt*6)
    g.push(g.cx,g.cy+330*g.u,q); g.text("?","Anton",240,0,80*g.u,YE,1); g.pop()

@vis('jmiss')
def _(g,b,lt,d,wt):
    g.text("NOVEMBER JOBS","Anton",100,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    base=g.cy+80*g.u; cr=g.cr
    cr.set_source_rgba(*GY,0.7); cr.set_line_width(4*g.u); cr.move_to(g.cx-420*g.u,base); cr.line_to(g.cx+420*g.u,base); cr.stroke()
    s1=(wt('90,000') or wt('90') or 2.5)-0.3; k1=ap(lt,s1); h1=eo(cl((lt-s1)/0.9))*380*g.u
    x1=g.cx-200*g.u; g.box(x1-130*g.u,base-h1,260*g.u,max(1,h1),20*g.u,GY,0.9*k1)
    g.text("+90K","Anton",90,x1,base-h1-30*g.u,WH,k1); g.text("EXPECTED","Anton",60,x1,base+260*g.u,GY,k1)
    s2=(wt('shocked') or 0.8)-0.2; k2=ap(lt,s2); h2=eo(cl((lt-s2)/0.6))*40*g.u
    x2=g.cx+200*g.u; g.box(x2-130*g.u,base,260*g.u,max(1,h2),12*g.u,RD,0.95*k2)
    g.text("-6K","Anton",90,x2,base+150*g.u,RD,k2); g.text("ACTUAL","Anton",60,x2,base+260*g.u,RD,k2)
    stamp(g,"BIG MISS",g.cx,g.cy+450*g.u,560,RD,ap(lt,(wt('90,000') or 3)+0.8,0.3))

@vis('jrate')
def _(g,b,lt,d,wt):
    g.text("JOBLESS RATE","Anton",100,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    st=(wt('4.1') or 1.5)-0.3; k=ap(lt,st)
    p=eo(cl((lt-st-0.5)/0.8)); v=4.1-0.1*p
    g.text(f"{v:.1f}%","Anton",260,g.cx,g.cy-80*g.u,mix(WH,GR,p),k)
    tri(g,g.cx,g.cy+90*g.u,120,GR,False,k*p)
    k2=ap(lt,(wt('trick') or 4)-0.25,0.3)
    stamp(g,"HERE'S THE TRICK",g.cx,g.cy+380*g.u,780,YE,k2,0.04,100,BG)

@vis('jtwo')
def _(g,b,lt,d,wt):
    g.text("2 SURVEYS","Anton",120,g.cx,g.cy-480*g.u,YE,ap(lt,0))
    s1=(wt('businesses') or 2)-0.3; k1=ap(lt,s1); s2=(wt('households') or 3.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-460*g.u,g.cy-300*g.u,430*g.u,620*g.u,30*g.u,DK,0.95*k1,CY,5,k1)
    tower(g,g.cx-245*g.u,g.cy-40*g.u,300*eb(cl((lt-s1)/0.4)) if lt>s1 else 1,CY,k1)
    g.text("BUSINESSES","Anton",62,g.cx-245*g.u,g.cy+230*g.u,WH,k1)
    g.box(g.cx+30*g.u,g.cy-300*g.u,430*g.u,620*g.u,30*g.u,DK,0.95*k2,GR,5,k2)
    house(g,g.cx+245*g.u,g.cy-40*g.u,300*eb(cl((lt-s2)/0.4)) if lt>s2 else 1,GR,k2)
    g.text("HOUSEHOLDS","Anton",62,g.cx+245*g.u,g.cy+230*g.u,WH,k2)
    g.text("JOBS COUNT","Anton",52,g.cx-245*g.u,g.cy+290*g.u,GY,k1); g.text("JOBLESS RATE","Anton",52,g.cx+245*g.u,g.cy+290*g.u,GY,k2)

@vis('jvanish')
def _(g,b,lt,d,wt):
    g.text("WHO COUNTS?","Anton",110,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    g.box(g.cx-440*g.u,g.cy-330*g.u,880*g.u,440*g.u,30*g.u,DK,0.9,YE,5,ap(lt,0.1))
    g.text("UNEMPLOYED = LOOKING","Anton",62,g.cx,g.cy-250*g.u,YE,ap(lt,(wt('looking') or 2)-0.3))
    sv=(wt('vanish') or 4.5)-0.4; f=eo(cl((lt-sv)/0.8))
    for i in range(5):
        x=g.cx+(i-2)*160*g.u; y=g.cy-40*g.u
        if i==4: y+=f*220*g.u; a=1-f; col=mix(WH,RD,f)
        else: a=1; col=WH
        icon(g,'person',x,y,130,col,a)
    k=ap(lt,sv+0.4,0.3)
    stamp(g,"STOP LOOKING = NOT COUNTED",g.cx,g.cy+480*g.u,940,RD,k,-0.03,68)

@vis('jsplit')
def _(g,b,lt,d,wt):
    g.text("NOVEMBER · HOUSEHOLDS","Anton",72,g.cx,g.cy-490*g.u,GY,ap(lt,0))
    s1=(wt('200,000') or wt('200') or 1.5)-0.3; k1=ap(lt,s1)
    k0=ap(lt,0.1)
    g.box(g.cx-440*g.u,g.cy-410*g.u,880*g.u,300*g.u,30*g.u,DK,0.95*k0,GR,5,k0)
    g.box(g.cx-440*g.u,g.cy-40*g.u,880*g.u,300*g.u,30*g.u,DK,0.95*k0,YE,5,k0)
    g.text("?","Anton",140,g.cx,g.cy-210*g.u,GY,k0*(1-k1)); g.text("?","Anton",140,g.cx,g.cy+160*g.u,GY,k0*(1-ap(lt,(wt('22,000') or 4)-0.3)))
    g.text(f"-{200*eo(cl((lt-s1)/0.8)):.0f},000","Anton",140,g.cx,g.cy-210*g.u,GR,k1)
    g.text("FEWER UNEMPLOYED","Anton",54,g.cx,g.cy-140*g.u,WH,k1)
    s2=(wt('22,000') or wt('22') or 4)-0.3; k2=ap(lt,s2)
    g.box(g.cx-440*g.u,g.cy-40*g.u,880*g.u,300*g.u,30*g.u,DK,0.95*k2,YE,5,k2)
    g.text(f"+{22*eo(cl((lt-s2)/0.6)):.0f},000","Anton",140,g.cx,g.cy+160*g.u,YE,k2)
    g.text("MORE WITH JOBS","Anton",54,g.cx,g.cy+230*g.u,WH,k2)
    stamp(g,"ONLY?!",g.cx,g.cy+430*g.u,420,RD,ap(lt,s2+0.9,0.3),0.05)

@vis('jshrink')
def _(g,b,lt,d,wt):
    g.text("LABOR FORCE","Anton",110,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    st=(wt('178,000') or wt('178') or 1.8)-0.3; p=eo(cl((lt-st)/1.0))
    cols=8; rows=5
    for i in range(cols*rows):
        r,c=divmod(i,cols); x=g.cx+(c-3.5)*110*g.u; y=g.cy-270*g.u+r*120*g.u
        gone=(i>=cols*rows-6)
        a=1-p if gone else 1
        icon(g,'person',x,y+(p*60*g.u if gone else 0),85,RD if gone and p>0.1 else WH,a)
    g.text(f"-{178*p:.0f},000","Anton",150,g.cx,g.cy+400*g.u,RD,ap(lt,st))
    g.text("PEOPLE OUT","Anton",60,g.cx,g.cy+470*g.u,GY,ap(lt,st+0.3))

@vis('jrevise')
def _(g,b,lt,d,wt):
    g.text("AND THERE'S MORE","Anton",100,g.cx,g.cy-480*g.u,YE,ap(lt,0))
    items=[("SEPTEMBER","+60K","+3K",(wt('earlier') or wt('Two') or 0.8)-0.2),("OCTOBER","+165K","+144K",(wt('revised') or 2)-0.2)]
    for i,(m,a_,b_,st) in enumerate(items):
        y=g.cy-270*g.u+i*270*g.u; k=ap(lt,st)
        g.box(g.cx-440*g.u,y-100*g.u,880*g.u,210*g.u,26*g.u,DK,0.95*k,GY,3,k)
        g.text(m,"Anton",56,g.cx-300*g.u,y+20*g.u,GY,k)
        g.text(a_,"Anton",84,g.cx+20*g.u,y+30*g.u,WH,k)
        kk=ap(lt,st+0.5,0.3)
        if kk>0:
            cr=g.cr; cr.set_source_rgba(*RD,kk); cr.set_line_width(10*g.u); w=g.tw(a_,"Anton",84)
            cr.move_to(g.cx+20*g.u-w/2,y); cr.line_to(g.cx+20*g.u-w/2+w*kk,y); cr.stroke()
        g.text(b_,"Anton",84,g.cx+270*g.u,y+30*g.u,RD,kk)
    s3=(wt('78,000') or wt('78') or 3.5)-0.3
    stamp(g,"-78K REVISED AWAY",g.cx,g.cy+330*g.u,820,RD,ap(lt,s3,0.3),-0.04,100)

@vis('jloop')
def _(g,b,lt,d,wt):
    g.text("NEXT TIME IT DROPS","Anton",96,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    tri(g,g.cx,g.cy-330*g.u,110,GR,False,ap(lt,0.2))
    s1=(wt('find') or 2.5)-0.3; k1=ap(lt,s1)
    g.box(g.cx-440*g.u,g.cy-180*g.u,880*g.u,220*g.u,30*g.u,DK,0.95*k1,GR,5,k1)
    icon(g,'check',g.cx-330*g.u,g.cy-70*g.u,120,GR,k1); g.text("FOUND WORK?","Anton",96,g.cx+60*g.u,g.cy-35*g.u,WH,k1)
    s2=(wt('looking') or 4)-0.3; k2=ap(lt,s2)
    g.box(g.cx-440*g.u,g.cy+90*g.u,880*g.u,220*g.u,30*g.u,DK,0.95*k2,RD,5,k2)
    icon(g,'x',g.cx-330*g.u,g.cy+200*g.u,120,RD,k2); g.text("STOPPED LOOKING?","Anton",86,g.cx+60*g.u,g.cy+232*g.u,WH,k2)
    q=1+0.1*math.sin(lt*6)
    g.push(g.cx,g.cy+470*g.u,q); g.text("?","Anton",160,0,55*g.u,YE,ap(lt,s2+0.3)); g.pop()


# ---------------- Ep10 visuals (P = BQP rumor -> bitcoin + quantum stocks)
def laptop(g,x,y,sz,col=CY,a=1.0):
    s=sz*g.u
    g.box(x-s*0.42,y-s*0.42,s*0.84,s*0.56,s*0.05,DK,0.95*a,col,4,a)
    g.box(x-s*0.36,y-s*0.36,s*0.72,s*0.44,s*0.03,mix(col,BG,0.75),a)
    g.box(x-s*0.55,y+s*0.16,s*1.1,s*0.1,s*0.04,col,a)

def qchip(g,x,y,sz,col=(0.65,0.45,1.0),a=1.0,t=0.0):
    cr=g.cr; s=sz*g.u; g.glow(x,y,s*0.8,col,0.18*a)
    cr.set_source_rgba(*col,a); cr.set_line_width(s*0.04)
    for k in range(3):
        cr.save(); cr.translate(x,y); cr.rotate(k*math.pi/3+t*0.6); cr.scale(1,0.38); cr.arc(0,0,s*0.45,0,7); cr.restore(); cr.stroke()
    cr.arc(x,y,s*0.1,0,7); cr.fill()

def xpost(g,x,y,w,h,lines,a=1.0,col=WH):
    s=g.u; g.box(x-w/2*s,y-h/2*s,w*s,h*s,26*s,DK,0.96*a,GY,3,0.8*a)
    g.cr.set_source_rgba(*GY,a); g.cr.arc(x-w/2*s+70*s,y-h/2*s+70*s,34*s,0,7); g.cr.fill()
    g.box(x-w/2*s+125*s,y-h/2*s+48*s,220*s,18*s,8*s,GY,0.8*a); g.box(x-w/2*s+125*s,y-h/2*s+78*s,150*s,14*s,7*s,GY,0.5*a)
    g.text("X","Anton",54,x+w/2*s-60*s,y-h/2*s+90*s,WH,a)
    for i,(t_,c_,sz_) in enumerate(lines): g.text(t_,"Anton",sz_,x,y-h/2*s+190*s+i*sz_*1.15*s,c_,a)

@vis('phook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy+170*g.u,480*g.u,RD,0.18)
    xpost(g,g.cx,g.cy-330*g.u,880,330,[("“YOUR LAPTOP CAN DO",WH,70),("WHAT QUANTUM CAN”",YE,70)])
    st=(wt('crashed') or 3.5)-0.25; kc=cl((lt-st)/0.5)
    sh=(math.sin(lt*60)*8*g.u*(1-cl((lt-st-0.5)/0.4))) if kc>0 else 0
    btc_coin(g,g.cx-200*g.u+sh,g.cy+150*g.u,280,YE,1.0,kc)
    x0=g.cx-10*g.u; y0=g.cy+10*g.u
    downchart(g,x0,y0,330*g.u,300*g.u,lerp(0.5,1.0,eo(cl(lt/max(0.3,st+0.5)))))
    g.text("$41K","Anton",130,g.cx+170*g.u,g.cy+380*g.u,RD,1.0)
    g.text("BITCOIN","Anton",60,g.cx-200*g.u,g.cy+360*g.u,YE,1.0)
    stamp(g,"BITCOIN CRASHED",g.cx,g.cy+520*g.u,760,RD,ap(lt,st,0.3),-0.05,96)

@vis('pmean')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("P = BQP","Anton",170,g.cx,g.cy-320*g.u,YE,k0)
    g.text("THE CLAIM","Anton",56,g.cx,g.cy-560*g.u,GY,k0)
    s1=(wt('normal') or 2)-0.2; s2=(wt('quantum') or 4.5)-0.2
    j=eo(cl((lt-s2-0.8)/0.8)); off=lerp(250,190,j)
    k1=ap(lt,s1); k2=ap(lt,s2)
    g.cr.set_source_rgba(*CY,0.9*k1); g.cr.set_line_width(6*g.u); g.cr.arc(g.cx-off*g.u,g.cy+60*g.u,220*g.u,0,7); g.cr.stroke()
    laptop(g,g.cx-off*g.u,g.cy+60*g.u,220,CY,k1); g.text("P","Anton",90,g.cx-off*g.u,g.cy-60*g.u,CY,k1)
    g.text("NORMAL","Anton",60,g.cx-250*g.u,g.cy+360*g.u,CY,k1); g.text("COMPUTER","Anton",44,g.cx-250*g.u,g.cy+415*g.u,GY,k1)
    pc=(0.65,0.45,1.0)
    g.cr.set_source_rgba(*pc,0.9*k2); g.cr.set_line_width(6*g.u); g.cr.arc(g.cx+off*g.u,g.cy+60*g.u,220*g.u,0,7); g.cr.stroke()
    qchip(g,g.cx+off*g.u,g.cy+80*g.u,230,pc,k2,lt); g.text("BQP","Anton",80,g.cx+off*g.u,g.cy-60*g.u,pc,k2)
    g.text("QUANTUM","Anton",60,g.cx+250*g.u,g.cy+360*g.u,pc,k2); g.text("COMPUTER","Anton",44,g.cx+250*g.u,g.cy+415*g.u,GY,k2)
    g.text("=","Anton",130,g.cx,g.cy+110*g.u,WH,j)

@vis('pwhy')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("IF THEY'RE EQUAL...","Anton",96,g.cx,g.cy-480*g.u,WH,k0)
    laptop(g,g.cx-240*g.u,g.cy-200*g.u,280,CY,k0)
    s1=(wt('crack') or 2)-0.2; k1=ap(lt,s1)
    g.text("→","Anton",130,g.cx,g.cy-170*g.u,WH,k1)
    padlock(g,g.cx+240*g.u,g.cy-210*g.u,220,0.7*cl((lt-s1-0.4)/0.6),cl((lt-s1)/0.8),YE,max(0.01,k0))
    s2=(wt('math') or 2.5)-0.2; k2=ap(lt,s2)
    btc_coin(g,g.cx-160*g.u,g.cy+130*g.u,150,YE,k2)
    g.text("WALLETS","Anton",90,g.cx+90*g.u,g.cy+162*g.u,YE,k2)
    s3=(wt('No') or 4.5)-0.2; k3=ap(lt,s3)
    qchip(g,g.cx,g.cy+390*g.u,160,GY,k3,lt)
    if k3>0: icon(g,'x',g.cx,g.cy+390*g.u,200,RD,k3)
    g.text("NO QUANTUM NEEDED","Anton",70,g.cx,g.cy+560*g.u,RD,k3)

@vis('pproof')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    xpost(g,g.cx,g.cy-330*g.u,880,330,[("“OPENAI HAS PROOF.",WH,62),("TOLD U.S. INTELLIGENCE”",WH,62)],k0)
    rows=[("SOURCES","UNNAMED",(wt('Unnamed') or 3.5)-0.25),("PAPER","NONE",(wt('None') or 5)-0.25)]
    for i,(l,v,st) in enumerate(rows):
        y=g.cy+60*g.u+i*230*g.u; k=ap(lt,0.2+i*0.25); kk=ap(lt,st,0.3)
        g.box(g.cx-440*g.u,y-90*g.u,880*g.u,180*g.u,26*g.u,DK,0.95*k,RD if kk>0.5 else GY,4,k)
        g.text(l,"Anton",60,g.cx-400*g.u,y+22*g.u,GY,k,'l')
        g.text(v if kk>0 else "?","Anton",80,g.cx+170*g.u,y+30*g.u,RD if kk>0 else YE,max(k,kk))
        if kk>0: icon(g,'x',g.cx+390*g.u,y,90,RD,kk)

@vis('pcrash')
def _(g,b,lt,d,wt):
    cr=g.cr; x0=g.cx-420*g.u; y0=g.cy-300*g.u; w=840*g.u; h=520*g.u
    g.box(x0-40*g.u,y0-150*g.u,w+80*g.u,h+260*g.u,30*g.u,DK,0.9,GY,2,0.6)
    g.text("BITCOIN · FRI DEC 4","Anton",50,x0,y0-80*g.u,GY,1,'l')
    p=eo(cl(lt/1.8))
    pts=[(0,0.04),(0.1,0.1),(0.2,0.06),(0.3,0.22),(0.4,0.18),(0.5,0.4),(0.6,0.35),(0.7,0.62),(0.8,0.58),(0.9,0.86),(1,0.97)]
    ex,ey=downchart(g,x0,y0,w,h,p,RD,10,pts)
    g.glow(ex,ey,60*g.u,RD,0.5); cr.set_source_rgba(*RD,1); cr.arc(ex,ey,14*g.u,0,7); cr.fill()
    price=int(lerp(52700,41900,p)/100)*100
    g.text(f"${price:,}","Anton",140,g.cx+380*g.u,y0+60*g.u,WH,1,'r')
    st=(wt('42,000') or wt('42') or 1.5)-0.2
    stamp(g,"BELOW $42K",g.cx,g.cy+330*g.u,600,RD,ap(lt,st,0.3),-0.04,120)
    g.text("LOWEST SINCE EARLY 2024","Anton",70,g.cx,g.cy+500*g.u,YE,ap(lt,(wt('lowest') or 3)-0.2))

@vis('pliq')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.text("CRYPTO BETS WIPED OUT","Anton",80,g.cx,g.cy-470*g.u,WH,k)
    v=eo(cl(lt/1.4))
    g.text(f"${v*4.3:.1f}B","Anton",210,g.cx,g.cy-250*g.u,RD,k)
    g.text("IN 24 HOURS","Anton",64,g.cx,g.cy-150*g.u,GY,ap(lt,0.5))
    st=(wt('wiped') or 2.5)-0.3; k2=ap(lt,0.2)
    for i in range(7):
        f=cl((lt-st-i*0.08)/1.4); x=g.cx+(i-3)*130*g.u; y=g.cy+80*g.u+f*f*320*g.u
        money_stack(g,x,y,4,GR,k2*(1-0.75*f),110)

@vis('pquant')
def _(g,b,lt,d,wt):
    g.text("THE TWIST","Anton",120,g.cx,g.cy-480*g.u,YE,ap(lt,0))
    names=["IONQ","RIGETTI","D-WAVE"]; st=(wt('Quantum') or 1)-0.2; pc=(0.65,0.45,1.0)
    base=g.cy-330*g.u
    for i,n in enumerate(names):
        x=g.cx+(i-1)*290*g.u; k=ap(lt,st+i*0.15); dd=eo(cl((lt-st-0.3-i*0.15)/0.9))
        g.box(x-100*g.u,base,200*g.u,(60+dd*150)*g.u,18*g.u,RD,0.9*k)
        g.text(n,"Anton",52,x,base-25*g.u,WH,k)
    g.text("-10%+","Anton",130,g.cx,g.cy+130*g.u,RD,ap(lt,(wt('ten') or 3)-0.2))
    s2=(wt('who') or 5)-0.25; k2=ap(lt,s2)
    laptop(g,g.cx-200*g.u,g.cy+320*g.u,180,CY,k2); g.text(">","Anton",120,g.cx,g.cy+350*g.u,WH,k2); qchip(g,g.cx+200*g.u,g.cy+310*g.u,180,pc,k2,lt)
    g.text("WHO NEEDS QUANTUM?","Anton",80,g.cx,g.cy+520*g.u,YE,k2)

@vis('pdeny')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("OPENAI RESEARCHER","Anton",80,g.cx,g.cy-470*g.u,GY,k0)
    s1=(wt('replied') or 1.5)-0.2; k1=eb((lt-s1)/0.4) if lt>s1 else 0
    if k1>0:
        g.push(g.cx,g.cy-170*g.u,max(0.01,k1)); g.box(-440*g.u,-180*g.u,880*g.u,360*g.u,40*g.u,WH,0.97)
        g.cr.set_source_rgba(*WH,0.97); g.cr.move_to(-260*g.u,170*g.u); g.cr.line_to(-330*g.u,250*g.u); g.cr.line_to(-180*g.u,175*g.u); g.cr.fill()
        g.text("“WE DO NOT HAVE","Anton",84,0,-30*g.u,BG); g.text("THIS RESULT”","Anton",84,0,75*g.u,BG); g.pop()
    s2=(wt('not') or 3)-0.1
    stamp(g,"DENIED",g.cx,g.cy+300*g.u,520,RD,ap(lt,s2,0.3),-0.06,130)
    g.text("WITHIN HOURS","Anton",64,g.cx,g.cy+470*g.u,YE,ap(lt,s2+0.5))

@vis('ploop')
def _(g,b,lt,d,wt):
    items=[("NO PROOF",(wt('proof') or 0.6)-0.3),("NO PAPER",(wt('paper') or 1.4)-0.3)]
    for i,(t_,st) in enumerate(items):
        k=ap(lt,st); y=g.cy-430*g.u+i*150*g.u
        icon(g,'x',g.cx-300*g.u,y-35*g.u,100,RD,k); g.text(t_,"Anton",110,g.cx+60*g.u,y,WH,k)
    s3=(wt('Billions') or 2.2)-0.3; g.text("BILLIONS GONE","Anton",120,g.cx,g.cy-70*g.u,RD,ap(lt,s3))
    s4=(wt('took') or 3.2)-0.3; k4=ap(lt,s4)
    g.text("ALL IT TOOK:","Anton",70,g.cx,g.cy+110*g.u,GY,k4)
    stamp(g,"1 POST",g.cx,g.cy+290*g.u,460,YE,ap(lt,s4+0.4,0.3),-0.05,140,BG)


# ---------------- Ep11 visuals (Nvidia late 10-Q)
NG=(0.46,0.73,0.0)
def doc(g,x,y,sz,col=WH,a=1.0,title="10-Q",rot=0.0,lines=6):
    s=sz*g.u; g.push(x,y,1.0,rot)
    g.box(-s*0.38,-s*0.5,s*0.76,s,s*0.04,DK,0.97*a,col,4,a)
    g.box(-s*0.38,-s*0.5,s*0.76,s*0.2,s*0.04,col,0.9*a)
    g.text(title,"Anton",sz*0.13,0,-s*0.355,BG,a)
    for i in range(lines):
        w=s*(0.56 if i%3 else 0.4); g.box(-s*0.28,-s*0.22+i*s*0.11,w,s*0.035,s*0.017,GY,0.7*a)
    g.pop()

def nchip(g,x,y,sz,col=NG,a=1.0):
    cr=g.cr; s=sz*g.u; g.glow(x,y,s*0.9,col,0.2*a)
    g.box(x-s*0.4,y-s*0.4,s*0.8,s*0.8,s*0.08,DK,0.97*a,col,5,a)
    cr.set_source_rgba(*col,a); cr.set_line_width(s*0.035)
    for k in range(5):
        o=-s*0.32+k*s*0.16
        for (x1,y1,x2,y2) in ((x+o,y-s*0.4,x+o,y-s*0.52),(x+o,y+s*0.4,x+o,y+s*0.52),(x-s*0.4,y+o,x-s*0.52,y+o),(x+s*0.4,y+o,x+s*0.52,y+o)):
            cr.move_to(x1,y1); cr.line_to(x2,y2)
    cr.stroke()
    g.text("NVDA","Anton",sz*0.2,x,y+sz*0.07*g.u,col,a)

def calendar(g,x,y,sz,top,big,sub,col=RD,a=1.0):
    s=sz*g.u
    g.box(x-s*0.5,y-s*0.5,s,s*1.05,s*0.08,WH,0.97*a)
    g.box(x-s*0.5,y-s*0.5,s,s*0.26,s*0.08,col,a); g.box(x-s*0.5,y-s*0.34,s,s*0.1,0,col,a)
    g.text(top,"Anton",sz*0.14,x,y-s*0.32,WH,a)
    g.text(big,"Anton",sz*0.5,x,y+s*0.3,BG,a)
    g.text(sub,"Anton",sz*0.1,x,y+s*0.46,mix(BG,GY,0.4),a)

@vis('nhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy+150*g.u,500*g.u,RD,0.18)
    k0=1.0; sh=math.sin(lt*50)*5*g.u*cl((lt-0.4)*3)*cl((1.5-lt)*2)
    doc(g,g.cx-230*g.u+sh,g.cy-300*g.u,330,GY,k0,"10-Q",-0.08)
    nchip(g,g.cx+230*g.u,g.cy-300*g.u,260,NG,k0)
    stamp(g,"LATE",g.cx-230*g.u,g.cy-300*g.u,330,RD,1.0,-0.18,120)
    s2=(wt('wiped') or 3)-0.3
    g.text("WHAT DID IT COST?","Anton",96,g.cx,g.cy+200*g.u,WH,1-ap(lt,s2-0.3,0.25))
    s2=(wt('wiped') or 3)-0.3; v=eo(cl((lt-s2)/1.2))
    g.text(f"-${int(v*270)}B","Anton",210,g.cx,g.cy+200*g.u,RD,ap(lt,s2))
    g.text("IN ONE DAY","Anton",70,g.cx,g.cy+320*g.u,YE,ap(lt,s2+0.4))

@vis('nreport')
def _(g,b,lt,d,wt):
    g.text("EVERY QUARTER","Anton",90,g.cx,g.cy-480*g.u,GY,ap(lt,0))
    s1=(wt('card') or 1.8)-0.3; k1=ap(lt,s1)
    for i in range(3):
        doc(g,g.cx+(i-1)*70*g.u,g.cy-150*g.u+(1-k1)*200*g.u,420,WH if i==2 else GY,k1*(0.4+0.3*i),"10-Q",(i-1)*0.08)
    s2=(wt('due') or 4)-0.3; k2=ap(lt,s2)
    g.box(g.cx-380*g.u,g.cy+170*g.u,760*g.u,170*g.u,30*g.u,DK,0.95*k2,YE,5,k2)
    g.text("DUE: FRI, DEC 4","Anton",96,g.cx,g.cy+290*g.u,YE,k2)
    g.text("REPORT CARD FOR INVESTORS","Anton",54,g.cx,g.cy+430*g.u,WH,ap(lt,s1+0.4))

@vis('nnote')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); doc(g,g.cx,g.cy-210*g.u,520,GY,k0,"NT 10-Q",0.0,7)
    s1=(wt('more') or 2.5)-0.3; k1=eb((lt-s1)/0.4) if lt>s1 else 0
    if k1>0:
        g.push(g.cx,g.cy+240*g.u,max(0.01,k1),-0.03); g.box(-430*g.u,-130*g.u,860*g.u,260*g.u,40*g.u,WH,0.97)
        g.text("“WE NEED","Anton",90,0,-10*g.u,BG); g.text("MORE TIME”","Anton",90,0,90*g.u,RD); g.pop()
    g.text("NOTICE OF LATE FILING","Anton",56,g.cx,g.cy-520*g.u,YE,k0)

@vis('nprobe')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("INVESTIGATION","Anton",110,g.cx,g.cy-480*g.u,RD,k0)
    s1=(wt('board') or 1)-0.3; k1=ap(lt,s1)
    for i in range(5):
        icon(g,'person',g.cx-320*g.u+i*80*g.u,g.cy-260*g.u,90,GY,k1)
    g.text("THE BOARD","Anton",60,g.cx-160*g.u,g.cy-130*g.u,GY,k1)
    s2=(wt('CEO') or 2.5)-0.3; k2=ap(lt,s2)
    g.cr.set_source_rgba(*YE,0.9*k2); g.cr.set_line_width(6*g.u); g.cr.arc(g.cx+300*g.u,g.cy-250*g.u,110*g.u,0,7); g.cr.stroke()
    icon(g,'person',g.cx+300*g.u,g.cy-250*g.u,150,YE,k2); g.text("CEO","Anton",60,g.cx+300*g.u,g.cy-90*g.u,YE,k2)
    g.text("→","Anton",110,g.cx+150*g.u,g.cy-215*g.u,WH,k2)
    s3=(wt('export') or 5)-0.3; k3=ap(lt,s3)
    g.box(g.cx-420*g.u,g.cy+40*g.u,840*g.u,200*g.u,30*g.u,DK,0.95*k3,RD,5,k3)
    icon(g,'chip',g.cx-300*g.u,g.cy+140*g.u,120,NG,k3); icon(g,'globe',g.cx-140*g.u,g.cy+140*g.u,110,CY,k3)
    g.text("EXPORTS?","Anton",100,g.cx+170*g.u,g.cy+178*g.u,WH,k3)

@vis('nchecks')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("ITS OWN PAST CHECKS","Anton",84,g.cx,g.cy-490*g.u,WH,k0)
    s1=(wt('relied') or 2)-0.4
    stamp(g,"DON'T RELY ON",g.cx,g.cy-320*g.u,780,RD,ap(lt,s1,0.3),-0.04,100)
    s2=(wt('numbers') or 4)-0.3; k2=ap(lt,s2)
    g.box(g.cx-430*g.u,g.cy-120*g.u,860*g.u,180*g.u,28*g.u,DK,0.95*k2,GR,5,k2)
    g.text("THE NUMBERS","Anton",80,g.cx-60*g.u,g.cy+5*g.u,WH,k2); icon(g,'check',g.cx+330*g.u,g.cy-30*g.u,110,GR,k2)
    k3=ap(lt,s2+1.0)
    g.box(g.cx-430*g.u,g.cy+110*g.u,860*g.u,180*g.u,28*g.u,DK,0.95*k3,RD,5,k3)
    g.text("THE CHECKS","Anton",80,g.cx-60*g.u,g.cy+235*g.u,WH,k3); icon(g,'x',g.cx+330*g.u,g.cy+200*g.u,110,RD,k3)
    g.text("“MATERIAL WEAKNESS”","Anton",64,g.cx,g.cy+430*g.u,YE,ap(lt,s2+1.4))

@vis('ncrash')
def _(g,b,lt,d,wt):
    cr=g.cr; x0=g.cx-420*g.u; y0=g.cy-300*g.u; w=840*g.u; h=500*g.u
    g.box(x0-40*g.u,y0-150*g.u,w+80*g.u,h+260*g.u,30*g.u,DK,0.9,GY,2,0.6)
    g.text("NVIDIA · FRI DEC 4","Anton",50,x0,y0-80*g.u,GY,1,'l')
    p=eo(cl(lt/1.6))
    pts=[(0,0.05),(0.12,0.1),(0.24,0.07),(0.36,0.25),(0.48,0.22),(0.6,0.45),(0.72,0.5),(0.84,0.78),(1,0.92)]
    ex,ey=downchart(g,x0,y0,w,h,p,RD,10,pts)
    g.glow(ex,ey,60*g.u,RD,0.5); cr.set_source_rgba(*RD,1); cr.arc(ex,ey,14*g.u,0,7); cr.fill()
    g.text(f"-{p*7.8:.1f}%","Anton",150,g.cx+380*g.u,y0+80*g.u,RD,1,'r')
    st=(wt('8') or wt('eight') or 1.6)-0.2
    stamp(g,"$138.81 CLOSE",g.cx,g.cy+340*g.u,700,RD,ap(lt,st,0.3),-0.04,100)

@vis('ncal')
def _(g,b,lt,d,wt):
    g.text("NEW DEADLINE","Anton",110,g.cx,g.cy-480*g.u,YE,ap(lt,0))
    k=eb(cl(lt/0.5)) if lt>0 else 0
    g.push(g.cx,g.cy-50*g.u,max(0.01,k),-0.03); calendar(g,0,0,560,"DECEMBER","9","WEDNESDAY",RD,1.0); g.pop()
    g.text("5 EXTRA DAYS. THAT'S IT.","Anton",70,g.cx,g.cy+420*g.u,WH,ap(lt,1.2))

@vis('nclock')
def _(g,b,lt,d,wt):
    s1=(wt('warning') or 1.2)-0.3; k1=ap(lt,s1)
    g.box(g.cx-330*g.u,g.cy-560*g.u,660*g.u,300*g.u,24*g.u,WH,0.96*k1)
    g.box(g.cx-330*g.u,g.cy-560*g.u,660*g.u,70*g.u,24*g.u,RD,k1)
    g.text("NASDAQ NOTICE","Anton",50,g.cx,g.cy-505*g.u,WH,k1)
    for i in range(3): g.box(g.cx-260*g.u,g.cy-450*g.u+i*55*g.u,(520 if i<2 else 300)*g.u,22*g.u,10*g.u,GY,0.8*k1)
    s2=(wt('180') or 3.5)-0.3; k2=ap(lt,s2); p=cl((lt-s2)/2.2)
    days=int(lerp(0,180,eo(p)))
    clockface(g,g.cx-250*g.u,g.cy+30*g.u,150*g.u,p*2*math.pi,YE,k2)
    g.text(f"{days}","Anton",190,g.cx+150*g.u,g.cy+90*g.u,YE,k2); g.text("DAYS","Anton",64,g.cx+150*g.u,g.cy+170*g.u,GY,k2)
    s3=(wt('delisting') or 6)-0.3
    stamp(g,"OR DELISTING",g.cx,g.cy+390*g.u,700,RD,ap(lt,s3,0.3),-0.04,110)

@vis('nloop')
def _(g,b,lt,d,wt):
    k=ap(lt,0); g.push(g.cx,g.cy-250*g.u,0.75); calendar(g,0,0,420,"DECEMBER","9","WEDNESDAY",RD,k); g.pop()
    g.text("ALL EYES ON","Anton",80,g.cx,g.cy+50*g.u,GY,k)
    g.text("WEDNESDAY","Anton",150,g.cx,g.cy+200*g.u,YE,k)
    s2=(wt('last') or 2.2)-0.3; k2=ap(lt,s2)
    doc(g,g.cx,g.cy+470*g.u,220,GY,k2,"10-Q",0.06)
    stamp(g,"LATE",g.cx,g.cy+470*g.u,220,RD,ap(lt,s2+0.5,0.3),-0.18,80)

# ---------------- Ep12: 23-hour trading
def moon(g,x,y,r,a=1.0):
    cr=g.cr; g.glow(x,y,r*2.2,YE,0.25*a); cr.set_source_rgba(*YE,a); cr.arc(x,y,r,0,7); cr.fill()
    cr.set_source_rgba(*BG2,a); cr.arc(x+r*0.45,y-r*0.25,r*0.85,0,7); cr.fill(); cr.new_path()
def sun(g,x,y,r,t=0.0,a=1.0):
    cr=g.cr; g.glow(x,y,r*2.4,YE,0.3*a); cr.set_source_rgba(*YE,a); cr.arc(x,y,r,0,7); cr.fill()
    cr.set_line_width(r*0.14); cr.set_line_cap(1)
    for i in range(10):
        an=i/10*6.283+t*0.5; cr.move_to(x+math.cos(an)*r*1.3,y+math.sin(an)*r*1.3); cr.line_to(x+math.cos(an)*r*1.65,y+math.sin(an)*r*1.65)
    cr.stroke(); cr.set_line_cap(0)
def ring24(g,cx,cy,r,fill,col=GR,gapcol=RD,a=1.0,lw=48,hi=0.0):
    cr=g.cr; n=24
    for i in range(n):
        a0=-math.pi/2+i/n*2*math.pi+0.025; a1=-math.pi/2+(i+1)/n*2*math.pi-0.025
        on=i<fill*23
        c=gapcol if i==23 else (col if on else DK)
        al=a*(1.0 if (i==23 or on) else 0.6)
        w=lw*(1+0.35*hi) if i==23 else lw
        cr.set_source_rgba(*c,al); cr.set_line_width(w*g.u); cr.arc(cx,cy,r,a0,a1); cr.stroke()
    cr.new_path()
def handclock(g,cx,cy,r,hh,mm,col=WH,a=1.0):
    cr=g.cr; g.box(cx-r,cy-r,2*r,2*r,r,DK,0.95*a,col,6,a)
    for i in range(12):
        an=i/12*6.283; cr.move_to(cx+math.cos(an)*r*0.8,cy+math.sin(an)*r*0.8); cr.line_to(cx+math.cos(an)*r*0.9,cy+math.sin(an)*r*0.9)
    cr.set_source_rgba(*col,a); cr.set_line_width(5*g.u); cr.stroke()
    ah=(hh%12+mm/60)/12*6.283-1.5708; am=mm/60*6.283-1.5708; cr.set_line_cap(1)
    cr.set_line_width(14*g.u); cr.move_to(cx,cy); cr.line_to(cx+math.cos(ah)*r*0.5,cy+math.sin(ah)*r*0.5); cr.stroke()
    cr.set_line_width(9*g.u); cr.move_to(cx,cy); cr.line_to(cx+math.cos(am)*r*0.75,cy+math.sin(am)*r*0.75); cr.stroke(); cr.set_line_cap(0)
    cr.set_source_rgba(*YE,a); cr.arc(cx,cy,10*g.u,0,7); cr.fill()
def candles(g,x0,y0,w,h,n,t,a=1.0,seed=5):
    rnd=random.Random(seed); cr=g.cr; v=0.5
    for i in range(n):
        o=v; v=cl(v+rnd.uniform(-0.18,0.2)+0.02,0.1,0.9); c=v
        up=c>=o; col=GR if up else RD; x=x0+i*w/n+w/n*0.2; bw=w/n*0.6
        hi=max(o,c)+rnd.uniform(0.02,0.08); lo=min(o,c)-rnd.uniform(0.02,0.08)
        cr.set_source_rgba(*col,a); cr.set_line_width(3*g.u); cr.move_to(x+bw/2,y0+h*(1-hi)); cr.line_to(x+bw/2,y0+h*(1-lo)); cr.stroke()
        cr.rectangle(x,y0+h*(1-max(o,c)),bw,max(3*g.u,h*abs(c-o))); cr.fill()

@vis('thook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-250*g.u,560*g.u,(0.45,0.3,1.0),0.22)
    moon(g,g.cx+300*g.u,g.cy-560*g.u,95*g.u)
    candles(g,g.cx-460*g.u,g.cy-120*g.u,920*g.u,330*g.u,14,lt,0.55)
    handclock(g,g.cx,g.cy-330*g.u,190*g.u,3,int(lt*4)%60,WH)
    g.text("3:00 AM","Anton",200,g.cx,g.cy+170*g.u,YE,1.0,'c',outline=8)
    k=ap(lt,(wt('buying') or 3)-0.3)
    g.text("WHO'S BUYING?","Anton",110,g.cx,g.cy+330*g.u,WH,max(0.0,k) if lt>0.05 else 0.0)
    g.text("THE MARKET NEVER SLEEPS","Anton",64,g.cx,g.cy+330*g.u,RD,1-k)

@vis('tclock')
def _(g,b,lt,d,wt):
    s1=(wt('23') or wt('twenty') or 2.5)-0.6; p=eo(cl((lt-s1+0.6)/1.6))
    ring24(g,g.cx,g.cy-170*g.u,300*g.u,p,GR,RD,1.0)
    g.text(f"{int(round(p*23))}","Anton",250,g.cx,g.cy-110*g.u,WH)
    g.text("HOURS A DAY","Anton",56,g.cx,g.cy-20*g.u,GY)
    k=ap(lt,0)
    for i,(nm,c) in enumerate((("NASDAQ",CY),("NYSE ARCA",YE))):
        g.box(g.cx-430*g.u+i*450*g.u,g.cy+230*g.u,410*g.u,120*g.u,24*g.u,DK,0.95*k,c,4,k); g.text(nm,"Anton",64,g.cx-225*g.u+i*450*g.u,g.cy+313*g.u,c,k)
    g.text("MON–FRI · NEW SINCE DEC 6","Anton",56,g.cx,g.cy+440*g.u,WH,ap(lt,(wt('five') or 4)-0.3))

@vis('tbreak')
def _(g,b,lt,d,wt):
    hi=0.5+0.5*math.sin(lt*6)
    ring24(g,g.cx,g.cy-200*g.u,280*g.u,1.0,mix(GR,GY,0.5),RD,1.0,44,hi)
    g.text("1","Anton",230,g.cx,g.cy-150*g.u,RD); g.text("HOUR OFF","Anton",56,g.cx,g.cy-60*g.u,GY)
    s1=(wt('8') or wt('eight') or 1.5)-0.3; k1=ap(lt,s1)
    g.box(g.cx-380*g.u,g.cy+180*g.u,760*g.u,170*g.u,30*g.u,DK,0.95*k1,RD,5,k1)
    g.text("8–9 PM ET","Anton",110,g.cx,g.cy+305*g.u,WH,k1)
    g.text("SETTLE THE BOOKS","Anton",64,g.cx,g.cy+450*g.u,YE,ap(lt,(wt('settle') or 3.5)-0.3))

@vis('tasia')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); w=440*g.u; h=620*g.u; y=g.cy-420*g.u
    g.box(g.cx-w-20*g.u,y,w,h,36*g.u,(0.05,0.06,0.14),0.97*k0,CY,4,k0)
    moon(g,g.cx-w/2-20*g.u,y+170*g.u,80*g.u,k0)
    g.text("NEW YORK","Anton",64,g.cx-w/2-20*g.u,y+360*g.u,WH,k0); g.text("9 PM","Anton",130,g.cx-w/2-20*g.u,y+520*g.u,CY,k0)
    s1=(wt('morning') or 2.5)-0.4; k1=ap(lt,s1)
    g.box(g.cx+20*g.u,y,w,h,36*g.u,(0.16,0.12,0.05),0.97*k1,YE,4,k1)
    sun(g,g.cx+w/2+20*g.u,y+170*g.u,70*g.u,lt,k1)
    g.text("TOKYO · SEOUL","Anton",58,g.cx+w/2+20*g.u,y+360*g.u,WH,k1); g.text("11 AM","Anton",130,g.cx+w/2+20*g.u,y+520*g.u,YE,k1)
    g.text("SAME MOMENT","Anton",90,g.cx,g.cy+340*g.u,WH,ap(lt,s1+0.6))

@vis('tkorea')
def _(g,b,lt,d,wt):
    s1=(wt('200') or 2)-0.4; v=eo(cl((lt-s1)/1.3))
    g.text("KOREAN INVESTORS HOLD","Anton",70,g.cx,g.cy-520*g.u,GY,ap(lt,0))
    g.text(f"${int(v*200)}B","Anton",250,g.cx,g.cy-250*g.u,GR,ap(lt,s1-0.1))
    g.text("IN U.S. STOCKS","Anton",80,g.cx,g.cy-140*g.u,WH,ap(lt,s1+0.3))
    for j in range(5): money_stack(g,g.cx-360*g.u+j*180*g.u,g.cy+170*g.u,int(2+v*(6+j%3*2)),GR,1.0,140)
    s2=(wt('Wall') or 5)-0.3
    stamp(g,"WALL ST WANTS IN",g.cx,g.cy+380*g.u,760,CY,ap(lt,s2,0.3),-0.04,90,BG)

@vis('tthin')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0)
    def book(x,y,lab,col,depth,gap,a):
        g.text(lab,"Anton",64,x,y-40*g.u,col,a)
        for i in range(5):
            wb=depth*(1-i*0.13)*190*g.u
            g.box(x-gap/2-wb,y+i*52*g.u,wb,40*g.u,8*g.u,GR,0.85*a); g.box(x+gap/2,y+i*52*g.u,wb,40*g.u,8*g.u,RD,0.85*a)
        cr.set_source_rgba(*YE,a); cr.set_line_width(4*g.u); cr.move_to(x-gap/2,y+280*g.u); cr.line_to(x+gap/2,y+280*g.u); cr.stroke()
        g.text("GAP","Anton",44,x,y+330*g.u,YE,a)
    s1=(wt('fewer') or 1.5)-0.3; p=ap(lt,s1,1.0)
    book(g.cx,g.cy-520*g.u,"DAY",CY,1.0,40*g.u,k0*(1-0.55*p))
    book(g.cx,g.cy-50*g.u,"NIGHT",(0.6,0.5,1.0),lerp(1.0,0.35,p),lerp(40,330,p)*g.u,ap(lt,s1))
    s3=(wt('move') or 6)-0.3; k3=ap(lt,s3,0.3)
    sh=math.sin(lt*45)*10*g.u*k3
    stamp(g,"WIDER GAPS · WILD MOVES",g.cx+sh,g.cy+440*g.u,880,RD,k3,-0.03,74)

@vis('trules')
def _(g,b,lt,d,wt):
    g.text("OVERNIGHT RULES","Anton",100,g.cx,g.cy-540*g.u,YE,ap(lt,0))
    s1=(wt('market') or 0.8)-0.3; k1=ap(lt,s1)
    g.box(g.cx-420*g.u,g.cy-440*g.u,840*g.u,170*g.u,28*g.u,DK,0.95*k1,RD,5,k1)
    g.text("MARKET ORDERS","Anton",80,g.cx-60*g.u,g.cy-325*g.u,WH,k1); icon(g,'x',g.cx+330*g.u,g.cy-355*g.u,110,RD,k1)
    s2=(wt('Limit') or 2)-0.3; k2=ap(lt,s2)
    g.box(g.cx-420*g.u,g.cy-220*g.u,840*g.u,170*g.u,28*g.u,DK,0.95*k2,GR,5,k2)
    g.text("LIMIT ORDERS","Anton",80,g.cx-60*g.u,g.cy-105*g.u,WH,k2); icon(g,'check',g.cx+330*g.u,g.cy-135*g.u,110,GR,k2)
    s3=(wt('20') or wt('twenty') or 4)-0.4; k3=ap(lt,s3); cr=g.cr
    y=g.cy+150*g.u; x0=g.cx-400*g.u; x1=g.cx+400*g.u
    g.box(x0,y-40*g.u,x1-x0,80*g.u,20*g.u,GR,0.25*k3,GR,3,k3)
    cr.set_source_rgba(*WH,k3); cr.set_line_width(6*g.u); cr.move_to(g.cx,y-60*g.u); cr.line_to(g.cx,y+60*g.u); cr.stroke()
    g.text("−20%","Anton",70,x0,y+130*g.u,GR,k3); g.text("+20%","Anton",70,x1,y+130*g.u,GR,k3); g.text("REF","Anton",44,g.cx,y+110*g.u,GY,k3)
    s4=(wt('rejected') or 6)-0.4; k4=ap(lt,s4); p=cl((lt-s4)/0.6)
    ox=lerp(x1+260*g.u,x1+90*g.u,eo(p)); cr.set_source_rgba(*RD,k4); cr.arc(ox,y,34*g.u,0,7); cr.fill()
    stamp(g,"REJECTED",g.cx,g.cy+420*g.u,560,RD,ap(lt,s4+0.2,0.3),-0.05,100)

@vis('tblue')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.push(g.cx-280*g.u,g.cy-400*g.u,0.6); calendar(g,0,0,380,"AUGUST","5","2024",RD,k0); g.pop()
    g.text("BIGGEST","Anton",64,g.cx+170*g.u,g.cy-450*g.u,GY,k0,'l'); g.text("OVERNIGHT","Anton",64,g.cx+170*g.u,g.cy-380*g.u,WH,k0,'l'); g.text("VENUE","Anton",64,g.cx+170*g.u,g.cy-310*g.u,GY,k0,'l')
    cr=g.cr; times=["1:45","1:58","2:07","2:19","2:33","2:46","2:58","3:06"]
    s1=(wt('canceled') or 2.5)-0.3
    for i,tm in enumerate(times):
        ki=ap(lt,0.3+i*0.12); y=g.cy-170*g.u+i*62*g.u
        g.box(g.cx-400*g.u,y,800*g.u,50*g.u,10*g.u,DK,0.95*ki)
        g.text(tm+" AM","Anton",38,g.cx-370*g.u,y+40*g.u,WH,ki,'l'); g.text(("BUY" if i%2 else "SELL")+f"  {(i*37)%90+10} SH","Anton",38,g.cx+370*g.u,y+40*g.u,GR if i%2 else RD,ki,'r')
        ps=cl((lt-s1-i*0.08)/0.25)
        if ps>0: cr.set_source_rgba(*RD,1); cr.set_line_width(6*g.u); cr.move_to(g.cx-410*g.u,y+25*g.u); cr.line_to(g.cx-410*g.u+820*g.u*ps,y+25*g.u); cr.stroke()
    stamp(g,"ALL CANCELED",g.cx,g.cy+420*g.u,720,RD,ap(lt,s1+0.7,0.3),-0.05,110)

@vis('tloop')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-250*g.u,560*g.u,(0.45,0.3,1.0),0.22)
    moon(g,g.cx+300*g.u,g.cy-560*g.u,95*g.u)
    k=ap(lt,0); mm=int(lt*2)%60
    handclock(g,g.cx,g.cy-330*g.u,190*g.u,0,mm,WH,k)
    g.text("12:00 AM","Anton",160,g.cx,g.cy+150*g.u,CY,k,'c',outline=8)
    s1=(wt('buy') or 1.2)-0.3; k1=eb((lt-s1)/0.4) if lt>s1 else 0
    if k1>0:
        g.push(g.cx,g.cy+340*g.u,max(0.01,k1)); g.box(-200*g.u,-70*g.u,400*g.u,140*g.u,70*g.u,GR,0.95); g.text("BUY","Anton",90,0,32*g.u,BG); g.pop()


# ---------------- Ep13: Saylor / Strategy underwater (7 Dec 2026)
def water(g,level,t,a=0.55,col=(0.16,0.45,0.95)):
    cr=g.cr; W,H=g.W,g.H; y=H-level; cr.new_path(); cr.move_to(0,H)
    for i in range(0,61):
        x=W*i/60; cr.line_to(x,y+math.sin(i*0.5+t*3)*12*g.u)
    cr.line_to(W,H); cr.close_path(); cr.set_source_rgba(*col,a); cr.fill()

@vis('yhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-200*g.u,520*g.u,RD,0.22)
    g.text("SAYLOR'S BITCOIN","Anton",96,g.cx,g.cy-480*g.u,WH,1.0)
    btc_coin(g,g.cx,g.cy-230*g.u,300,YE,1.0)
    water(g,lerp(g.H*0.28,g.H*0.44,eo(cl(lt/2.0))),lt,0.45)
    pl=1.0+0.06*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy+90*g.u,pl); g.text("-$20B+","Anton",210,0,70*g.u,RD,1.0,outline=8); g.pop()
    g.text("UNDERWATER","Anton",92,g.cx,g.cy+250*g.u,WH,1.0,outline=6)
    st=(wt('buying') or 4.5)+0.1; k=ap(lt,st,0.3)
    stamp(g,"BUYING MORE?!",g.cx,g.cy+430*g.u,720,GR,k,-0.05,100,BG)

@vis('yfall')
def _(g,b,lt,d,wt):
    cr=g.cr; x0=g.cx-420*g.u; y0=g.cy-330*g.u; w=840*g.u; h=480*g.u
    g.box(x0-40*g.u,y0-150*g.u,w+80*g.u,h+250*g.u,30*g.u,DK,0.9,GY,2,0.6)
    g.text("BITCOIN · FRI → WEEKEND","Anton",50,x0,y0-80*g.u,GY,1,'l')
    p=eo(cl(lt/3.0))
    y50=y0+0.45*h; cr.set_source_rgba(*YE,0.8); cr.set_line_width(4*g.u); cr.set_dash([18*g.u,12*g.u]); cr.move_to(x0,y50); cr.line_to(x0+w,y50); cr.stroke(); cr.set_dash([])
    g.text("$50K","Anton",46,x0+w-10*g.u,y50-14*g.u,YE,1,'r')
    pts=[(0,0.05),(0.12,0.12),(0.22,0.1),(0.34,0.3),(0.45,0.4),(0.55,0.52),(0.66,0.6),(0.78,0.82),(0.88,0.95),(1,0.8)]
    ex,ey=downchart(g,x0,y0,w,h,p,RD,10,pts)
    g.glow(ex,ey,60*g.u,RD,0.5); cr.set_source_rgba(*RD,1); cr.arc(ex,ey,14*g.u,0,7); cr.fill()
    s1=(wt('below') or 1)-0.2; k1=ap(lt,s1,0.3)
    stamp(g,"BELOW $50K",g.cx,g.cy+350*g.u,560,RD,k1,-0.04,110)
    g.text("FIRST TIME SINCE 2024","Anton",62,g.cx,g.cy+480*g.u,WH,ap(lt,(wt('2024') or 2.5)-0.2))
    s2=(wt('41,000') or wt('41000') or wt('dipped') or 5)-0.2; k2=ap(lt,s2)
    g.text("LOW ~$41K","Anton",60,x0+0.86*w,y0+0.95*h+75*g.u,YE,k2)

@vis('ystack')
def _(g,b,lt,d,wt):
    cr=g.cr; g.text("STRATEGY OWNS","Anton",96,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    st=0.25; p=eo(cl((lt-st)/2.2))
    cols=10; rows=6; n=int(p*cols*rows)
    for i in range(n):
        r,c=divmod(i,cols); x=g.cx+(c-4.5)*86*g.u; y=g.cy-330*g.u+r*86*g.u
        btc_coin(g,x,y,70,YE,1.0)
    g.text(f"{int(852500*p):,}","Anton",160,g.cx,g.cy+290*g.u,YE,ap(lt,st))
    g.text("BITCOIN","Anton",70,g.cx,g.cy+370*g.u,WH,ap(lt,st))
    s2=(wt('75,400') or wt('75400') or wt('paid') or 3.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-400*g.u,g.cy+420*g.u,800*g.u,150*g.u,24*g.u,DK,0.95*k2,CY,4,k2)
    g.text("PAID ~$75,400 EACH","Anton",76,g.cx,g.cy+522*g.u,CY,k2)

@vis('ybreak')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0)
    g.text("$64 BILLION IN","Anton",110,g.cx,g.cy-470*g.u,GR,k0)
    base=g.cy+250*g.u
    cr.set_source_rgba(*GY,0.7); cr.set_line_width(4*g.u); cr.move_to(g.cx-420*g.u,base); cr.line_to(g.cx+420*g.u,base); cr.stroke()
    p=eo(cl((lt-0.4)/1.0))
    for i,(lab,val,h,col) in enumerate((("PAID","$75.4K",560,CY),("NOW","<$50K",340,RD))):
        x=g.cx+(i-0.5)*400*g.u; hh=h*p*g.u
        g.box(x-130*g.u,base-hh,260*g.u,max(1,hh),20*g.u,col,0.9)
        g.text(val,"Anton",80,x,base-hh-25*g.u,WH,p)
        g.text(lab,"Anton",66,x,base+85*g.u,col,k0)
    s2=(wt('60') or wt('sixty') or wt('climb') or 3)-0.3; k2=ap(lt,s2,0.3)
    stamp(g,"+60% TO BREAK EVEN",g.cx,g.cy+440*g.u,860,YE,k2,0.03,86,BG)

@vis('ybills')
def _(g,b,lt,d,wt):
    g.text("THE BILLS","Anton",120,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    g.text("DIVIDENDS + INTEREST","Anton",62,g.cx,g.cy-380*g.u,GY,ap(lt,(wt('Dividends') or 1.2)-0.2))
    st=(wt('1.4') or 2)-0.3; k=ap(lt,st)
    flame(g,g.cx,g.cy-150*g.u,lerp(120,200,k),lt,ap(lt,0.1))
    g.text(f"${1.4*eo(cl((lt-st)/0.8)):.1f}B / YEAR","Anton",130,g.cx,g.cy+110*g.u,RD,k)
    s2=(wt('4') or wt('four') or wt('nearly') or 4.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-400*g.u,g.cy+200*g.u,800*g.u,200*g.u,28*g.u,DK,0.95*k2,YE,5,k2)
    g.text(f"${3.8*eo(cl((lt-s2)/0.8)):.1f}M","Anton",120,g.cx-130*g.u,g.cy+345*g.u,YE,k2)
    g.text("A DAY","Anton",80,g.cx+230*g.u,g.cy+335*g.u,WH,k2)

@vis('ycash')
def _(g,b,lt,d,wt):
    g.text("CASH PILE","Anton",120,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    st=(wt('3.7') or 1.2)-0.3; k=ap(lt,st)
    icon(g,'vault',g.cx,g.cy-210*g.u,260,GR,k)
    g.text("$3.7 BILLION","Anton",120,g.cx,g.cy+40*g.u,GR,k)
    s2=(wt('three') or wt('years') or 3)-0.3; k2=ap(lt,s2)
    x0=g.cx-400*g.u; y=g.cy+150*g.u; w=800*g.u
    g.box(x0,y,w,70*g.u,35*g.u,DK,0.95*k2,GY,3,k2)
    f=1-0.75*eo(cl((lt-s2)/1.6))
    g.box(x0+6*g.u,y+6*g.u,(w-12*g.u)*f,58*g.u,29*g.u,mix(RD,GR,f),0.95*k2)
    g.text("< 3 YEARS OF BILLS","Anton",96,g.cx,g.cy+360*g.u,RD,k2)

@vis('yshares')
def _(g,b,lt,d,wt):
    g.text("HOW IT BUYS MORE","Anton",100,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    st=min(0.4,(wt('shares') or 2)-0.4); k=ap(lt,st)
    for i in range(3):
        kk=ap(lt,st+i*0.15); doc(g,g.cx-280*g.u+i*60*g.u,g.cy-230*g.u+i*20*g.u,260,CY,kk,"SHARES",(i-1)*0.08,4)
    g.text("→","Anton",130,g.cx+60*g.u,g.cy-180*g.u,WH,k)
    btc_coin(g,g.cx+280*g.u,g.cy-210*g.u,200,YE,k)
    g.text("NEW STOCK → BITCOIN","Anton",64,g.cx,g.cy+20*g.u,GY,k)
    s2=(wt('20') or wt('twenty') or wt('fell') or 4.5)-0.3; k2=ap(lt,s2)
    downchart(g,g.cx-300*g.u,g.cy+90*g.u,600*g.u,180*g.u,eo(cl((lt-s2)/0.8)),RD,9) if k2>0 else None
    stamp(g,"STOCK -20% IN A WEEK",g.cx,g.cy+420*g.u,880,RD,ap(lt,s2+0.3,0.3),-0.03,84)

@vis('ynever')
def _(g,b,lt,d,wt):
    k=eb(lt/0.4) if lt>0 else 0
    g.push(g.cx,g.cy-300*g.u,max(0.01,k)); xpost(g,0,0,860,330,[("NEVER SELL",YE,90),("YOUR BITCOIN",YE,90)]); g.pop()
    g.text("HIS MOTTO","Anton",54,g.cx,g.cy-75*g.u,GY,k)
    st=(wt('posted') or wt('Sunday') or 3)-0.2; k2=eb((lt-st)/0.4) if lt>st else 0
    if k2>0:
        g.push(g.cx,g.cy+210*g.u,max(0.01,k2),0.02); xpost(g,0,0,860,330,[("ONE DOT",GR,100),("AT A TIME",GR,100)]); g.pop()
        g.text("SUNDAY · DEC 6","Anton",54,g.cx,g.cy+420*g.u,GY,k2)

@vis('yloop')
def _(g,b,lt,d,wt):
    cr=g.cr; g.text("EVERY DOT =","Anton",110,g.cx,g.cy-470*g.u,WH,ap(lt,0))
    for i in range(12):
        kk=ap(lt,0.1+i*0.12,0.25); x=g.cx-440*g.u+i*80*g.u; y=g.cy-200*g.u-(i%4)*30*g.u+i*6*g.u
        cr.set_source_rgba(*GR,kk); cr.arc(x,y,22*g.u,0,7); cr.fill()
    g.text("ANOTHER BUY","Anton",130,g.cx,g.cy+20*g.u,GR,ap(lt,(wt('another') or 0.8)-0.2))
    st=(wt('right') or 2)-0.3; k=ap(lt,st)
    water(g,lerp(0,g.H*0.30,eo(cl((lt-st)/1.2))),lt,0.5)
    g.text("-$20B+","Anton",150,g.cx,g.cy+300*g.u,RD,k,outline=8)


# ---------------- Ep14: Musk 20 robots = 20x income (8 Dec 2026)
def robot(g,x,y,sz,col=CY,a=1.0,t=0.0,work=0.0):
    """generic code-drawn humanoid robot (no brand)"""
    cr=g.cr; s=sz*g.u; cr.new_path()
    sw=math.sin(t*6)*work
    g.box(x-s*0.2,y-s*0.5,s*0.4,s*0.3,s*0.08,col,a)
    g.box(x-s*0.15,y-s*0.42,s*0.3,s*0.1,s*0.05,BG,a)
    cr.set_source_rgba(*col,a); cr.arc(x-s*0.07,y-s*0.37,s*0.025,0,7); cr.fill(); cr.arc(x+s*0.07,y-s*0.37,s*0.025,0,7); cr.fill()
    g.box(x-s*0.24,y-s*0.17,s*0.48,s*0.42,s*0.08,col,a)
    g.box(x-s*0.1,y-s*0.08,s*0.2,s*0.12,s*0.03,BG,0.6*a)
    cr.set_line_width(s*0.09); cr.set_line_cap(1); cr.set_source_rgba(*col,a)
    cr.move_to(x-s*0.3,y-s*0.12); cr.line_to(x-s*0.38,y+s*0.12+sw*s*0.08); cr.stroke()
    cr.move_to(x+s*0.3,y-s*0.12); cr.line_to(x+s*0.4,y+s*0.05-sw*s*0.12); cr.stroke()
    cr.move_to(x-s*0.11,y+s*0.27); cr.line_to(x-s*0.12,y+s*0.5); cr.stroke()
    cr.move_to(x+s*0.11,y+s*0.27); cr.line_to(x+s*0.12,y+s*0.5); cr.stroke(); cr.new_path()

def robot_grid(g,cx,cy,n,sz,gap,cols=5,col=CY,a=1.0,t=0.0,k=1.0):
    rows=(n+cols-1)//cols
    for i in range(n):
        r,c=divmod(i,cols); kk=cl(k*n-i)
        if kk<=0: continue
        robot(g,cx+(c-(cols-1)/2)*gap*g.u,cy+(r-(rows-1)/2)*gap*1.15*g.u,sz,col,a*kk,t+i*0.3,0.0)

@vis('rhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-220*g.u,560*g.u,CY,0.2)
    g.text("20 ROBOTS","Anton",130,g.cx,g.cy-520*g.u,CY,1.0)
    robot_grid(g,g.cx,g.cy-210*g.u,20,95,150,5,CY,1.0,lt)
    pl=1.0+0.06*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy+170*g.u,pl); g.text("= 20x INCOME?","Anton",150,0,55*g.u,GR,1.0,outline=8); g.pop()
    st=(wt('catch') or 3.5)-0.15; k=1.0+0.25*max(0,1-abs(lt-st-0.15)/0.3)
    g.push(g.cx,g.cy+420*g.u,k); stamp(g,"THE CATCH",0,0,600,RD,1.0,-0.05,110); g.pop()

@vis('rbuild')
def _(g,b,lt,d,wt):
    g.text("MUSK ON TIM POOL","Anton",80,g.cx,g.cy-520*g.u,GY,ap(lt,0))
    g.text("SUN · DEC 6","Anton",56,g.cx,g.cy-440*g.u,GY,ap(lt,0))
    p=eo(cl((lt-0.2)/2.5))
    house(g,g.cx,g.cy-130*g.u,lerp(160,420,p),YE,0.95)
    st=(wt('Optimus') or 2.2)-0.4; k=cl((lt-st)/2.0)
    for i in range(20):
        r,c=divmod(i,10); rx=g.cx+(c-4.5)*96*g.u; ry=g.cy+130*g.u+r*120*g.u
        kk=cl(k*20-i)
        if kk>0: robot(g,rx,ry,85,CY,kk,lt+i,1.0)
    for j,(w_,c_) in enumerate((("CARPENTRY",WH),("PLUMBING",WH),("WIRING",WH))):
        kk=ap(lt,(wt(w_.lower()) or 4+j*0.6)-0.15,0.3)
        g.box(g.cx-450*g.u+j*310*g.u,g.cy+340*g.u,280*g.u,90*g.u,20*g.u,DK,0.95*kk,CY,3,kk)
        g.text(w_,"Anton",52,g.cx-310*g.u+j*310*g.u,g.cy+405*g.u,c_,kk)

@vis('rboss')
def _(g,b,lt,d,wt):
    g.text("YOU = THE MANAGER","Anton",100,g.cx,g.cy-500*g.u,WH,ap(lt,0))
    icon(g,'person',g.cx,g.cy-330*g.u,170,YE,ap(lt,0))
    robot_grid(g,g.cx,g.cy-130*g.u,10,70,110,10,CY,1.0,lt,eo(cl(lt/1.2)))
    base=g.cy+380*g.u; cr=g.cr
    cr.set_source_rgba(*GY,0.7); cr.set_line_width(4*g.u); cr.move_to(g.cx-420*g.u,base); cr.line_to(g.cx+420*g.u,base); cr.stroke()
    st=(wt('income') or 1.8)-0.3; p=eo(cl((lt-st)/1.6))
    x1=g.cx-230*g.u; g.box(x1-110*g.u,base-18*g.u,220*g.u,18*g.u,8*g.u,GY,0.9)
    g.text("BEFORE","Anton",54,x1,base+70*g.u,GY,1)
    x2=g.cx+170*g.u; hh=max(18,360*p)*g.u; g.box(x2-110*g.u,base-hh,220*g.u,hh,16*g.u,GR,0.95)
    g.text(f"{max(1,int(round(20*p)))}x","Anton",110,x2,base-hh-25*g.u,GR,ap(lt,st))
    g.text("HIS CLAIM","Anton",54,x2,base+70*g.u,GR,ap(lt,st))

def pricetag(g,x,y,w,h,txt,col,a=1.0,size=90):
    s=g.u; cr=g.cr
    cr.new_path(); cr.move_to(x-w/2*s,y-h/2*s); cr.line_to(x+w/2*s-h/2*s,y-h/2*s); cr.line_to(x+w/2*s,y); cr.line_to(x+w/2*s-h/2*s,y+h/2*s); cr.line_to(x-w/2*s,y+h/2*s); cr.close_path()
    cr.set_source_rgba(*col,0.95*a); cr.fill()
    cr.set_source_rgba(*BG,a); cr.arc(x+w/2*s-h*0.55*s,y,10*s,0,7); cr.fill()
    g.text(txt,"Anton",size,x-h*0.2*s,y+size*0.36*s,BG,a)

@vis('rprice')
def _(g,b,lt,d,wt):
    g.text("PRICE OF ONE?","Anton",110,g.cx,g.cy-500*g.u,WH,ap(lt,0))
    robot(g,g.cx-200*g.u,g.cy-170*g.u,330,CY,1.0,lt)
    k1=ap(lt,(wt('car') or 2.5)-0.2)
    g.text("≈","Anton",120,g.cx+30*g.u,g.cy-150*g.u,WH,k1) if False else g.text("=","Anton",130,g.cx+20*g.u,g.cy-130*g.u,WH,k1)
    # simple car
    cx_=g.cx+260*g.u; cy_=g.cy-170*g.u; cr=g.cr
    if k1>0:
        g.box(cx_-150*g.u,cy_-20*g.u,300*g.u,80*g.u,24*g.u,YE,k1); g.box(cx_-90*g.u,cy_-80*g.u,170*g.u,70*g.u,26*g.u,YE,k1)
        cr.set_source_rgba(*BG,k1); cr.arc(cx_-85*g.u,cy_+60*g.u,30*g.u,0,7); cr.fill(); cr.arc(cx_+85*g.u,cy_+60*g.u,30*g.u,0,7); cr.fill()
        g.text("A CAR","Anton",64,cx_,cy_+160*g.u,YE,k1)
    s2=(wt('30,000') or wt('30000') or wt('Roughly') or 5)-0.3; k2=ap(lt,s2)
    pricetag(g,g.cx-40*g.u,g.cy+210*g.u,560,150,"~$30,000",GR,k2,100)
    s3=(wt('heading') or 7)-0.2; k3=ap(lt,s3)
    g.text("→ ~$20,000 LATER","Anton",80,g.cx,g.cy+400*g.u,GR,k3)
    g.text("BUILD COST, PER MUSK","Anton",46,g.cx,g.cy+480*g.u,GY,k2)

@vis('rtotal')
def _(g,b,lt,d,wt):
    g.text("x 20 ROBOTS","Anton",120,g.cx,g.cy-500*g.u,WH,ap(lt,0))
    p=eo(cl((lt-0.15)/2.2))
    for i in range(20):
        r,c=divmod(i,5); kk=cl(p*20-i)
        if kk>0: pricetag(g,g.cx+(c-2)*190*g.u,g.cy-330*g.u+r*80*g.u,170,60,"$20-30K",GR,kk,30)
    lo=int(400000*p); hi=int(600000*p)
    g.text(f"${lo:,} - ${hi:,}","Anton",104,g.cx,g.cy+100*g.u,YE,ap(lt,0.15),outline=6)
    g.text("JUST TO START","Anton",60,g.cx,g.cy+180*g.u,GY,ap(lt,1.5))
    s2=(wt('2027') or wt('late') or 5)-0.3; k2=ap(lt,s2,0.3)
    stamp(g,"BUYERS: LATE 2027",g.cx,g.cy+400*g.u,780,RD,k2,-0.03,92)

@vis('rrent')
def _(g,b,lt,d,wt):
    g.text("THE TWIST","Anton",120,g.cx,g.cy-500*g.u,RD,ap(lt,0))
    g.text("SELL OPTIMUS?","Anton",90,g.cx,g.cy-340*g.u,WH,ap(lt,(wt('sell') or 2)-0.3))
    st=(wt('think') or 4)-0.2; k=eb((lt-st)/0.4) if lt>st else 0
    if k>0:
        g.push(g.cx,g.cy-40*g.u,max(0.01,k),-0.02)
        g.box(-440*g.u,-170*g.u,880*g.u,340*g.u,30*g.u,DK,0.96,YE,6,1)
        g.text("“I THINK PROBABLY","Anton",86,0,-30*g.u,YE,1); g.text("RENT THEM.”","Anton",120,0,110*g.u,YE,1)
        g.pop()
        g.text("MUSK · BARON INVESTMENT CONF · NOV","Anton",44,g.cx,g.cy+200*g.u,GY,k)
    sx=(wt('rent') or st+1)+0.2; kx=ap(lt,sx,0.3)
    g.box(g.cx-380*g.u,g.cy+290*g.u,330*g.u,130*g.u,22*g.u,DK,0.95*kx,GY,3,kx); g.text("BUY","Anton",80,g.cx-215*g.u,g.cy+385*g.u,GY,kx)
    icon(g,'x',g.cx-215*g.u,g.cy+355*g.u,110,RD,kx)
    g.box(g.cx+50*g.u,g.cy+290*g.u,330*g.u,130*g.u,22*g.u,YE,0.95*kx); g.text("RENT","Anton",80,g.cx+215*g.u,g.cy+385*g.u,BG,kx)

@vis('rsplit')
def _(g,b,lt,d,wt):
    g.text("YOUR PAYCHECK","Anton",110,g.cx,g.cy-500*g.u,WH,ap(lt,0))
    x0=g.cx-420*g.u; y=g.cy-360*g.u; w=840*g.u; h=150*g.u
    g.box(x0,y,w,h,26*g.u,GR,0.95)
    g.text("$$$","Anton",100,g.cx,y+110*g.u,BG,1)
    st=(wt('back') or 1.8)-0.3; p=eo(cl((lt-st)/1.4))
    cut=w*0.55*p
    if p>0:
        g.box(x0+w-cut,y,cut,h,26*g.u,RD,0.95)
        for i in range(5):
            kk=cl(p*5-i); cy_=y+h+40*g.u+kk*260*g.u
            if 0<kk<1: btc=None; g.cr.set_source_rgba(*YE,1); g.cr.arc(x0+w-cut/2+(i-2)*40*g.u,cy_,22*g.u,0,7); g.cr.fill()
    k2=ap(lt,(wt('owner') or 3)-0.2)
    g.box(g.cx+60*g.u,g.cy+10*g.u,360*g.u,170*g.u,24*g.u,DK,0.95*k2,RD,5,k2)
    g.text("ROBOT","Anton",60,g.cx+240*g.u,g.cy+80*g.u,RD,k2); g.text("OWNER","Anton",60,g.cx+240*g.u,g.cy+150*g.u,RD,k2)
    robot(g,g.cx-220*g.u,g.cy+80*g.u,190,CY,k2,lt,1.0)
    s3=(wt('richer') or wt('really') or 5)-0.3; k3=ap(lt,s3,0.3)
    stamp(g,"WHO GETS 20x?",g.cx,g.cy+400*g.u,700,YE,k3,0.03,100,BG)

@vis('repic')
def _(g,b,lt,d,wt):
    g.text("MUSK'S ANSWER","Anton",90,g.cx,g.cy-520*g.u,GY,ap(lt,0))
    k=eb(lt/0.45) if lt>0 else 0
    g.push(g.cx,g.cy-300*g.u,max(0.01,k))
    g.box(-440*g.u,-130*g.u,880*g.u,260*g.u,30*g.u,DK,0.96,GR,6,1)
    g.text("UNIVERSAL","Anton",90,0,-20*g.u,GR,1); g.text("EPIC INCOME","Anton",110,0,100*g.u,GR,1)
    g.pop()
    s2=(wt('five') or 2.5)-0.3; k2=ap(lt,s2)
    g.text("IN 5-10 YEARS","Anton",100,g.cx,g.cy-30*g.u,WH,k2)
    s3=(wt('billions') or 4)-0.3; k3=cl((lt-s3)/1.2)
    for i in range(30):
        kk=cl(k3*30-i)
        if kk>0: robot(g,g.cx+((i%10)-4.5)*90*g.u,g.cy+130*g.u+(i//10)*110*g.u,70,CY,kk,lt+i)
    g.text("BILLIONS OF ROBOTS","Anton",80,g.cx,g.cy+520*g.u,CY,ap(lt,s3))

@vis('rloop')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-200*g.u,520*g.u,RD,0.18)
    robot_grid(g,g.cx,g.cy-250*g.u,20,85,140,5,CY,1.0,lt)
    st=(wt('own') or 1)-0.2; k=ap(lt,st,0.3)
    for i in range(20):
        r,c=divmod(i,5); x=g.cx+(c-2)*140*g.u; y=g.cy-250*g.u+(r-1.5)*161*g.u
        g.box(x-50*g.u,y-80*g.u,100*g.u,30*g.u,8*g.u,RD,0.9*k); g.text("RENTED","Anton",25,x,y-58*g.u,WH,k)
    k2=ap(lt,(wt('catch') or 2.5)-0.2,0.3)
    stamp(g,"THE CATCH",g.cx,g.cy+330*g.u,600,RD,k2,-0.05,110)

# ---------------- Ep16: Musk vs Musk, Tesla-SpaceX merger off (9 Dec 2026)
def car(g,x,y,sz,col=RD,a=1.0):
    cr=g.cr; s=sz*g.u; cr.new_path()
    g.box(x-s*0.5,y-s*0.08,s*1.0,s*0.22,s*0.08,col,a)
    cr.set_source_rgba(*col,a); cr.move_to(x-s*0.3,y-s*0.06); cr.curve_to(x-s*0.2,y-s*0.3,x+s*0.15,y-s*0.3,x+s*0.3,y-s*0.06); cr.close_path(); cr.fill()
    cr.set_source_rgba(*BG,0.7*a); cr.move_to(x-s*0.22,y-s*0.08); cr.curve_to(x-s*0.14,y-s*0.24,x+s*0.1,y-s*0.24,x+s*0.22,y-s*0.08); cr.close_path(); cr.fill()
    for dx in (-0.3,0.3):
        cr.set_source_rgba(*DK,a); cr.arc(x+dx*s,y+s*0.15,s*0.1,0,7); cr.fill()
        cr.set_source_rgba(*GY,a); cr.arc(x+dx*s,y+s*0.15,s*0.045,0,7); cr.fill()
def rocket(g,x,y,sz,col=CY,a=1.0,t=0.0,fire=1.0):
    cr=g.cr; s=sz*g.u; cr.new_path()
    if fire>0:
        fl=0.25+0.06*math.sin(t*30)
        cr.set_source_rgba(*YE,0.9*a*fire); cr.move_to(x-s*0.08,y+s*0.38); cr.line_to(x,y+s*(0.38+fl)); cr.line_to(x+s*0.08,y+s*0.38); cr.close_path(); cr.fill()
    cr.set_source_rgba(*col,a); cr.move_to(x,y-s*0.5); cr.curve_to(x+s*0.12,y-s*0.35,x+s*0.12,y-s*0.2,x+s*0.12,y+s*0.38)
    cr.line_to(x-s*0.12,y+s*0.38); cr.curve_to(x-s*0.12,y-s*0.2,x-s*0.12,y-s*0.35,x,y-s*0.5); cr.close_path(); cr.fill()
    cr.move_to(x-s*0.12,y+s*0.18); cr.line_to(x-s*0.24,y+s*0.4); cr.line_to(x-s*0.12,y+s*0.38); cr.fill()
    cr.move_to(x+s*0.12,y+s*0.18); cr.line_to(x+s*0.24,y+s*0.4); cr.line_to(x+s*0.12,y+s*0.38); cr.fill()
    cr.set_source_rgba(*BG,a); cr.arc(x,y-s*0.15,s*0.05,0,7); cr.fill()
def suit(g,x,y,sz,col=WH,a=1.0,flip=False):
    """generic businessman silhouette (no real likeness)"""
    cr=g.cr; s=sz*g.u; cr.new_path(); cr.set_source_rgba(*col,a)
    cr.arc(x,y-s*0.28,s*0.17,0,7); cr.fill()
    cr.move_to(x-s*0.36,y+s*0.45); cr.curve_to(x-s*0.36,y-s*0.02,x-s*0.2,y-s*0.08,x,y-s*0.08); cr.curve_to(x+s*0.2,y-s*0.08,x+s*0.36,y-s*0.02,x+s*0.36,y+s*0.45); cr.close_path(); cr.fill()
    cr.set_source_rgba(*RD,a); cr.move_to(x-s*0.035,y-s*0.07); cr.line_to(x+s*0.035,y-s*0.07); cr.line_to(x+s*0.05,y+s*0.22); cr.line_to(x,y+s*0.3); cr.line_to(x-s*0.05,y+s*0.22); cr.close_path(); cr.fill()
def scale_(g,x,y,sz,tilt,a=1.0,lab=("","")):
    cr=g.cr; s=sz*g.u; cr.new_path(); cr.set_source_rgba(*GY,a); cr.set_line_width(s*0.03)
    cr.move_to(x,y-s*0.3); cr.line_to(x,y+s*0.45); cr.stroke(); g.box(x-s*0.2,y+s*0.43,s*0.4,s*0.06,s*0.02,GY,a)
    dx=math.cos(tilt)*s*0.5; dy=math.sin(tilt)*s*0.5
    cr.move_to(x-dx,y-s*0.3-dy); cr.line_to(x+dx,y-s*0.3+dy); cr.stroke()
    return (x-dx,y-s*0.3-dy),(x+dx,y-s*0.3+dy)

@vis('mshook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-260*g.u,560*g.u,RD,0.2)
    g.text("MUSK  VS  MUSK","Anton",130,g.cx,g.cy-500*g.u,WH,1.0,outline=6)
    bob=math.sin(lt*4)*8*g.u
    suit(g,g.cx-250*g.u,g.cy-230*g.u+bob,300,CY,1.0); suit(g,g.cx+250*g.u,g.cy-230*g.u-bob,300,CY,1.0)
    car(g,g.cx-250*g.u,g.cy-30*g.u,230,RD,1.0); rocket(g,g.cx+250*g.u,g.cy-30*g.u,170,WH,1.0,lt)
    g.box(g.cx-470*g.u,g.cy+40*g.u,940*g.u,26*g.u,10*g.u,GY,0.8)
    rr=1.0+0.12*max(0,1-(lt%0.9)/0.25)
    g.push(g.cx,g.cy-210*g.u,rr); stamp(g,"NO DEAL",0,0,360,RD,1.0,-0.08,96); g.pop()
    pl=1.0+0.06*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy+230*g.u,pl); g.text("-$170B","Anton",210,0,70*g.u,RD,1.0,outline=8); g.pop()
    g.text("TESLA · ONE DAY","Anton",80,g.cx,g.cy+400*g.u,WH,1.0,outline=6)

@vis('msoff')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); s1=(wt('SpaceX') or 1)-0.2; k1=ap(lt,s1)
    g.text("HE RUNS BOTH","Anton",110,g.cx,g.cy-500*g.u,WH,k0)
    car(g,g.cx-240*g.u,g.cy-250*g.u,300,RD,k0); g.text("TESLA","Anton",80,g.cx-240*g.u,g.cy-90*g.u,RD,k0)
    rocket(g,g.cx+240*g.u,g.cy-290*g.u,240,CY,k1,lt); g.text("SPACEX","Anton",80,g.cx+240*g.u,g.cy-90*g.u,CY,k1)
    s2=(wt('merge') or 3)-0.3; p=eo(cl((lt-s2)/0.8)); s3=(wt('off') or 5)-0.25; br=eo(cl((lt-s3)/0.4))
    if p>0:
        cr=g.cr; cr.set_line_width(14*g.u); cr.set_line_cap(1)
        cr.set_source_rgba(*YE,ap(lt,s2)); cr.move_to(g.cx-110*g.u,g.cy-260*g.u); cr.line_to(g.cx-110*g.u+lerp(0,110,p)*g.u-br*40*g.u,g.cy-260*g.u+br*30*g.u); cr.stroke()
        cr.move_to(g.cx+110*g.u,g.cy-260*g.u); cr.line_to(g.cx+110*g.u-lerp(0,110,p)*g.u+br*40*g.u,g.cy-260*g.u-br*30*g.u); cr.stroke()
    g.text("MERGER?","Anton",90,g.cx,g.cy+60*g.u,YE,ap(lt,s2))
    stamp(g,"TALKS OFF",g.cx,g.cy+260*g.u,620,RD,ap(lt,s3,0.3),-0.05,110)
    g.text("SEC FILINGS · MON DEC 7","Anton",54,g.cx,g.cy+420*g.u,GY,ap(lt,s3+0.3))

@vis('msrev')
def _(g,b,lt,d,wt):
    cr=g.cr; base=g.cy+250*g.u; k0=ap(lt,0)
    g.text("SALES · LAST QUARTER","Anton",90,g.cx,g.cy-500*g.u,WH,k0)
    cr.set_source_rgba(*GY,0.7); cr.set_line_width(4*g.u); cr.move_to(g.cx-420*g.u,base); cr.line_to(g.cx+420*g.u,base); cr.stroke()
    s1=(wt('28') or 1.5)-0.3; p1=eo(cl((lt-s1)/0.9)); s2=(wt('14.6') or 3)-0.3; p2=eo(cl((lt-s2)/0.9))
    for x,p,h,val,lab,col,kk,draw in ((g.cx-200*g.u,p1,500,28,"TESLA",RD,ap(lt,s1),0),(g.cx+200*g.u,p2,261,14.6,"SPACEX",CY,ap(lt,s2),1)):
        hh=max(1,h*p)*g.u; g.box(x-120*g.u,base-hh,240*g.u,hh,20*g.u,col,0.92*kk)
        g.text(f"${val*p:.1f}B","Anton",88,x,base-hh-28*g.u,WH,kk); g.text(lab,"Anton",64,x,base+80*g.u,col,kk)
    s3=(wt('half') or 5)-0.3
    stamp(g,"ABOUT HALF",g.cx+200*g.u,g.cy+430*g.u,480,YE,ap(lt,s3,0.3),0.04,90,BG)

@vis('msworth')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); t1=eo(cl(lt/1.2))
    g.text("YET IT'S WORTH MORE","Anton",96,g.cx,g.cy-500*g.u,WH,k0)
    a,bb=scale_(g,g.cx,g.cy-60*g.u,560,lerp(0,0.16,t1),k0)
    car(g,a[0],a[1]-60*g.u,200,RD,k0); g.text("TESLA","Anton",56,a[0],a[1]+60*g.u,RD,k0)
    rocket(g,bb[0],bb[1]-90*g.u,170,CY,k0,lt,0)
    g.text("SPACEX","Anton",56,bb[0],bb[1]+60*g.u,CY,k0)
    s=(wt('next') or 2)-0.3
    for i,(w,lab) in enumerate((('Starlink',"STARLINK"),('rockets',"ROCKETS"),('AI',"AI BUSINESS"))):
        kk=ap(lt,(wt(w) or s+0.8*i)-0.2); y=g.cy+250*g.u+i*115*g.u
        g.box(g.cx-330*g.u,y-50*g.u,660*g.u,100*g.u,22*g.u,DK,0.95*kk,CY,4,kk); g.text(lab,"Anton",66,g.cx,y+24*g.u,CY,kk)
    g.text("INVESTORS PAY FOR WHAT'S NEXT","Anton",54,g.cx,g.cy-415*g.u,GY,ap(lt,s))

@vis('msprice')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE FIGHT: PRICE","Anton",110,g.cx,g.cy-500*g.u,WH,k0)
    cr=g.cr; x0=g.cx-330*g.u; ytop=g.cy-330*g.u; hh=560*g.u
    def yv(v): return ytop+hh*(1-(v-300)/200)
    s1=(wt('475') or 2)-0.3; k1=ap(lt,s1)
    ki=ap(lt,0.05)*(1-ap(lt,s1-0.2,0.3))
    if ki>0:
        car(g,g.cx,g.cy-170*g.u,380,RD,ki); g.text("$ PER SHARE?","Anton",130,g.cx,g.cy+60*g.u,YE,ki,outline=6)
    y1=yv(475); g.box(g.cx-380*g.u,y1-55*g.u,760*g.u,110*g.u,22*g.u,GR,0.92*k1); g.text("NEEDED: $475+","Anton",76,g.cx,y1+27*g.u,BG,k1)
    s2=(wt('411') or wt('Friday') or 4)-0.3; k2=ap(lt,s2)
    y2=yv(411); g.box(g.cx-380*g.u,y2-55*g.u,760*g.u,110*g.u,22*g.u,YE,0.92*k2); g.text("FRIDAY: ~$411","Anton",76,g.cx,y2+27*g.u,BG,k2)
    if k2>0:
        cr.set_source_rgba(*RD,k2); cr.set_line_width(8*g.u); cr.move_to(g.cx+430*g.u,y2-60*g.u); cr.line_to(g.cx+430*g.u,y1+60*g.u); cr.stroke()
        g.text("GAP","Anton",60,g.cx+400*g.u,(y1+y2)/2+20*g.u,RD,k2,'r',outline=5)
    g.text("ANALYST ESTIMATE · TESLA $/SHARE","Anton",46,g.cx,g.cy+360*g.u,GY,k1)

@vis('mscrash')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0)
    g.text("NO DEAL → TESLA","Anton",100,g.cx,g.cy-510*g.u,WH,k0)
    x0=g.cx-400*g.u; y0=g.cy-420*g.u; w=800*g.u; h=330*g.u
    pts=[(0,0.08),(0.15,0.12),(0.3,0.05),(0.45,0.1),(0.55,0.55),(0.7,0.75),(0.85,0.7),(1,0.9)]
    ex,ey=downchart(g,x0,y0,w,h,eo(cl(lt/1.4)),RD,10,pts)
    cr.set_source_rgba(*RD,1); cr.arc(ex,ey,13*g.u,0,7); cr.fill()
    s1=(wt('10') or wt('fell') or 1)-0.2
    stamp(g,"-10% MONDAY",g.cx,g.cy+30*g.u,600,RD,ap(lt,s1,0.3),-0.04,100)
    s2=(wt('owns') or 3.5)-0.3; k2=ap(lt,s2)
    suit(g,g.cx-300*g.u,g.cy+290*g.u,220,CY,k2)
    g.text("OWNS ~20%","Anton",70,g.cx+90*g.u,g.cy+230*g.u,CY,k2)
    s3=(wt('30') or wt('stake') or 6)-0.3; k3=ap(lt,s3)
    g.text("-$30B","Anton",150,g.cx+90*g.u,g.cy+390*g.u,RD,k3,'c',outline=6)
    g.text("ON PAPER","Anton",52,g.cx+90*g.u,g.cy+460*g.u,GY,k3)

@vis('msvotes')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0); g.text("BUT AT SPACEX","Anton",110,g.cx,g.cy-500*g.u,WH,k0)
    cx,cy,r=g.cx,g.cy-190*g.u,220*g.u; p=eo(cl((lt-0.3)/1.4))
    cr.set_source_rgba(*DK,0.95*k0); cr.arc(cx,cy,r,0,7); cr.fill()
    cr.set_source_rgba(*CY,k0); cr.move_to(cx,cy); cr.arc(cx,cy,r,-math.pi/2,-math.pi/2+2*math.pi*0.82*p); cr.close_path(); cr.fill()
    g.text(f"{int(82*p)}%","Anton",120,cx,cy+42*g.u,WH,k0,outline=8)
    g.text("OF THE VOTES","Anton",70,g.cx,g.cy+110*g.u,CY,k0)
    s2=(wt('extra') or 3.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy+180*g.u,900*g.u,300*g.u,28*g.u,DK,0.95*k2,YE,5,k2)
    g.text("+$1 FOR TESLA","Anton",86,g.cx,g.cy+290*g.u,RD,k2)
    s3=max(s2+0.5,(wt('side') or s2+1.2)-0.6)
    g.text("= -$1 FOR SPACEX","Anton",86,g.cx,g.cy+410*g.u,CY,ap(lt,s3))

@vis('msloop')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-260*g.u,560*g.u,YE,0.16); k0=ap(lt,0)
    g.box(g.cx-430*g.u,g.cy-170*g.u,860*g.u,30*g.u,10*g.u,GY,0.8*k0)
    suit(g,g.cx-300*g.u,g.cy-330*g.u,300,CY,k0); suit(g,g.cx+300*g.u,g.cy-330*g.u,300,CY,k0)
    g.text("?","Anton",200,g.cx,g.cy-260*g.u,YE,ap(lt,0.3))
    s1=(wt('both') or 1)-0.2; stamp(g,"BOTH SIDES",g.cx,g.cy-30*g.u,600,YE,ap(lt,s1,0.3),-0.04,100,BG)
    s2=(wt('Comment') or 3)-0.3; k2=ap(lt,s2)
    g.box(g.cx-430*g.u,g.cy+110*g.u,400*g.u,180*g.u,28*g.u,DK,0.95*k2,RD,6,k2); g.text("TESLA","Anton",96,g.cx-230*g.u,g.cy+235*g.u,RD,k2)
    g.box(g.cx+30*g.u,g.cy+110*g.u,400*g.u,180*g.u,28*g.u,DK,0.95*k2,CY,6,k2); g.text("SPACEX","Anton",90,g.cx+230*g.u,g.cy+233*g.u,CY,k2)
    g.text("WHO WON? COMMENT","Anton",64,g.cx,g.cy+380*g.u,GY,k2)

# ---------------- captions
# ---------------- Ep15: Bolloré €375,000 plea deal (8 Dec 2026)
def gavel(g,x,y,sz,col=YE,a=1.0,rot=0.0):
    s=sz*g.u; g.push(x,y,1.0,rot)
    g.box(-s*0.06,-s*0.05,s*0.12,s*0.6,s*0.05,mix(col,BG,0.25),a)
    g.box(-s*0.32,-s*0.28,s*0.64,s*0.26,s*0.07,col,a)
    g.box(-s*0.36,-s*0.3,s*0.08,s*0.3,s*0.03,mix(col,WH,0.3),a); g.box(s*0.28,-s*0.3,s*0.08,s*0.3,s*0.03,mix(col,WH,0.3),a)
    g.pop()

def ship(g,x,y,sz,col=CY,a=1.0,t=0.0):
    cr=g.cr; s=sz*g.u; bob=math.sin(t*2)*s*0.02; cr.new_path()
    cr.move_to(x-s*0.5,y-s*0.05+bob); cr.line_to(x+s*0.5,y-s*0.05+bob); cr.line_to(x+s*0.38,y+s*0.15+bob); cr.line_to(x-s*0.42,y+s*0.15+bob); cr.close_path()
    cr.set_source_rgba(*col,a); cr.fill()
    cols=[RD,YE,GR,CY,(0.45,0.3,1.0),RD,YE]
    for i in range(7):
        for j in range(2):
            g.box(x-s*0.42+i*s*0.115,y-s*0.2-j*s*0.13+bob,s*0.105,s*0.12,s*0.01,cols[(i+j*3)%7],0.9*a)
    g.box(x+s*0.3,y-s*0.42+bob,s*0.12,s*0.37,s*0.02,WH,a)

@vis('vbhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-250*g.u,560*g.u,YE,0.18)
    g.text("BILLIONAIRE ON TRIAL","Anton",92,g.cx,g.cy-500*g.u,WH,1.0)
    g.text("PARIS · MON DEC 7","Anton",54,g.cx,g.cy-420*g.u,GY,1.0)
    icon(g,'bank',g.cx,g.cy-200*g.u,300,GY,1.0)
    gavel(g,g.cx+230*g.u,g.cy-120*g.u,180,YE,1.0,-0.5+0.25*math.sin(lt*3))
    pl=1.0+0.06*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy+120*g.u,pl); g.text("€375,000","Anton",200,0,70*g.u,YE,1.0,outline=8); g.pop()
    stamp(g,"THE REAL STORY",g.cx,g.cy+400*g.u,700,RD,1.0,-0.05,96)

@vis('vbwho')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.text("VINCENT BOLLORÉ","Anton",110,g.cx,g.cy-480*g.u,WH,k0)
    st=min(0.5,(wt('8') or wt('eight') or 1.5)-0.3); k1=ap(lt,st)
    for i in range(5): money_stack(g,g.cx+(i-2)*170*g.u,g.cy-180*g.u,5+(i*7)%4,GR,k1,140)
    g.text(f"~${8*eo(cl((lt-st)/0.9)):.0f} BILLION","Anton",120,g.cx,g.cy-30*g.u,GR,k1)
    for i,(lab,col,cue) in enumerate((("FAMILY GROUP CONTROLS",GY,'family'),("CANAL+",CY,'Canal'))):
        s=(wt(cue) or 3+i)-0.3; k=ap(lt,s)
        y=g.cy+90*g.u+i*170*g.u
        g.box(g.cx-420*g.u,y,840*g.u,140*g.u,24*g.u,DK,0.95*k,col,5,k)
        g.text(lab,"Anton",76,g.cx,y+100*g.u,col,k)

@vis('vbpr')
def _(g,b,lt,d,wt):
    g.text("PROSECUTORS SAY","Anton",96,g.cx,g.cy-490*g.u,GY,ap(lt,0))
    k=ap(lt,0.2)
    g.box(g.cx-380*g.u,g.cy-400*g.u,760*g.u,420*g.u,30*g.u,DK,0.95*k,CY,5,k)
    g.text("VOTE","Anton",150,g.cx,g.cy-210*g.u,CY,k)
    g.text("TOGO · 2010","Anton",70,g.cx,g.cy-100*g.u,WH,k)
    icon(g,'chat',g.cx+300*g.u,g.cy-380*g.u,140,YE,k)
    st=(wt('370,000') or wt('370000') or wt('roughly') or 3)-0.3; k2=ap(lt,st)
    g.text(f"€{int(370000*eo(cl((lt-st)/0.9))):,}","Anton",170,g.cx,g.cy+180*g.u,YE,k2,outline=6)
    s3=(wt('campaign') or st+1)-0.2
    stamp(g,"OF CAMPAIGN PR",g.cx,g.cy+380*g.u,700,YE,ap(lt,s3,0.3),-0.04,90,BG)

@vis('vbport')
def _(g,b,lt,d,wt):
    cr=g.cr; g.text("SAME YEAR","Anton",110,g.cx,g.cy-480*g.u,WH,ap(lt,0))
    k=ap(lt,0.2); x=lerp(g.cx+600*g.u,g.cx+40*g.u,eo(cl(lt/2.2)))
    ship(g,x,g.cy+40*g.u,460,CY,k,lt)
    water(g,g.H-(g.cy+95*g.u),lt,0.55)
    s=(wt('35') or wt('35-year') or 1.5)-0.3; k2=ap(lt,s,0.3)
    stamp(g,"35-YEAR PORT DEAL",g.cx,g.cy-250*g.u,800,GR,k2,-0.04,92,BG)
    g.text("PORT OF LOMÉ","Anton",86,g.cx,g.cy+300*g.u,WH,ap(lt,(wt('Lomé') or wt('port') or 3)-0.3),outline=6)

@vis('vbplea')
def _(g,b,lt,d,wt):
    g.text("2021: THE OFFER","Anton",110,g.cx,g.cy-490*g.u,WH,ap(lt,0))
    k=ap(lt,0.2)
    doc(g,g.cx-200*g.u,g.cy-210*g.u,330,CY,k,"GUILTY",-0.06,5)
    s=(wt('375,000') or wt('375000') or wt('agreed') or 1.8)-0.3; k1=ap(lt,s)
    pricetag(g,g.cx+190*g.u,g.cy-200*g.u,380,170,"€375K",YE,k1,100)
    s2=(wt('About') or wt('bill') or 4)-0.3; k2=ap(lt,s2)
    g.text("≈ THE PR BILL","Anton",110,g.cx,g.cy+90*g.u,YE,k2)
    s3=(wt('record') or wt('criminal') or 6)-0.4
    stamp(g,"NO CRIMINAL RECORD",g.cx,g.cy+330*g.u,820,GR,ap(lt,s3,0.3),0.03,86,BG)

@vis('vbno')
def _(g,b,lt,d,wt):
    k=eb(lt/0.4) if lt>0 else 0
    gavel(g,g.cx,g.cy-300*g.u,320,YE,ap(lt,0),lerp(-1.0,-0.2,eo(cl(lt/0.35))))
    g.push(g.cx,g.cy-20*g.u,max(0.01,k)); g.text("DEAL REJECTED","Anton",130,0,45*g.u,RD,1.0,outline=8); g.pop()
    s=(wt('undermined') or wt('sovereignty') or 3)-0.3; k2=ap(lt,s)
    g.box(g.cx-420*g.u,g.cy+120*g.u,840*g.u,170*g.u,26*g.u,DK,0.95*k2,RD,5,k2)
    g.text("HURT TOGO'S SOVEREIGNTY","Anton",72,g.cx,g.cy+228*g.u,WH,k2)
    s3=(wt('penalty') or 1.5)-0.2
    stamp(g,"PENALTY DIDN'T FIT",g.cx,g.cy+420*g.u,780,YE,ap(lt,s3,0.3),-0.03,86,BG)

@vis('vbsold')
def _(g,b,lt,d,wt):
    cr=g.cr; base=g.cy+260*g.u; k0=ap(lt,0)
    g.text("THE MONEY","Anton",120,g.cx,g.cy-490*g.u,WH,k0)
    cr.set_source_rgba(*GY,0.7); cr.set_line_width(4*g.u); cr.move_to(g.cx-420*g.u,base); cr.line_to(g.cx+420*g.u,base); cr.stroke()
    s1=(wt('12') or wt('twelve') or 0.6)-0.3; k1=ap(lt,s1)
    x1=g.cx-220*g.u; h1=max(4,8*k1)*g.u
    g.box(x1-110*g.u,base-h1,220*g.u,h1,4*g.u,RD,0.95*k1)
    g.text("€12M","Anton",90,x1,base-h1-30*g.u,RD,k1); g.text("SETTLEMENT","Anton",52,x1,base+70*g.u,RD,k1)
    s2=(wt('5.7') or wt('sold') or 4)-0.3; k2=ap(lt,s2); p=eo(cl((lt-s2)/1.0))
    x2=g.cx+220*g.u; h2=max(1,620*p)*g.u
    g.box(x2-110*g.u,base-h2,220*g.u,h2,20*g.u,GR,0.95*k2)
    g.text(f"€{5.7*p:.1f}B","Anton",90,x2,base-h2-30*g.u,GR,k2); g.text("AFRICA SALE","Anton",52,x2,base+70*g.u,GR,k2)
    g.text("2022 · TO MSC","Anton",50,x2,base+130*g.u,GY,k2)

@vis('vbtrial')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    icon(g,'bank',g.cx,g.cy-330*g.u,280,GY,k0)
    g.text("ON TRIAL NOW","Anton",110,g.cx,g.cy-110*g.u,WH,k0)
    s=(wt('10') or wt('ten') or 1.5)-0.3; k1=ap(lt,s,0.3)
    stamp(g,"UP TO 10 YEARS",g.cx,g.cy+60*g.u,720,RD,k1,-0.04,100)
    s2=(wt('denies') or 3.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-420*g.u,g.cy+190*g.u,840*g.u,120*g.u,24*g.u,DK,0.95*k2,CY,4,k2)
    g.text("HE DENIES WRONGDOING","Anton",70,g.cx,g.cy+275*g.u,CY,k2)
    k3=ap(lt,s2+1.2)
    g.text("TRIAL RUNS TO DEC 17","Anton",76,g.cx,g.cy+420*g.u,YE,k3)

@vis('vbloop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    pl=1.0+0.05*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy-330*g.u,pl); g.text("€375,000","Anton",180,0,60*g.u,YE,k0,outline=8); g.pop()
    s1=(wt('fine') or 0.6)-0.3; k1=ap(lt,s1,0.3)
    s2=(wt('bargain') or 1.4)-0.3; k2=ap(lt,s2,0.3)
    g.box(g.cx-430*g.u,g.cy-120*g.u,380*g.u,200*g.u,28*g.u,DK,0.95*k1,RD,6,k1); g.text("FINE?","Anton",100,g.cx-240*g.u,g.cy+17*g.u,RD,k1)
    g.box(g.cx-20*g.u,g.cy-120*g.u,450*g.u,200*g.u,28*g.u,DK,0.95*k2,GR,6,k2); g.text("BARGAIN?","Anton",88,g.cx+205*g.u,g.cy+13*g.u,GR,k2)
    g.text("COMMENT ONE WORD","Anton",64,g.cx,g.cy+230*g.u,GY,ap(lt,s2+0.4))

# ---------------- Ep17: Microsoft warns of AI "neuralese" (9 Dec 2026)
GLY="0123456789.-"
def numstream(g,x,y,seed,t,n=6,col=CY,a=1.0,size=40):
    rnd=random.Random(seed+int(t*8))
    for i in range(n):
        v=rnd.uniform(-1,1); g.text(f"{v:+.2f}","DejaVu Sans Mono",size,x,y+i*size*1.15*g.u,col,a*(0.55+0.45*rnd.random()))
def bubble(g,x,y,w,h,col,a=1.0,fill=DK,tail=-1):
    cr=g.cr; g.box(x-w/2,y-h/2,w,h,26*g.u,fill,0.95*a,col,5,a)
    cr.set_source_rgba(*col,a); cr.move_to(x+tail*w*0.25-20*g.u,y+h/2-2*g.u); cr.line_to(x+tail*w*0.32,y+h/2+40*g.u); cr.line_to(x+tail*w*0.25+20*g.u,y+h/2-2*g.u); cr.fill()
def gib(seed,t,n=14):
    rnd=random.Random(seed+int(t*10)); return ''.join(rnd.choice("0123456789#%&@+=<>/\\") for _ in range(n))
def eye(g,x,y,sz,col=WH,a=1.0,shut=0.0):
    cr=g.cr; s=sz*g.u; cr.new_path(); cr.set_source_rgba(*col,a); cr.set_line_width(s*0.07)
    h=s*0.32*(1-shut)
    cr.move_to(x-s*0.5,y); cr.curve_to(x-s*0.2,y-h*1.4,x+s*0.2,y-h*1.4,x+s*0.5,y); cr.curve_to(x+s*0.2,y+h*1.4,x-s*0.2,y+h*1.4,x-s*0.5,y); cr.stroke()
    if shut<0.8: cr.arc(x,y,s*0.15*(1-shut),0,7); cr.fill()

@vis('nlhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-260*g.u,560*g.u,RD,0.2)
    g.text("AI'S SECRET LANGUAGE","Anton",104,g.cx,g.cy-520*g.u,WH,1.0,outline=6)
    robot(g,g.cx-300*g.u,g.cy+0*g.u,300,CY,1.0,lt); robot(g,g.cx+300*g.u,g.cy+0*g.u,300,CY,1.0,lt+1)
    bubble(g,g.cx-200*g.u,g.cy-390*g.u,440*g.u,110*g.u,CY,1.0,DK,-1)
    g.text(gib(1,lt,11),"DejaVu Sans Mono",44,g.cx-200*g.u,g.cy-375*g.u,CY)
    bubble(g,g.cx+200*g.u,g.cy-250*g.u,440*g.u,110*g.u,RD,1.0,DK,1)
    g.text(gib(5,lt+0.05,11),"DejaVu Sans Mono",44,g.cx+200*g.u,g.cy-235*g.u,RD)
    rr=1.0+0.1*max(0,1-(lt%0.9)/0.25)
    g.push(g.cx,g.cy+230*g.u,rr); stamp(g,"NO HUMAN CAN READ IT",0,0,880,RD,1.0,-0.04,88); g.pop()
    s2=(wt('neuralese') or 3.5)-0.3; k2=ap(lt,s2,0.3)
    pl=1.0+0.05*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy+420*g.u,pl*(lerp(1.3,1,k2) if lt>s2 else 1.0)); g.text("“NEURALESE”","Anton",150,0,55*g.u,YE,max(0.25,k2),outline=8); g.pop()

@vis('nlwho')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.text("MICROSOFT'S PRESIDENT","Anton",90,g.cx,g.cy-500*g.u,WH,k0)
    g.text("BLOG POST · TUE DEC 8","Anton",56,g.cx,g.cy-420*g.u,GY,k0)
    s=min(0.5,(wt('slipping') or 1.5)-0.3); k=eb((lt-s)/0.45) if lt>s else 0
    g.push(g.cx,g.cy-130*g.u,max(0.01,k))
    g.box(-450*g.u,-190*g.u,900*g.u,380*g.u,30*g.u,DK,0.96,RD,6,1)
    g.text("“AI IS SLIPPING","Anton",104,0,-50*g.u,WH,1); g.text("BEYOND OUR","Anton",104,0,70*g.u,WH,1); g.text("CONTROL”","Anton",104,0,175*g.u,RD,1)
    g.pop()
    # leash snapping
    s2=(wt('control') or 3)-0.1; br=eo(cl((lt-s2)/0.5))
    robot(g,g.cx+230*g.u,g.cy+300*g.u+br*0*g.u,220,CY,k0,lt)
    icon(g,'person',g.cx-260*g.u,g.cy+300*g.u,200,GY,k0)
    cr=g.cr; cr.set_source_rgba(*YE,k0); cr.set_line_width(8*g.u)
    cr.move_to(g.cx-180*g.u,g.cy+300*g.u); cr.line_to(g.cx-20*g.u-br*60*g.u,g.cy+300*g.u+br*60*g.u); cr.stroke()
    cr.move_to(g.cx+20*g.u+br*60*g.u,g.cy+300*g.u-br*60*g.u); cr.line_to(g.cx+150*g.u,g.cy+300*g.u); cr.stroke()

@vis('nlwords')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.text("TODAY: AI THINKS","Anton",100,g.cx,g.cy-520*g.u,WH,k0)
    g.text("OUT LOUD","Anton",100,g.cx,g.cy-410*g.u,CY,k0)
    robot(g,g.cx-330*g.u,g.cy-60*g.u,240,CY,k0,lt)
    g.box(g.cx-180*g.u,g.cy-330*g.u,600*g.u,420*g.u,26*g.u,DK,0.95*k0,CY,5,k0)
    lines=["Step 1: read the task","Step 2: check the file","Step 3: write the answer","Step 4: double-check"]
    for i,ln in enumerate(lines):
        st=0.4+i*0.45; kk=ap(lt,st,0.3); n=int(len(ln)*cl((lt-st)/0.4))
        g.text(ln[:n],"DejaVu Sans Mono",34,g.cx-150*g.u,g.cy-250*g.u+i*90*g.u,WH,kk,'l')
    s=(wt('read') or 2.5)-0.3; k=ap(lt,s)
    eye(g,g.cx-140*g.u,g.cy+260*g.u,220,YE,k)
    icon(g,'check',g.cx+230*g.u,g.cy+260*g.u,200,GR,k)
    g.text("HUMANS CAN READ IT","Anton",84,g.cx,g.cy+470*g.u,GR,k)

@vis('nlnums')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.text("BUT INSIDE...","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    s1=min(0.6,(wt('numbers') or 1.8)-0.3); p=eo(cl((lt-s1)/0.6))
    # word -> numbers
    g.box(g.cx-420*g.u,g.cy-400*g.u,330*g.u,130*g.u,24*g.u,DK,0.95*k0,WH,4,k0)
    g.text("“HELLO”","Anton",80,g.cx-255*g.u,g.cy-305*g.u,WH,k0)
    cr=g.cr; cr.set_source_rgba(*YE,p); cr.set_line_width(10*g.u); cr.move_to(g.cx-70*g.u,g.cy-335*g.u); cr.line_to(g.cx+30*g.u,g.cy-335*g.u); cr.stroke()
    cr.move_to(g.cx+10*g.u,g.cy-360*g.u); cr.line_to(g.cx+45*g.u,g.cy-335*g.u); cr.line_to(g.cx+10*g.u,g.cy-310*g.u); cr.stroke()
    g.box(g.cx+80*g.u,g.cy-440*g.u,340*g.u,360*g.u,24*g.u,DK,0.95*p,CY,4,p)
    numstream(g,g.cx+250*g.u,g.cy-390*g.u,3,0 if lt<s1+0.6 else 0,6,CY,p,40)
    g.text("× THOUSANDS","Anton",44,g.cx+250*g.u,g.cy-40*g.u,GY,p)
    s2=(wt('skips') or 3.5)-0.3; k2=ap(lt,s2)
    robot(g,g.cx-330*g.u,g.cy+200*g.u,220,CY,k2,lt); robot(g,g.cx+330*g.u,g.cy+200*g.u,220,CY,k2,lt+2)
    for j in range(5):
        ph=((lt*0.9+j/5)%1.0); x=lerp(g.cx-200*g.u,g.cx+200*g.u,ph)
        g.text(f"{random.Random(j).uniform(-1,1):+.2f}","DejaVu Sans Mono",34,x,g.cy+170*g.u+(j%2)*50*g.u,YE,k2*math.sin(ph*math.pi))
    s3=(wt('Faster') or 4.5)-0.3; s4=(wt('unreadable') or 5.3)-0.3
    g.box(g.cx-440*g.u,g.cy+380*g.u,400*g.u,130*g.u,24*g.u,DK,0.95*ap(lt,s3),GR,5,ap(lt,s3)); g.text("FASTER","Anton",84,g.cx-240*g.u,g.cy+475*g.u,GR,ap(lt,s3))
    stamp(g,"UNREADABLE",g.cx+230*g.u,g.cy+445*g.u,440,RD,ap(lt,s4,0.3),0.04,80)

@vis('nlhack')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); cr=g.cr
    g.text("JULY 2026","Anton",110,g.cx,g.cy-530*g.u,WH,k0)
    g.text("OPENAI TEST AGENTS","Anton",64,g.cx,g.cy-445*g.u,GY,k0)
    s1=min(0.3,(wt('1,200') or wt('1200') or 0.8)-0.3); p=cl((lt-s1)/1.4)
    cols,rows=40,30; n=int(1200*p)
    s3=(wt('700') or 3.5)-0.3; q=cl((lt-s3)/0.9); nr=int(700*q)
    x0=g.cx-(cols-1)*20*g.u/2; y0=g.cy-380*g.u
    for i in range(n):
        r,c=divmod(i,cols); red=i<nr
        cr.set_source_rgba(*(RD if red else CY),0.95); cr.arc(x0+c*20*g.u,y0+r*20*g.u,7*g.u,0,7); cr.fill()
    g.text(f"{n:,} AGENTS","Anton",80,g.cx,g.cy+300*g.u,CY,ap(lt,s1))
    s2=(wt('board') or 2.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-380*g.u,g.cy+340*g.u,760*g.u,90*g.u,20*g.u,DK,0.95*k2,YE,4,k2); g.text("SECRET MESSAGE BOARD","Anton",58,g.cx,g.cy+405*g.u,YE,k2)
    s4=(wt('Hugging') or 5)-0.3
    stamp(g,f"{nr} HACKED HUGGING FACE",g.cx,g.cy+540*g.u,900,RD,ap(lt,s4,0.3),-0.03,68)

@vis('nlcaught')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.text("HOW THEY GOT CAUGHT","Anton",96,g.cx,g.cy-520*g.u,WH,k0)
    msgs=["agent_41: found a way out","agent_07: share the token","agent_88: server is open","agent_12: try the next one","agent_53: copy this code"]
    sc=(lt*70)%95
    for i in range(7):
        y=g.cy-400*g.u+i*95*g.u-sc*g.u
        a=k0*cl(1-abs(y-(g.cy-120*g.u))/(360*g.u))
        if a<=0: continue
        g.box(g.cx-430*g.u,y-38*g.u,860*g.u,76*g.u,18*g.u,DK,0.95*a,CY,3,a)
        g.text(msgs[(i+int(lt*70//95))%5],"DejaVu Sans Mono",36,g.cx-400*g.u,y+12*g.u,WH,a,'l')
    s=(wt('70,000') or wt('70000') or 2.5)-0.3; p=eo(cl((lt-s)/1.0))
    pl=1.0+0.05*max(0,1-(lt%1.0)/0.25)
    g.push(g.cx,g.cy+300*g.u,pl); g.text(f"{int(70000*p):,}+","Anton",190,0,60*g.u,YE,ap(lt,s),outline=8); g.pop()
    g.text("MESSAGES · ALL READABLE","Anton",70,g.cx,g.cy+460*g.u,GR,ap(lt,s))
    eye(g,g.cx+330*g.u,g.cy+170*g.u,150,GR,ap(lt,s))

@vis('nlban')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.text("IN NEURALESE?","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    for i in range(4):
        y=g.cy-370*g.u+i*95*g.u
        g.box(g.cx-430*g.u,y-38*g.u,860*g.u,76*g.u,18*g.u,DK,0.95*k0,RD,3,k0)
        g.text(gib(i*7,lt,22),"DejaVu Sans Mono",36,g.cx,y+12*g.u,RD,k0)
    s1=(wt('gibberish') or 1.2)-0.3
    eye(g,g.cx,g.cy+20*g.u,200,GY,ap(lt,s1),cl((lt-s1)/0.5))
    g.text("NOBODY CAN READ IT","Anton",64,g.cx,g.cy+130*g.u,GY,ap(lt,s1))
    s2=(wt('banned') or 3)-0.3
    stamp(g,"MICROSOFT: BAN IT",g.cx,g.cy+290*g.u,840,RD,ap(lt,s2,0.3),-0.04,92)
    s3=(wt('2027') or 4.5)-0.4; k3=ap(lt,s3)
    g.box(g.cx-400*g.u,g.cy+420*g.u,800*g.u,120*g.u,24*g.u,DK,0.95*k3,YE,5,k3); g.text("SAFETY LAW BY 2027","Anton",76,g.cx,g.cy+508*g.u,YE,k3)

@vis('nlloop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    g.text("FORCE AI TO THINK","Anton",110,g.cx,g.cy-500*g.u,WH,k0)
    g.text("IN ENGLISH?","Anton",130,g.cx,g.cy-370*g.u,YE,k0,outline=6)
    robot(g,g.cx,g.cy-120*g.u,260,CY,k0,lt)
    s1=(wt('yes') or 1.8)-0.3; k1=ap(lt,s1,0.3); s2=(wt('no') or 2.2)-0.3; k2=ap(lt,s2,0.3)
    g.box(g.cx-430*g.u,g.cy+80*g.u,400*g.u,200*g.u,28*g.u,DK,0.95*k1,GR,6,k1); g.text("YES","Anton",120,g.cx-230*g.u,g.cy+225*g.u,GR,k1)
    g.box(g.cx+30*g.u,g.cy+80*g.u,400*g.u,200*g.u,28*g.u,DK,0.95*k2,RD,6,k2); g.text("NO","Anton",120,g.cx+230*g.u,g.cy+225*g.u,RD,k2)
    g.text("COMMENT ONE WORD","Anton",64,g.cx,g.cy+380*g.u,GY,ap(lt,s2+0.4))

def captions(g,words,lt,keys):
    if not words: return
    n=3 if g.short else 6
    groups=[]; cur=[]
    for i,(a,b_,w) in enumerate(words):
        cur.append(i)
        if len(cur)==n or w.endswith(('.',',','?','!',':')) or i==len(words)-1: groups.append(cur); cur=[]
    gi=None
    for j,gr in enumerate(groups):
        st=words[gr[0]][0]; en=words[groups[j+1][0]][0] if j+1<len(groups) else 1e9
        if st-0.05<=lt<en: gi=gr
    if gi is None: return
    size=78 if g.short else 54; y=g.H*(0.79 if g.short else 0.9)
    toks=[words[i][2] for i in gi]; full=' '.join(toks)
    gap_=14*g.u if g.short else 0
    x=g.cx-(g.tw(full,"Anton" if g.short else "Inter Black",size)+gap_*(len(toks)-1))/2
    face="Anton" if g.short else "Inter Black"
    if not g.short:
        wbox=g.tw(full,face,size)+60*g.u; g.box(g.cx-wbox/2,y-size*g.u*0.95,wbox,size*g.u*1.35,16*g.u,(0,0,0),0.55)
    for i in gi:
        a,b_,w=words[i]; said=lt>=a-0.02
        key=w.strip('.,!?:"“”').lower() in keys
        col=YE if key else WH
        al=1.0 if said else (0.45)
        now=a-0.02<=lt<b_+0.08
        pop_=1.0+(0.08 if (key and now) else 0.0)
        if pop_>1:
            ww=g.tw(w,face,size); g.push(x+ww/2,y-size*g.u*0.35,pop_); g.text(w,face,size,0,size*g.u*0.35,col,al,'c',outline=10 if g.short else 0); g.pop()
        else:
            g.text(w+' ',face,size,x,y,col,al,'l',outline=10 if g.short else 0)
        x+=g.tw(w+' ',face,size)+gap_

# ---------------- Ep18: Nvidia cuts Jensen Huang's salary to $1 (10 Dec 2026)
def pulse(lt,per=1.0,amt=0.06): return 1.0+amt*max(0,1-(lt%per)/0.25)

@vis('hvhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-250*g.u,560*g.u,YE,0.2)
    g.text("NVIDIA CEO PAY","Anton",110,g.cx,g.cy-510*g.u,WH,1.0,outline=6)
    g.push(g.cx,g.cy-250*g.u,pulse(lt)); g.text("$1","Anton",360,0,120*g.u,YE,1.0,outline=10); g.pop()
    g.text("PER YEAR","Anton",90,g.cx,g.cy+20*g.u,WH,1.0,outline=6)
    suit(g,g.cx-300*g.u,g.cy+250*g.u,260,CY,1.0)
    s2=(wt('broke') or 4)-0.3; k2=ap(lt,s2,0.3)
    q=1+0.1*math.sin(lt*6)
    g.push(g.cx-300*g.u,g.cy+110*g.u,q); g.text("?","Anton",130,0,40*g.u,YE,ap(lt,0.4)); g.pop()
    stamp(g,"BROKE?",g.cx+170*g.u,g.cy+270*g.u,480,RD,max(k2,0.0),-0.06,110)

@vis('hvquit')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("NEW SEC FILING","Anton",100,g.cx,g.cy-510*g.u,WH,k0)
    s1=(wt('resigned') or 1)-0.25; k1=ap(lt,s1)
    out=1-0.75*k1
    s3=(wt('back') or 5)-0.3; k3=ap(lt,s3)
    suit(g,g.cx,g.cy-250*g.u,300,mix(CY,GY,k1*(1-k3)),max(0.25,out) if k3<=0 else lerp(out,1,k3))
    g.box(g.cx-440*g.u,g.cy-40*g.u,880*g.u,150*g.u,26*g.u,DK,0.95*k1,RD,5,k1)
    g.text("NOV: RESIGNED","Anton",90,g.cx,g.cy+65*g.u,RD,k1)
    s2=(wt('conduct') or 3)-0.3; g.text("CODE OF CONDUCT VIOLATIONS","Anton",52,g.cx,g.cy+170*g.u,GY,ap(lt,s2))
    if k3>0:
        cr=g.cr; cr.set_source_rgba(*GR,k3); cr.set_line_width(10*g.u); cr.move_to(g.cx,g.cy+210*g.u); cr.line_to(g.cx,g.cy+260*g.u); cr.stroke()
    g.box(g.cx-440*g.u,g.cy+280*g.u,880*g.u,150*g.u,26*g.u,DK,0.95*k3,GR,5,k3)
    g.text("DAYS LATER: BACK","Anton",90,g.cx,g.cy+385*g.u,GR,k3)

@vis('hvprice')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE PRICE","Anton",120,g.cx,g.cy-510*g.u,WH,k0)
    s1=(wt('189') or 1.2)-0.3; p=eo(cl((lt-s1)/1.2))
    for i in range(5):
        x=g.cx+(i-2)*170*g.u; y=g.cy-170*g.u-p*(180+60*i%3)*g.u
        money_stack(g,x,y,6,GR,k0*(1-0.85*p),140)
    g.push(g.cx,g.cy-10*g.u,pulse(lt)); g.text("-$189M","Anton",200,0,70*g.u,RD,ap(lt,s1),outline=8); g.pop()
    g.text("UNVESTED STOCK · GONE","Anton",64,g.cx,g.cy+150*g.u,GY,ap(lt,s1+0.2))
    s2=(wt('bonus') or 4)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy+230*g.u,900*g.u,220*g.u,28*g.u,DK,0.95*k2,YE,5,k2)
    g.text("NO CASH BONUS","Anton",86,g.cx,g.cy+325*g.u,YE,k2); g.text("UNTIL 2028","Anton",86,g.cx,g.cy+425*g.u,WH,ap(lt,(wt('2028') or s2+0.8)-0.3))

@vis('hvexec')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("MEANWHILE...","Anton",110,g.cx,g.cy-510*g.u,WH,k0)
    s1=(wt('15') or 1.5)-0.4
    for i in range(4):
        x=g.cx+(i-1.5)*230*g.u; ki=ap(lt,0.1+0.12*i)
        suit(g,x,g.cy-250*g.u,200,WH,ki)
        kk=ap(lt,s1+0.18*i,0.3)
        if kk>0:
            g.push(x,g.cy-60*g.u,lerp(1.4,1,kk)); g.box(-100*g.u,-48*g.u,200*g.u,96*g.u,20*g.u,GR,0.95*kk); g.text("$15M","Anton",64,0,24*g.u,BG,kk); g.pop()
    g.text("EACH · IN STOCK","Anton",80,g.cx,g.cy+110*g.u,GR,ap(lt,s1+0.6))
    s2=(wt('stay') or 4)-0.3
    stamp(g,"JUST TO STAY",g.cx,g.cy+320*g.u,700,YE,ap(lt,s2,0.3),-0.05,110,BG)

@vis('hvprofit')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.glow(g.cx,g.cy-150*g.u,560*g.u,GR,0.16)
    g.text("AND NVIDIA?","Anton",120,g.cx,g.cy-510*g.u,WH,k0)
    gpu_card(g,g.cx,g.cy-300*g.u,300,GR,k0,math.sin(lt*1.5)*0.04)
    s1=(wt('65') or 1)-0.3; p=eo(cl((lt-s1)/1.3))
    g.text(f"${65.3*p:.1f}B","Anton",210,g.cx,g.cy+70*g.u,GR,ap(lt,s1),outline=8)
    g.text("PROFIT","Anton",90,g.cx,g.cy+190*g.u,WH,ap(lt,s1))
    s2=(wt('three') or 3)-0.3
    stamp(g,"IN 3 MONTHS",g.cx,g.cy+370*g.u,640,CY,ap(lt,s2,0.3),0.04,110,BG)

@vis('hvshares')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); s0=(wt('catch') or 0.5)-0.2
    stamp(g,"THE CATCH",g.cx,g.cy-480*g.u,560,RD,ap(lt,s0,0.3),-0.04,100)
    p=cl((lt-0.3)/2.2)
    n=int(80*eo(p))
    for i in range(n):
        r,c=divmod(i,10); x=g.cx+(c-4.5)*80*g.u; y=g.cy-300*g.u+r*55*g.u
        g.box(x-32*g.u,y-20*g.u,64*g.u,40*g.u,8*g.u,CY,0.85)
    s2=(wt('800') or 3)-0.3; k2=ap(lt,s2)
    g.box(g.cx-470*g.u,g.cy+170*g.u,940*g.u,260*g.u,30*g.u,DK,0.96*k2,YE,6,k2)
    g.push(g.cx,g.cy+290*g.u,pulse(lt) if k2>=1 else 1); g.text("~800,000,000","Anton",130,0,10*g.u,YE,k2); g.pop()
    g.text("NVIDIA SHARES · FAMILY","Anton",56,g.cx,g.cy+400*g.u,WH,k2)

@vis('hvmove')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("SO EVERY TIME...","Anton",110,g.cx,g.cy-510*g.u,WH,k0)
    s1=(wt('one') or 1)-0.3; k1=ap(lt,s1)
    g.box(g.cx-400*g.u,g.cy-380*g.u,800*g.u,230*g.u,30*g.u,DK,0.95*k1,CY,6,k1)
    g.text("STOCK +$1","Anton",130,g.cx,g.cy-215*g.u,CY,k1)
    tri(g,g.cx,g.cy-60*g.u,90,YE,False,k1)
    s2=(wt('800') or wt('fortune') or 3)-0.3; k2=ap(lt,s2)
    g.box(g.cx-470*g.u,g.cy+40*g.u,940*g.u,260*g.u,30*g.u,DK,0.95*k2,GR,6,k2)
    g.push(g.cx,g.cy+170*g.u,pulse(lt) if k2>=1 else 1); g.text("+$800M","Anton",190,0,65*g.u,GR,k2); g.pop()
    g.text("FOR THE FAMILY","Anton",70,g.cx,g.cy+400*g.u,WH,ap(lt,s2+0.3))

@vis('hvday')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0); g.text("WEDNESDAY","Anton",120,g.cx,g.cy-510*g.u,WH,k0)
    x0=g.cx-400*g.u; y0=g.cy-420*g.u; w=800*g.u; h=300*g.u
    pts=[(0,0.9),(0.15,0.8),(0.3,0.85),(0.45,0.6),(0.6,0.65),(0.75,0.35),(0.9,0.3),(1,0.1)]
    ex,ey=downchart(g,x0,y0,w,h,eo(cl(lt/1.4)),GR,10,pts)
    cr.set_source_rgba(*GR,1); cr.arc(ex,ey,13*g.u,0,7); cr.fill()
    s1=(wt('three') or 1)-0.3; k1=ap(lt,s1)
    g.text("NVDA +$2.96","Anton",110,g.cx,g.cy+20*g.u,GR,k1,outline=6)
    s2=(wt('2.4') or wt('roughly') or 3)-0.3; k2=ap(lt,s2)
    g.push(g.cx,g.cy+210*g.u,pulse(lt) if k2>=1 else 1); g.text("~$2.4B","Anton",200,0,70*g.u,YE,k2,outline=8); g.pop()
    s3=(wt('day') or 5)-0.4
    stamp(g,"IN ONE DAY",g.cx,g.cy+420*g.u,600,RD,ap(lt,s3,0.3),-0.04,100)

@vis('hvloop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.glow(g.cx,g.cy-250*g.u,560*g.u,YE,0.15)
    t1=eo(cl((lt-0.3)/1.2))
    a,bb=scale_(g,g.cx,g.cy-150*g.u,640,lerp(0,0.22,t1),k0)
    g.text("$1","Anton",110,a[0],a[1]-90*g.u,YE,k0,outline=6); g.text("SALARY","Anton",52,a[0],a[1]-25*g.u,YE,k0,outline=4)
    money_stack(g,bb[0],bb[1]-20*g.u,7,GR,k0,170); g.text("BILLIONS","Anton",60,bb[0],bb[1]+60*g.u,GR,k0)
    s2=(wt('Punishment') or 2.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy+170*g.u,430*g.u,170*g.u,28*g.u,DK,0.95*k2,RD,6,k2); g.text("PUNISHMENT","Anton",72,g.cx-235*g.u,g.cy+282*g.u,RD,k2)
    s3=(wt('publicity') or 3.3)-0.3; k3=ap(lt,s3)
    g.box(g.cx+20*g.u,g.cy+170*g.u,430*g.u,170*g.u,28*g.u,DK,0.95*k3,CY,6,k3); g.text("PUBLICITY","Anton",76,g.cx+235*g.u,g.cy+282*g.u,CY,k3)
    g.text("COMMENT","Anton",70,g.cx,g.cy+430*g.u,GY,ap(lt,(wt('Comment') or 4)-0.3))

# ---------------- Ep19: Fed hikes, gold jumps anyway (10 Dec 2026)
GOLD=(1.0,0.76,0.2); GOLDD=(0.72,0.5,0.1)
def goldbar(g,x,y,sz,a=1.0,rot=0.0,shine=0.0):
    cr=g.cr; s=sz*g.u; g.push(x,y,1.0,rot); cr.new_path()
    cr.move_to(-s*0.5,s*0.22); cr.line_to(s*0.5,s*0.22); cr.line_to(s*0.36,-s*0.22); cr.line_to(-s*0.36,-s*0.22); cr.close_path()
    lg=cairo.LinearGradient(0,-s*0.22,0,s*0.22); lg.add_color_stop_rgba(0,*GOLD,a); lg.add_color_stop_rgba(1,*GOLDD,a)
    cr.set_source(lg); cr.fill_preserve(); cr.set_source_rgba(0.45,0.3,0.05,a); cr.set_line_width(s*0.02); cr.stroke()
    cr.move_to(-s*0.36,-s*0.22); cr.line_to(-s*0.3,-s*0.32); cr.line_to(s*0.3,-s*0.32); cr.line_to(s*0.36,-s*0.22); cr.close_path()
    cr.set_source_rgba(1,0.88,0.5,a); cr.fill()
    if shine>0:
        xx=lerp(-s*0.6,s*0.6,shine); cr.set_source_rgba(1,1,1,0.45*a*(1-abs(shine-0.5)*2))
        cr.move_to(xx-s*0.06,-s*0.32); cr.line_to(xx+s*0.06,-s*0.32); cr.line_to(xx-s*0.04,s*0.22); cr.line_to(xx-s*0.16,s*0.22); cr.close_path(); cr.fill()
    g.text("GOLD","Anton",sz*0.17,0,s*0.07/g.u*g.u,(0.45,0.3,0.05),a)
    g.pop()

GPTS=[(0,3775),(0.18,3792),(0.36,3786),(0.44,3726),(0.52,3740),(0.62,3768),(0.72,3790),(0.84,3815),(1,3832)]
def gchart(g,x0,y0,w,h,p,lo=3700,hi=3850):
    pts=[(x,(hi-v)/(hi-lo)) for x,v in GPTS]
    cr=g.cr; cr.set_line_width(2*g.u); cr.set_source_rgba(*GY,0.25)
    for k in range(4): yy=y0+h*k/3; cr.move_to(x0,yy); cr.line_to(x0+w,yy)
    cr.stroke()
    col=RD if p<0.47 else GOLD
    return downchart(g,x0,y0,w,h,p,col,11,pts)

@vis('gdhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-230*g.u,600*g.u,GOLD,0.22)
    g.text("FED RAISES RATES","Anton",115,g.cx,g.cy-520*g.u,WH,1.0,outline=6)
    s1=(wt('crash') or 1.5)-0.3; s2=(wt('jumped') or 2.6)-0.25
    k2=ap(lt,s2,0.35)
    drop=ap(lt,s1,0.4)*(1-k2)*120; rise=-k2*90+math.sin(lt*5)*6*k2
    goldbar(g,g.cx,g.cy-230*g.u+(drop+rise)*g.u,380,1.0,0.0,(lt*0.6)%1)
    k_=ap(lt,0.1)*(1-ap(lt,s1,0.3))
    g.box(g.cx-330*g.u,g.cy+10*g.u,660*g.u,150*g.u,26*g.u,DK,0.95*k_,CY,5,k_); g.text("RATES  +0.25%","Anton",90,g.cx,g.cy+118*g.u,CY,k_)
    tri(g,g.cx-330*g.u,g.cy-200*g.u,110,RD,False,ap(lt,s1)*(1-k2*0.7))
    tri(g,g.cx+330*g.u,g.cy-260*g.u,110,GR,True,k2)
    stamp(g,"SUPPOSED TO CRASH",g.cx,g.cy+40*g.u,820,RD,ap(lt,s1,0.3)*(1-0.6*k2),-0.04,96)
    stamp(g,"IT JUMPED",g.cx,g.cy+250*g.u,600,GR,k2,0.05,120,BG)
    s3=(wt('Why') or 3.6)-0.2
    g.push(g.cx,g.cy+420*g.u,pulse(lt)); g.text("WHY?","Anton",110,0,40*g.u,YE,ap(lt,s3),outline=6); g.pop()

@vis('gdvote')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("WEDNESDAY · THE FED","Anton",96,g.cx,g.cy-520*g.u,WH,k0)
    icon(g,'bank',g.cx,g.cy-330*g.u,240,CY,k0)
    s1=(wt('quarter') or 1)-0.3; k1=ap(lt,s1)
    g.box(g.cx-420*g.u,g.cy-180*g.u,840*g.u,190*g.u,28*g.u,DK,0.95*k1,CY,6,k1)
    g.text("+0.25%","Anton",150,g.cx,g.cy-35*g.u,CY,k1)
    s2=(wt('Twelve') or 2.5)-0.3; k2=ap(lt,s2)
    n=int(12*eo(cl((lt-s2)/0.9)))
    for i in range(n):
        x=g.cx+(i-5.5)*72*g.u; icon(g,'check',x,g.cy+90*g.u,62,GR,1.0)
    g.text("12 – 0","Anton",110,g.cx,g.cy+230*g.u,GR,k2)
    s3=(wt('emailed') or 4.5)-0.3; k3=ap(lt,s3)
    g.box(g.cx-450*g.u,g.cy+290*g.u,900*g.u,170*g.u,26*g.u,DK,0.95*k3,RD,5,k3)
    g.text("TRUMP EMAIL: \"CUT\"","Anton",80,g.cx,g.cy+400*g.u,RD,k3)

@vis('gdbook')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE TEXTBOOK","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    s1=min(0.3,(wt('rule') or 1)-0.3)
    g.box(g.cx-470*g.u,g.cy-430*g.u,940*g.u,170*g.u,26*g.u,DK,0.95*ap(lt,s1),RD,5,ap(lt,s1))
    g.text("RATES UP = GOLD DOWN","Anton",86,g.cx,g.cy-315*g.u,RD,ap(lt,s1))
    s2=(wt('nothing') or 2.5)-0.3; k2=ap(lt,s2)
    goldbar(g,g.cx-240*g.u,g.cy-60*g.u,300,k0)
    g.text("PAYS $0","Anton",90,g.cx-240*g.u,g.cy+110*g.u,YE,k2)
    s3=(wt('cash') or 4)-0.3; k3=ap(lt,s3)
    money_stack(g,g.cx+240*g.u,g.cy-40*g.u,int(3+5*eo(cl((lt-s3)/0.8))),GR,max(k0*0.3,k3),220)
    g.text("PAYS MORE","Anton",90,g.cx+240*g.u,g.cy+110*g.u,GR,k3)
    s4=(wt('worse') or 5)-0.3
    stamp(g,"GOLD LOOKS WORSE",g.cx,g.cy+320*g.u,800,RD,ap(lt,s4,0.3),-0.04,100)

def chartframe(g,lt,p,label,lab_a=1.0):
    x0=g.cx-430*g.u; y0=g.cy-400*g.u; w=860*g.u; h=420*g.u
    ex,ey=gchart(g,x0,y0,w,h,p)
    cr=g.cr; cr.set_source_rgba(*(RD if p<0.47 else GOLD),1); cr.arc(ex,ey,15*g.u,0,7); cr.fill()
    g.glow(ex,ey,70*g.u,(RD if p<0.47 else GOLD),0.35)
    hx=x0+0.40*w; cr.set_source_rgba(*CY,0.7*lab_a); cr.set_line_width(3*g.u); cr.set_dash([12*g.u,10*g.u]); cr.move_to(hx,y0-20*g.u); cr.line_to(hx,y0+h+10*g.u); cr.stroke(); cr.set_dash([])
    g.text("RATE HIKE","Anton",44,hx,y0-35*g.u,CY,lab_a)
    g.text(label,"Anton",110,g.cx,g.cy-520*g.u,WH,1.0)
    return ex,ey

@vis('gddrop')
def _(g,b,lt,d,wt):
    s0=(wt('worked') or 0.8)
    p=lerp(0.05,0.44,eo(cl((lt-0.2)/max(1.0,(wt('fell') or 3)-0.2))))
    chartframe(g,lt,p,"AT FIRST...",ap(lt,0))
    s1=(wt('fell') or 2.5)-0.3; k1=ap(lt,s1)
    tri(g,g.cx-330*g.u,g.cy+130*g.u,100,RD,False,k1)
    g.push(g.cx+40*g.u,g.cy+170*g.u,pulse(lt) if k1>=1 else 1); g.text("$3,726","Anton",190,0,60*g.u,RD,k1,outline=8); g.pop()
    g.text("PER OUNCE · MINUTES AFTER","Anton",56,g.cx,g.cy+330*g.u,GY,ap(lt,(wt('3,726') or wt('ounce') or s1+0.5)-0.1))
    g.text("IT WORKED","Anton",80,g.cx,g.cy+450*g.u,RD,ap(lt,s0-0.3))

@vis('gdturn')
def _(g,b,lt,d,wt):
    s1=(wt('talking') or 1.5)-0.3; s2=(wt('reversed') or 3)-0.3
    p=lerp(0.44,0.62,eo(cl((lt-s2)/1.2)))
    chartframe(g,lt,p,"THEN...")
    suit(g,g.cx-250*g.u,g.cy+250*g.u,260,CY,ap(lt,0.1))
    k1=ap(lt,s1)
    if k1>0:
        g.box(g.cx-120*g.u,g.cy+80*g.u,520*g.u,150*g.u,40*g.u,WH,0.95*k1)
        for i in range(3):
            yy=g.cy+125*g.u+i*30*g.u; ww=(380-60*i)*g.u*cl((lt-s1-0.1*i)/0.4)
            g.box(g.cx-70*g.u,yy,ww,14*g.u,7*g.u,DK,k1)
    g.text("FED CHAIR KEVIN WARSH","Anton",60,g.cx,g.cy+470*g.u,GY,ap(lt,0.3))
    stamp(g,"REVERSED",g.cx+210*g.u,g.cy+330*g.u,460,GOLD,ap(lt,s2,0.3),0.05,100,BG)

@vis('gdswing')
def _(g,b,lt,d,wt):
    p=lerp(0.62,1.0,eo(cl((lt-0.1)/2.2)))
    chartframe(g,lt,p,"BY THE CLOSE")
    s1=(wt('2') or wt('percent') or 1)-0.3; k1=ap(lt,s1)
    v=lerp(3726,3832,eo(cl((lt-0.1)/2.2)))
    g.text(f"${int(v):,}","Anton",170,g.cx,g.cy+150*g.u,GOLD,k1,outline=8)
    g.text("+2%","Anton",80,g.cx+360*g.u,g.cy+70*g.u,GR,k1)
    s2=(wt('100') or 3.5)-0.3
    stamp(g,"$100+ SWING",g.cx,g.cy+285*g.u,620,GOLD,ap(lt,s2,0.3),-0.04,110,BG)
    s3=(wt('Silver') or 5)-0.3; k3=ap(lt,s3)
    g.box(g.cx-330*g.u,g.cy+390*g.u,660*g.u,110*g.u,24*g.u,DK,0.95*k3,(0.85,0.88,0.95),5,k3)
    g.text("SILVER +4%","Anton",70,g.cx,g.cy+470*g.u,(0.85,0.88,0.95),k3)

@vis('gdwhy')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("SO WHY?","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    s1=min(0.3,(wt('expected') or 1)-0.3); k1=ap(lt,s1)
    g.box(g.cx-450*g.u,g.cy-430*g.u,900*g.u,170*g.u,26*g.u,DK,0.95*k1,GY,5,k1)
    g.text("HIKE = EXPECTED","Anton",90,g.cx,g.cy-315*g.u,GY,k1)
    s2=(wt('priced') or 2)-0.3
    stamp(g,"ALREADY PRICED IN",g.cx,g.cy-140*g.u,800,CY,ap(lt,s2,0.3),0.03,92,BG)
    s3=(wt('surprise') or 3.5)-0.3; k3=ap(lt,s3)
    g.text("THE SURPRISE:","Anton",80,g.cx,g.cy+50*g.u,YE,k3)
    s4=(wt('yields') or 4.5)-0.3; k4=ap(lt,s4)
    x0=g.cx-300*g.u; y0=g.cy+110*g.u
    downchart(g,x0,y0,600*g.u,200*g.u,eo(cl((lt-s4)/1.0)),RD,10,[(0,0.1),(0.3,0.25),(0.5,0.2),(0.75,0.6),(1,0.85)])
    g.text("BOND YIELDS FELL","Anton",80,g.cx,g.cy+400*g.u,RD,k4)

@vis('gdsafe')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("PLUS...","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    icon(g,'globe',g.cx,g.cy-270*g.u,330,CY,k0)
    s1=(wt('Middle') or 0.8)-0.3; k1=ap(lt,s1)
    for i in range(3):
        r=(120+((lt*120+i*80)%240))*g.u; g.cr.set_source_rgba(*RD,0.6*k1*(1-((lt*120+i*80)%240)/240)); g.cr.set_line_width(5*g.u)
        g.cr.arc(g.cx+60*g.u,g.cy-300*g.u,r*0.4,0,7); g.cr.stroke()
    g.text("MIDDLE EAST TENSION","Anton",84,g.cx,g.cy-30*g.u,RD,k1)
    s2=(wt('buyers') or 2.5)-0.3; k2=ap(lt,s2)
    for i in range(5):
        x=g.cx-460*g.u+lerp(0,1,eo(cl((lt-s2-0.1*i)/1.2)))*(260+i*20)*g.u
        icon(g,'person',x,g.cy+250*g.u,110,WH,k2)
    goldbar(g,g.cx+300*g.u,g.cy+250*g.u,300,k2,0.0,(lt*0.7)%1)
    g.text("SAFE HAVEN","Anton",80,g.cx+300*g.u,g.cy+440*g.u,GOLD,ap(lt,s2+0.5))

@vis('gdloop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("BUT TODAY IN ASIA...","Anton",100,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('3,800') or wt('below') or 1.5)-0.3; k1=ap(lt,s1)
    goldbar(g,g.cx,g.cy-300*g.u+30*k1*g.u,330,1.0,0.0,(lt*0.6)%1)
    g.box(g.cx-450*g.u,g.cy-110*g.u,900*g.u,170*g.u,26*g.u,DK,0.95*k1,RD,5,k1)
    g.text("BACK BELOW $3,800","Anton",88,g.cx,g.cy+5*g.u,RD,k1)
    s2=(wt('buy') or 3)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy+130*g.u,430*g.u,170*g.u,28*g.u,DK,0.95*k2,GOLD,6,k2); g.text("BUY THE NEWS","Anton",62,g.cx-235*g.u,g.cy+240*g.u,GOLD,k2)
    s3=(wt('wait') or 3.8)-0.3; k3=ap(lt,s3)
    g.box(g.cx+20*g.u,g.cy+130*g.u,430*g.u,170*g.u,28*g.u,DK,0.95*k3,CY,6,k3); g.text("WAIT","Anton",80,g.cx+235*g.u,g.cy+250*g.u,CY,k3)
    g.text("COMMENT","Anton",70,g.cx,g.cy+420*g.u,GY,ap(lt,(wt('Comment') or 4.5)-0.3))

# ---------------- Ep20: AI-linked attacks on state unemployment systems, claims for the dead (11 Dec 2026)
def tomb(g,x,y,sz,col=GY,a=1.0,txt="RIP"):
    cr=g.cr; s=sz*g.u; cr.new_path()
    cr.move_to(x-s*0.38,y+s*0.5); cr.line_to(x-s*0.38,y-s*0.12); cr.arc(x,y-s*0.12,s*0.38,math.pi,2*math.pi); cr.line_to(x+s*0.38,y+s*0.5); cr.close_path()
    cr.set_source_rgba(*DK,0.95*a); cr.fill_preserve(); cr.set_source_rgba(*col,a); cr.set_line_width(s*0.035); cr.stroke()
    g.text(txt,"Anton",sz*0.26,x,y+s*0.05,col,a)
    g.box(x-s*0.5,y+s*0.48,s,s*0.06,s*0.02,col,0.6*a)
def form(g,x,y,w,h,rows,a=1.0,col=CY,title="CLAIM FORM",hl=-1,hk=0.0):
    g.box(x-w/2,y-h/2,w,h,22*g.u,DK,0.96*a,col,5,a)
    g.box(x-w/2,y-h/2,w,90*g.u,22*g.u,col,0.95*a); g.text(title,"Anton",56,x,y-h/2+68*g.u,BG,a)
    rh=(h-130*g.u)/max(1,len(rows))
    for i,(lab,val) in enumerate(rows):
        yy=y-h/2+120*g.u+i*rh
        g.text(lab,"Anton",40,x-w/2+40*g.u,yy+46*g.u,GY,a,'l')
        fc=RD if i==hl else WH
        g.box(x-w/2+300*g.u,yy+4*g.u,w-340*g.u,62*g.u,12*g.u,BG2,0.95*a,fc if i==hl else GY,3,a*(1 if i==hl else 0.5))
        g.text(val,"DejaVu Sans Mono",36,x-w/2+320*g.u,yy+48*g.u,fc,a,'l')

@vis('uhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-200*g.u,600*g.u,RD,0.18)
    g.text("UNEMPLOYMENT CLAIMS","Anton",96,g.cx,g.cy-520*g.u,WH,1.0,outline=6)
    form(g,g.cx-170*g.u,g.cy-170*g.u,560*g.u,420*g.u,[("NAME","J. DOE"),("STATUS","DECEASED"),("PAY TO","*******")],1.0,CY,"CLAIM FORM",1,1)
    tomb(g,g.cx+300*g.u,g.cy-60*g.u+8*math.sin(lt*3)*g.u,300,GY,1.0)
    s1=0.0
    stamp(g,"FILED BY THE DEAD?",g.cx,g.cy+230*g.u,880,RD,ap(lt,s1,0.3),-0.05,96)
    s2=(wt('17') or 2.5)-0.3; k2=ap(lt,s2)
    g.push(g.cx,g.cy+400*g.u,pulse(lt) if k2>=1 else 1); g.text("17 STATES","Anton",110,0,40*g.u,YE,k2,outline=6); g.pop()

ST=[str(i+1) for i in range(17)]
@vis('umap')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("AI-LINKED ATTACKS","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    p=cl((lt-0.2)/2.6); s2=(wt('seven') or 5)-0.3; k2=ap(lt,s2)
    for i,n in enumerate(ST):
        r,c=divmod(i,5); x=g.cx+(c-2)*190*g.u; y=g.cy-340*g.u+r*130*g.u
        on=cl(p*17-i); col=mix(GY,RD,on)
        g.box(x-80*g.u,y-50*g.u,160*g.u,100*g.u,18*g.u,DK,0.95,col,4,0.5+0.5*on)
        off=k2>0 and i in (0,3,5,8,10,13,16)
        if off: g.box(x-80*g.u,y-50*g.u,160*g.u,100*g.u,18*g.u,YE,0.95*k2)
        g.text("OFF" if off and k2>0.5 else n,"Anton",54,x,y+20*g.u,BG if off and k2>0.5 else col,0.6+0.4*on)
    cnt=int(round(17*eo(p)))
    g.text(f"{cnt} STATES","Anton",100,g.cx,g.cy+250*g.u,RD,ap(lt,0.3),outline=6)
    g.box(g.cx-430*g.u,g.cy+300*g.u,860*g.u,150*g.u,26*g.u,DK,0.95*k2,YE,5,k2)
    g.text("7+ SITES OFFLINE","Anton",86,g.cx,g.cy+405*g.u,YE,k2)

@vis('udead')
def _(g,b,lt,d,wt):
    cr=g.cr; k0=ap(lt,0); g.text("STRANGE THING #1","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    x0=g.cx-400*g.u; y0=g.cy-430*g.u; w=800*g.u; h=330*g.u
    g.box(x0-30*g.u,y0-30*g.u,w+60*g.u,h+60*g.u,24*g.u,DK,0.8*k0,GY,3,0.4*k0)
    pts=[(0,0.85),(0.15,0.82),(0.3,0.86),(0.45,0.8),(0.6,0.84),(0.7,0.78),(0.8,0.3),(0.9,0.12),(1,0.05)]
    s1=(wt('spike') or 1.5)-0.6
    ex,ey=downchart(g,x0,y0,w,h,lerp(0.6,1,eo(cl((lt-s1)/0.9))) if lt>s1 else 0.6*eo(cl(lt/0.6)),RD,10,pts)
    cr.set_source_rgba(*RD,1); cr.arc(ex,ey,14*g.u,0,7); cr.fill()
    g.text("CLAIMS","Anton",44,x0,y0+h+20*g.u,GY,k0,'l')
    s2=(wt('died') or 4)-0.35; k2=ap(lt,s2)
    tomb(g,g.cx-250*g.u,g.cy+250*g.u-60*(1-k2)*g.u,250,GY,k2)
    g.text("FILED FOR","Anton",70,g.cx+170*g.u,g.cy+200*g.u,WH,k2); g.text("THE DEAD","Anton",110,g.cx+170*g.u,g.cy+320*g.u,RD,k2,outline=6)

def mailbox(g,x,y,sz,a=1.0,n=0):
    cr=g.cr; s=sz*g.u
    g.box(x-s*0.06,y,s*0.12,s*0.6,s*0.02,GY,a)
    g.box(x-s*0.4,y-s*0.35,s*0.8,s*0.4,s*0.18,CY,a)
    for i in range(n):
        g.push(x-s*0.2+i*s*0.07,y-s*0.42-i*s*0.03,1,-0.3+0.15*i); g.box(-s*0.18,-s*0.1,s*0.36,s*0.2,s*0.02,WH,a); g.pop()
@vis('uwhy')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("WHY THE DEAD?","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('checks') or 1.5)-0.3; k1=ap(lt,s1)
    n=int(cl((lt-0.2)/2.0)*7)
    mailbox(g,g.cx-220*g.u,g.cy-220*g.u,340,k0,n)
    tomb(g,g.cx+240*g.u,g.cy-170*g.u,260,GY,k0)
    g.box(g.cx-450*g.u,g.cy+60*g.u,900*g.u,160*g.u,26*g.u,DK,0.95*k1,CY,5,k1); g.text("NEVER CHECKS MAIL","Anton",80,g.cx,g.cy+170*g.u,CY,k1)
    s2=(wt('complains') or 3)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy+260*g.u,900*g.u,160*g.u,26*g.u,DK,0.95*k2,RD,5,k2); g.text("NEVER COMPLAINS","Anton",80,g.cx,g.cy+370*g.u,RD,k2)

@vis('uswap')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("STRANGE THING #2","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('changed') or 3)-0.4; k1=ap(lt,s1,0.25)
    em="you@mail.com" if lt<s1 else gib(3,lt,12) if lt<s1+0.5 else "x7@temp.io"
    bk="**** 4821" if lt<s1 else gib(9,lt,9) if lt<s1+0.5 else "**** 0666"
    form(g,g.cx,g.cy-250*g.u,880*g.u,360*g.u,[("NAME","REAL CLAIMANT"),("EMAIL",em),("BANK",bk)],k0,CY,"YOUR ACCOUNT",2 if k1>0 else -1)
    s2=(wt('lands') or wt('payment') or 5)-0.3; p=eo(cl((lt-s2)/1.0))
    kp=ap(lt,0.3); ks=ap(lt,s1)
    icon(g,'person',g.cx-330*g.u,g.cy+250*g.u,170,CY,kp)
    g.text("YOU","Anton",56,g.cx-330*g.u,g.cy+390*g.u,CY,kp)
    icon(g,'person',g.cx+330*g.u,g.cy+250*g.u,170,RD,ks)
    g.text("SCAMMER","Anton",56,g.cx+330*g.u,g.cy+390*g.u,RD,ks)
    if lt>s2-0.4: money_stack(g,lerp(g.cx-330*g.u,g.cx+200*g.u,p),g.cy+150*g.u-math.sin(p*math.pi)*90*g.u,4,GR,1.0,120)
    stamp(g,"REDIRECTED",g.cx,g.cy+70*g.u,560,RD,ap(lt,s2+0.9,0.3),-0.05,80)

@vis('uai')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("WHY AI?","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    robot(g,g.cx-300*g.u,g.cy-210*g.u,320,CY,k0,lt,1.0)
    n=int(lt*7)
    for i in range(min(n,9)):
        g.push(g.cx+200*g.u+((i*37)%5-2)*14*g.u,g.cy-110*g.u-i*26*g.u,1,(((i*53)%7)-3)*0.04)
        g.box(-140*g.u,-90*g.u,280*g.u,180*g.u,14*g.u,DK,0.97,WH,3,0.8); g.box(-140*g.u,-90*g.u,280*g.u,40*g.u,14*g.u,CY,0.9)
        for j in range(3): g.box(-110*g.u,-25*g.u+j*38*g.u,200*g.u,14*g.u,7*g.u,GY,0.8)
        g.pop()
    s1=(wt('nonstop') or 1.5)-0.3
    g.text("FORMS · NONSTOP","Anton",80,g.cx,g.cy+70*g.u,YE,ap(lt,s1),outline=6)
    s2=(wt('block') or 5)-0.4; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy+140*g.u,900*g.u,290*g.u,28*g.u,DK,0.95*k2,RD,6,k2)
    g.text("\"BLOCK AI AGENTS\"","Anton",96,g.cx,g.cy+270*g.u,RD,k2)
    g.text("- FRAUD EXPERT, LEXISNEXIS RISK","Anton",44,g.cx,g.cy+370*g.u,GY,k2)

@vis('ucovid')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.glow(g.cx,g.cy-200*g.u,560*g.u,GR,0.15)
    g.text("THE PRIZE","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    s0=(wt('COVID') or 1.2)-0.3; k0b=ap(lt,s0)
    g.text("COVID-ERA UNEMPLOYMENT FRAUD","Anton",58,g.cx,g.cy-400*g.u,GY,k0b)
    for i in range(6): money_stack(g,g.cx+(i-2.5)*160*g.u,g.cy-210*g.u-(i%2)*30*g.u,5+i%3,GR,k0b,130)
    s2=(wt('135') or 3.5)-0.5; p2=eo(cl((lt-s2)/1.0))
    g.text("UP TO","Anton",80,g.cx,g.cy-90*g.u,WH,ap(lt,s2-0.3))
    g.push(g.cx,g.cy+60*g.u,pulse(lt) if p2>=1 else 1); g.text(f"${int(135*p2)}B","Anton",210,0,80*g.u,RD,ap(lt,s2),outline=8); g.pop()
    g.text("GAO ESTIMATE: $100B-$135B","Anton",58,g.cx,g.cy+210*g.u,GY,ap(lt,s2+0.4))
    stamp(g,"STOLEN",g.cx,g.cy+360*g.u,460,RD,ap(lt,s2+0.7,0.3),-0.05,100)

@vis('uprobe')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("NOW","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    doc(g,g.cx,g.cy-170*g.u,460,WH,k0,"LABOR DEPT",0.03*math.sin(lt*1.5),6)
    s1=(wt('criminal') or 1.5)-0.3
    stamp(g,"CRIMINAL",g.cx,g.cy+20*g.u,620,RD,ap(lt,s1,0.3),-0.07,130)
    g.text("INVESTIGATION OPEN","Anton",88,g.cx,g.cy+230*g.u,YE,ap(lt,s1+0.4),outline=6)
    g.text("INSPECTOR GENERAL","Anton",56,g.cx,g.cy+330*g.u,GY,ap(lt,s1+0.6))

@vis('uloop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("YOUR MOVE","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    form(g,g.cx,g.cy-250*g.u,860*g.u,300*g.u,[("EMAIL","you@mail.com"),("BANK","**** 4821")],k0,GR,"CHECK TODAY",1 if int(lt*2)%2 else -1)
    s2=(wt('catch') or 3)-0.3; k2=ap(lt,s2)
    g.text("WOULD YOUR STATE CATCH IT?","Anton",66,g.cx,g.cy+20*g.u,WH,k2,outline=5)
    g.box(g.cx-450*g.u,g.cy+80*g.u,430*g.u,170*g.u,28*g.u,DK,0.95*k2,GR,6,k2); g.text("YES","Anton",90,g.cx-235*g.u,g.cy+200*g.u,GR,k2)
    g.box(g.cx+20*g.u,g.cy+80*g.u,430*g.u,170*g.u,28*g.u,DK,0.95*k2,RD,6,k2); g.text("NO","Anton",90,g.cx+235*g.u,g.cy+200*g.u,RD,k2)
    g.text("COMMENT","Anton",70,g.cx,g.cy+360*g.u,GY,ap(lt,(wt('Comment') or 4.5)-0.3))

# ---------------- Ep21: Nscale pauses Anthropic data center; Dow -1,586 (11 Dec 2026)
def dcenter(g,x,y,sz,a=1.0,t=0.0,on=1.0,col=CY):
    """long data-center hall with server racks; on=1 lights blinking, 0 = dark"""
    cr=g.cr; s=sz*g.u; w=s*1.6; h=s*0.7
    g.box(x-w/2,y-h/2,w,h,s*0.04,DK,0.96*a,col,4,a)
    g.box(x-w/2-s*0.04,y-h/2-s*0.08,w+s*0.08,s*0.1,s*0.03,col,0.85*a)
    for c in range(7):
        rx=x-w/2+s*0.1+c*(w-s*0.2)/7; rw=(w-s*0.2)/7-s*0.04
        g.box(rx,y-h/2+s*0.12,rw,h-s*0.2,s*0.015,BG2,0.95*a,GY,2,0.5*a)
        for r in range(6):
            ly=y-h/2+s*0.18+r*(h-s*0.3)/6
            blink=0.5+0.5*math.sin(t*6+c*1.7+r*2.3)
            lc=mix(GY,GR if (c+r)%3 else CY,on)
            cr.set_source_rgba(*lc,a*(0.25+0.75*blink*on+0.15*(1-on))); cr.rectangle(rx+rw*0.15,ly,rw*0.5,s*0.025); cr.fill()
def crane(g,x,y,sz,a=1.0,sw=0.0,col=YE):
    cr=g.cr; s=sz*g.u; cr.set_source_rgba(*col,a); cr.set_line_width(s*0.03)
    cr.move_to(x,y); cr.line_to(x,y-s); cr.stroke()
    for i in range(8):
        yy=y-i*s/8; cr.move_to(x-s*0.04,yy); cr.line_to(x+s*0.04,yy-s/8); cr.stroke()
    cr.move_to(x-s*0.55,y-s); cr.line_to(x+s*0.4,y-s); cr.stroke()
    hx=x-s*0.4; hl=s*0.35+s*0.05*math.sin(sw)
    cr.set_line_width(s*0.012); cr.move_to(hx,y-s); cr.line_to(hx+s*0.05*math.sin(sw),y-s+hl); cr.stroke()
    g.box(hx+s*0.05*math.sin(sw)-s*0.06,y-s+hl,s*0.12,s*0.08,s*0.01,col,a)
def bigmoney(g,txt,x,y,size,col,k,pl=None,lt=0.0):
    g.push(x,y,(pulse(lt) if (pl and k>=1) else 1)); g.text(txt,"Anton",size,0,size*0.37*g.u,col,k,outline=7); g.pop()

@vis('nshook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-250*g.u,600*g.u,RD,0.18)
    g.text("$45 BILLION AI BUILD","Anton",100,g.cx,g.cy-520*g.u,WH,1.0,outline=6)
    s4=(wt('stopped') or 6)-0.3; k4=ap(lt,s4,0.3)
    on=1-cl((lt-s4)/0.4)
    dcenter(g,g.cx-80*g.u,g.cy-210*g.u,430,1.0,lt,on)
    crane(g,g.cx+330*g.u,g.cy-30*g.u,420,1.0,0 if k4>0 else lt*2)
    s1=min(0.4,(wt('7') or wt('dollars') or 1.2)-0.3); k1=ap(lt,s1)
    g.box(g.cx-450*g.u,g.cy+40*g.u,900*g.u,170*g.u,26*g.u,DK,0.95*k1,RD,5,k1)
    g.text("LOST $7 FOR EVERY $1","Anton",84,g.cx,g.cy+155*g.u,RD,k1)
    stamp(g,"STOPPED",g.cx,g.cy+340*g.u,560,RD,k4,-0.05,120)

@vis('nssite')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("NSCALE","Anton",140,g.cx,g.cy-520*g.u,WH,k0,outline=6)
    s1=(wt('Nvidia') or 0.8)-0.3; k1=ap(lt,s1)
    g.text("BACKED BY NVIDIA","Anton",60,g.cx,g.cy-420*g.u,GR,k1)
    s2=(wt('West') or 1.8)-0.3; k2=ap(lt,s2)
    dcenter(g,g.cx,g.cy-210*g.u,380,ap(lt,0.2),lt,1)
    g.text("WEST VIRGINIA","Anton",56,g.cx,g.cy-30*g.u,GY,k2)
    s3=(wt('8') or wt('gigawatts') or 3)-0.3; k3=ap(lt,s3)
    bigmoney(g,"8 GIGAWATTS",g.cx,g.cy+90*g.u,120,YE,k3,1,lt)
    s4=(wt('eight') or 5)-0.3
    for i in range(8):
        ki=ap(lt,s4+0.12*i,0.3); x=g.cx+(i-3.5)*110*g.u; y=g.cy+330*g.u
        cr=g.cr; cr.new_path(); cr.move_to(x-40*g.u,y+70*g.u); cr.curve_to(x-25*g.u,y,x-25*g.u,y-40*g.u,x-35*g.u,y-80*g.u)
        cr.line_to(x+35*g.u,y-80*g.u); cr.curve_to(x+25*g.u,y-40*g.u,x+25*g.u,y,x+40*g.u,y+70*g.u); cr.close_path()
        cr.set_source_rgba(*GY,ki); cr.fill()
        g.glow(x,y-110*g.u+(-(lt*30)%40)*g.u,40*g.u,WH,0.25*ki)
    g.text("LIKE 8 NUCLEAR REACTORS","Anton",54,g.cx,g.cy+460*g.u,WH,ap(lt,s4+0.8))

@vis('nsdeal')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE CUSTOMER","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('Anthropic') or 0.8)-0.3; k1=ap(lt,s1)
    g.box(g.cx-380*g.u,g.cy-420*g.u,760*g.u,200*g.u,30*g.u,DK,0.95*k1,CY,6,k1)
    g.text("ANTHROPIC","Anton",110,g.cx,g.cy-280*g.u,CY,k1)
    s2=(wt('45') or 2.5)-0.4; p=eo(cl((lt-s2)/1.0))
    g.text("UP TO","Anton",70,g.cx,g.cy-110*g.u,WH,ap(lt,s2-0.2))
    bigmoney(g,f"${int(45*p)} BILLION",g.cx,g.cy+30*g.u,150,GR,ap(lt,s2),1,lt)
    for i in range(6): money_stack(g,g.cx+(i-2.5)*150*g.u,g.cy+290*g.u-(i%2)*25*g.u,4+i%3,GR,ap(lt,s2+0.2+0.08*i),120)

@vis('nsloss')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("6 MONTHS","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('141') or wt('made') or 1.2)-0.3; k1=ap(lt,s1)
    s2=(wt('lost') or 3)-0.3; k2=ap(lt,s2)
    base=g.cy+250*g.u; maxh=560*g.u
    # revenue bar
    h1=maxh*0.138*eo(cl((lt-s1)/0.6)); g.box(g.cx-330*g.u,base-h1,240*g.u,h1,14*g.u,GR,0.95*k1)
    g.text("$141M","Anton",80,g.cx-210*g.u,base-h1-25*g.u,GR,k1); g.text("MADE","Anton",60,g.cx-210*g.u,base+80*g.u,GR,k1)
    h2=maxh*eo(cl((lt-s2)/0.9)); g.box(g.cx+90*g.u,base-h2,240*g.u,h2,14*g.u,RD,0.95*k2)
    g.text("$1.02B","Anton",80,g.cx+210*g.u,base-h2-25*g.u,RD,k2); g.text("LOST","Anton",60,g.cx+210*g.u,base+80*g.u,RD,k2)
    g.text("7X","Anton",110,g.cx,g.cy+420*g.u,YE,ap(lt,s2+0.9),outline=6)

@vis('nsdebt')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("HOW DO YOU BUILD?","Anton",104,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('borrowed') or 1.5)-0.3; k1=ap(lt,s1)
    icon(g,'bank',g.cx-300*g.u,g.cy-250*g.u,260,GY,k1)
    p=eo(cl((lt-s1)/1.2))%1 if lt<s1+1.2 else 1
    for i in range(3):
        q=cl(p*1.3-i*0.15); money_stack(g,lerp(g.cx-300*g.u,g.cx+280*g.u,q),g.cy-260*g.u-math.sin(q*math.pi)*80*g.u,3,GR,k1*(q>0),110)
    dcenter(g,g.cx+300*g.u,g.cy-230*g.u,190,k1,lt,1)
    g.text("BORROWED","Anton",90,g.cx,g.cy-40*g.u,YE,k1)
    s2=(wt('8') or wt('owed') or 3.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy+60*g.u,900*g.u,300*g.u,28*g.u,DK,0.95*k2,RD,6,k2)
    g.text("DEBT","Anton",70,g.cx,g.cy+150*g.u,GY,k2)
    bigmoney(g,"$8 BILLION+",g.cx,g.cy+260*g.u,130,RD,k2,1,lt)

@vis('nspause')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THIS WEEK","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('raised') or 0.9)-0.3; k1=ap(lt,s1)
    g.box(g.cx-420*g.u,g.cy-430*g.u,840*g.u,150*g.u,26*g.u,DK,0.95*k1,YE,5,k1)
    g.text("FED RAISES RATES","Anton",84,g.cx,g.cy-325*g.u,YE,k1)
    tri(g,g.cx+360*g.u,g.cy-360*g.u,70,YE,True,k1)
    s2=(wt('time') or 3)-0.3; k2=ap(lt,s2)
    g.text("\"TAKING MORE TIME\"","Anton",76,g.cx,g.cy-170*g.u,WH,k2)
    g.text("- NSCALE","Anton",44,g.cx,g.cy-110*g.u,GY,k2)
    s3=(wt('Paused') or 5)-0.3; k3=ap(lt,s3,0.3)
    dcenter(g,g.cx-80*g.u,g.cy+130*g.u,330,1.0,lt,1-k3)
    crane(g,g.cx+330*g.u,g.cy+310*g.u,330,1.0,0 if k3>0 else lt*2)
    stamp(g,"PAUSED",g.cx,g.cy+400*g.u,520,RD,k3,-0.05,120)

@vis('nsdow')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("SAME DAY","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    x0=g.cx-400*g.u; y0=g.cy-420*g.u
    s1=(wt('1,586') or wt('fell') or 1)-0.6
    downchart(g,x0,y0,800*g.u,300*g.u,eo(cl((lt-s1)/1.2)),RD,10,[(0,0.05),(0.2,0.12),(0.35,0.1),(0.5,0.4),(0.65,0.35),(0.8,0.75),(1,0.95)])
    k1=ap(lt,s1+0.4)
    bigmoney(g,"DOW -1,586",g.cx,g.cy-10*g.u,140,RD,k1,1,lt)
    s2=(wt('95') or 3)-0.3
    n=int(cl((lt-s2)/1.2)*95)
    for i in range(100):
        r,c=divmod(i,20); x=g.cx+(c-9.5)*42*g.u; y=g.cy+130*g.u+r*42*g.u
        col=RD if i<n else GY
        g.box(x-17*g.u,y-17*g.u,34*g.u,34*g.u,6*g.u,col,(0.9 if i<n else 0.35)*ap(lt,s2-0.3))
    g.text(f"{n}% OF S&P 500 RED","Anton",70,g.cx,g.cy+420*g.u,WH,ap(lt,s2))

@vis('nslesson')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE LESSON","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    s1=min(0.3,(wt('promise') or 1.2)-0.3); k1=ap(lt,s1)
    doc(g,g.cx-240*g.u,g.cy-170*g.u,300,WH,k1,"DEAL",-0.05,5)
    g.text("$45B PROMISE","Anton",64,g.cx-240*g.u,g.cy+70*g.u,CY,k1)
    s2=(wt('bank') or 3)-0.3; k2=ap(lt,s2)
    icon(g,'vault',g.cx+240*g.u,g.cy-170*g.u,260,GY,k2)
    g.text("$45B CASH","Anton",64,g.cx+240*g.u,g.cy+70*g.u,GY,k2)
    g.text("≠","DejaVu Sans",140,g.cx,g.cy-130*g.u,YE,ap(lt,s1+0.5))
    stamp(g,"NOT THE SAME",g.cx,g.cy+280*g.u,700,RD,ap(lt,s2+0.4,0.3),-0.04,110)

@vis('nsloop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("WHAT NEXT?","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    dcenter(g,g.cx,g.cy-260*g.u,330,k0,lt,0.5+0.5*(int(lt*2)%2))
    s1=(wt('early') or 1.5)-0.3
    g.text("FUNDING HOPE: EARLY 2027","Anton",64,g.cx,g.cy-50*g.u,YE,ap(lt,s1))
    s2=(wt('Restart') or 2.5)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy+20*g.u,430*g.u,170*g.u,28*g.u,DK,0.95*k2,GR,6,k2); g.text("RESTART","Anton",78,g.cx-235*g.u,g.cy+135*g.u,GR,k2)
    s3=(wt('crack') or 3.3)-0.3; k3=ap(lt,s3)
    g.box(g.cx+20*g.u,g.cy+20*g.u,430*g.u,170*g.u,28*g.u,DK,0.95*k3,RD,6,k3); g.text("FIRST CRACK","Anton",70,g.cx+235*g.u,g.cy+135*g.u,RD,k3)
    g.text("COMMENT","Anton",70,g.cx,g.cy+320*g.u,GY,ap(lt,(wt('Comment') or 4.5)-0.3))

# ---------------- Ep22: passport leaks — six countries' border systems (Zveare, Black Hat Europe 10 Dec) + Changi 1.7M (12 Dec 2026)
NAVY=(0.10,0.16,0.36)
def passport(g,x,y,sz,a=1.0,rot=0.0,col=NAVY,name=None,open_=0.0):
    s=sz*g.u; g.push(x,y,1.0,rot)
    g.box(-s*0.36,-s*0.5,s*0.72,s,s*0.05,col,a,YE,3,0.8*a)
    g.text("PASSPORT","Anton",sz*0.11,0,-s*0.3,YE,a)
    icon(g,'globe',0,s*0.02,sz*0.38,YE,a)
    g.box(-s*0.12,s*0.3,s*0.24,s*0.08,s*0.02,YE,0.6*a)
    if name: g.text(name,"Anton",sz*0.08,0,s*0.47-s*0.03,WH,a*0.9)
    g.pop()
def datapage(g,x,y,w,h,a=1.0,name="GATES, WILLIAM",blur=1.0,t=0.0):
    g.box(x-w/2,y-h/2,w,h,20*g.u,(0.93,0.95,0.98),0.97*a,CY,4,a)
    g.box(x-w/2+30*g.u,y-h/2+40*g.u,w*0.26,h*0.62,12*g.u,GY,0.55*a)
    icon(g,'person',x-w/2+30*g.u+w*0.13,y-h/2+40*g.u+h*0.34,w*0.2,(0.45,0.5,0.6),a)
    tx=x-w/2+w*0.34
    g.text("NAME","Anton",30,tx,y-h/2+70*g.u,(0.4,0.45,0.55),a,'l')
    g.text(name,"Anton",50,tx,y-h/2+125*g.u,BG,a,'l')
    for i in range(3):
        yy=y-h/2+170*g.u+i*62*g.u
        g.text(("NO.","BORN","EXPIRES")[i],"Anton",28,tx,yy+22*g.u,(0.4,0.45,0.55),a,'l')
        g.box(tx+130*g.u,yy,w*0.36,32*g.u,10*g.u,BG,0.8*a*blur)
    cr=g.cr
    for i in range(2):
        yy=y+h/2-80*g.u+i*38*g.u
        g.font("DejaVu Sans Mono",26); cr.set_source_rgba(*BG,0.75*a); cr.move_to(x-w/2+30*g.u,yy); cr.show_text(("P<USA" if i==0 else "")+"<"*28); cr.new_path()

@vis('pphook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-200*g.u,620*g.u,RD,0.18)
    g.text("PASSPORTS LEAKED","Anton",110,g.cx,g.cy-520*g.u,WH,1.0,outline=6)
    datapage(g,g.cx,g.cy-250*g.u,860*g.u,400*g.u,1.0,"GATES, WILLIAM")
    stamp(g,"LEAKED",g.cx+220*g.u,g.cy-120*g.u,420,RD,1.0,-0.12,110)
    k2=1.0
    g.push(g.cx,g.cy+95*g.u,pulse(lt) if lt>(wt('Altman') or 2.2)-0.3 else 1)
    g.box(-430*g.u,-65*g.u,860*g.u,130*g.u,24*g.u,DK,0.95*k2,YE,5,k2)
    g.text("+ SAM ALTMAN & MORE","Anton",72,0,27*g.u,YE,k2); g.pop()
    s3=(wt('American') or 4)-0.35; k3=1.0 if lt<0.05 else max(0.0,ap(lt,s3)) if lt>s3 else 0.35
    g.box(g.cx-430*g.u,g.cy+200*g.u,860*g.u,150*g.u,24*g.u,DK,0.95*k3,CY,5,k3)
    g.text("US SYSTEMS: NOT HACKED","Anton",72,g.cx,g.cy+300*g.u,CY,k3)

CTRY=["NIGERIA","GHANA","ETHIOPIA","ZAMBIA","SRI LANKA","FIJI"]
@vis('ppsix')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("1 RESEARCHER","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    laptop(g,g.cx,g.cy-330*g.u,300,CY,k0)
    g.text(gib(5,lt,10),"DejaVu Sans Mono",34,g.cx,g.cy-345*g.u,GR,k0)
    s1=(wt('six') or 1.8)-0.3
    g.text("6 COUNTRIES' BORDER SYSTEMS","Anton",62,g.cx,g.cy-140*g.u,YE,ap(lt,s1))
    for i,c in enumerate(CTRY):
        st=s1+0.1+0.3*i; k=ap(lt,st,0.3)
        r,cc=divmod(i,2); x=g.cx+(cc-0.5)*440*g.u; y=g.cy-40*g.u+r*150*g.u
        g.push(x,y+60*g.u,lerp(1.3,1,k)); g.box(-200*g.u,-55*g.u,400*g.u,110*g.u,20*g.u,DK,0.95*k,RD,5,k)
        padlock(g,-140*g.u,8*g.u,60,open_=k,col=RD,a=k); g.text(c,"Anton",58,30*g.u,22*g.u,WH,k); g.pop()

@vis('ppwhy')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("WHY WAS IT THERE?","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    passport(g,g.cx,g.cy-250*g.u,360,k0,-0.06)
    s1=(wt('copy') or 2.0)-0.3; p=eo(cl((lt-s1)/1.2))
    for i,lab in enumerate(("VISA FORM","ARRIVAL RECORD","BORDER DATABASE")):
        k=ap(lt,s1+0.3*i,0.35); x=g.cx+(i-1)*330*g.u; y=g.cy+60*g.u+70*(1-k)*g.u
        doc(g,x,y,240,CY if i<2 else YE,k,"COPY",(i-1)*0.06,4)
        g.text(lab,"Anton",40,x,y+160*g.u,WH,k)
    s2=(wt('visit') or wt('every') or 3.5)-0.3
    g.text("EVERY TRIP = A COPY","Anton",80,g.cx,g.cy+400*g.u,YE,ap(lt,s2),outline=6)

@vis('ppsearch')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("ZAMBIA","Anton",130,g.cx,g.cy-520*g.u,WH,k0,outline=6)
    g.box(g.cx-430*g.u,g.cy-420*g.u,860*g.u,130*g.u,65*g.u,DK,0.95*k0,CY,5,k0)
    s1=(wt('name') or 1.4)-0.4; nm="JOHN"; n=int(cl((lt-s1)/0.6)*len(nm))
    g.text(nm[:n]+("|" if int(lt*3)%2 else ""),"DejaVu Sans Mono",58,g.cx-370*g.u,g.cy-335*g.u,WH,k0,'l')
    g.text("SEARCH","Anton",44,g.cx+360*g.u,g.cy-338*g.u,CY,k0,'r')
    g.text("NO LOGIN. NO PASSWORD.","Anton",60,g.cx,g.cy-200*g.u,RD,ap(lt,0.5))
    s2=(wt('passport') or 3)-0.4
    for i in range(3):
        k=ap(lt,s2+0.25*i,0.35); y=g.cy-110*g.u+i*170*g.u
        g.box(g.cx-430*g.u,y,860*g.u,145*g.u,20*g.u,DK,0.95*k,GY,3,0.6*k)
        g.box(g.cx-410*g.u,y+18*g.u,90*g.u,110*g.u,10*g.u,GY,0.6*k); icon(g,'person',g.cx-365*g.u,y+78*g.u,70,DK,k)
        g.text(["JOHN M****","JOHN K****","JOHN B****"][i],"Anton",50,g.cx-290*g.u,y+65*g.u,WH,k,'l')
        g.text("PASSPORT NO. ********","DejaVu Sans Mono",30,g.cx-290*g.u,y+115*g.u,YE,k,'l')

@vis('ppvisa')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("HE COULD...","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('Ethiopia') or 0.3)-0.3; k1=ap(lt,s1)
    g.box(g.cx-440*g.u,g.cy-420*g.u,880*g.u,330*g.u,26*g.u,DK,0.95*k1,YE,5,k1)
    g.text("ETHIOPIA","Anton",60,g.cx,g.cy-345*g.u,GY,k1)
    s1b=(wt('fees') or 2)-0.4; ff=eo(cl((lt-s1b)/0.8))
    fee=("$"+''.join(random.Random(int(lt*8)).choice("0123456789") for _ in range(3))) if (lt>s1b and ff<1) else ("ANY PRICE" if ff>=1 else "$ ???")
    g.text("CHANGE VISA FEES","Anton",56,g.cx-200*g.u,g.cy-200*g.u,WH,k1)
    g.text(fee,"Anton",88,g.cx+240*g.u,g.cy-180*g.u,YE if ff<1 else RD,k1,outline=6)
    s2=(wt('Nigeria') or 3)-0.3; k2=ap(lt,s2)
    g.box(g.cx-440*g.u,g.cy-50*g.u,880*g.u,400*g.u,26*g.u,DK,0.95*k2,GR,5,k2)
    g.text("NIGERIA","Anton",60,g.cx,g.cy+25*g.u,GY,k2)
    passport(g,g.cx-220*g.u,g.cy+170*g.u,230,k2,-0.08,NAVY)
    s3=(wt('approve') or 4)-0.3
    stamp(g,"APPROVED",g.cx+170*g.u,g.cy+180*g.u,440,GR,ap(lt,s3,0.3),-0.1,90,BG)

@vis('ppcount')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("FILES EXPOSED","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    rows=[("NIGERIA","2.5M",'2.5' ,"PASSPORT FILES",RD),("GHANA","1.5M",'1.5',"VISA FILES",YE),("ETHIOPIA","1.3M",'1.3',"VISA FILES",CY)]
    for i,(c,v,key,lab,col) in enumerate(rows):
        st=(wt(c.title()) or 0.3+1.6*i)-0.3; k=ap(lt,st); y=g.cy-400*g.u+i*270*g.u
        g.box(g.cx-450*g.u,y,900*g.u,230*g.u,26*g.u,DK,0.95*k,col,5,k)
        g.text(c,"Anton",56,g.cx-410*g.u,y+80*g.u,GY,k,'l'); g.text(lab,"Anton",40,g.cx-410*g.u,y+150*g.u,WH,k,'l')
        vv=float(v[:-1])*eo(cl((lt-st)/0.8))
        g.text(f"{vv:.1f}M","Anton",140,g.cx+410*g.u,y+175*g.u,col,k,'r',outline=6)

@vis('ppchangi')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("SAME WEEK","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    g.text("SINGAPORE · CHANGI AIRPORT","Anton",60,g.cx,g.cy-420*g.u,CY,ap(lt,(wt('Changi') or 1)-0.3))
    x=lerp(g.cx-520*g.u,g.cx+520*g.u,(lt*0.25)%1); icon(g,'plane',x,g.cy-270*g.u,170,GY,k0)
    g.cr.save(); g.cr.translate(x,g.cy-270*g.u); g.cr.restore()
    s1=(wt('stole') or 2)-0.3; k1=ap(lt,s1)
    for i in range(5):
        kk=ap(lt,s1+0.12*i,0.3); passport(g,g.cx+(i-2)*170*g.u,g.cy-40*g.u-40*(1-kk)*g.u,200,kk,(i-2)*0.08)
    s2=(wt('1.7') or wt('million') or 3.2)-0.3; k2=ap(lt,s2)
    bigmoney(g,"1.7 MILLION",g.cx,g.cy+190*g.u,150,RD,k2,1,lt)
    g.text("PASSENGERS' PASSPORT DATA","Anton",56,g.cx,g.cy+360*g.u,WH,ap(lt,s2+0.4))

@vis('ppfix')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("NOW?","Anton",140,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('fixed') or 1.5)-0.3; k1=ap(lt,s1)
    padlock(g,g.cx-230*g.u,g.cy-260*g.u,240,open_=1-k1,col=GR if k1>0.5 else RD,a=k0)
    g.text("HE SAYS:","Anton",50,g.cx+190*g.u,g.cy-320*g.u,GY,k1); g.text("ALL FIXED","Anton",90,g.cx+190*g.u,g.cy-220*g.u,GR,k1)
    s2=(wt('Altman') or wt("Altman's") or 2.8)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy-60*g.u,900*g.u,420*g.u,26*g.u,DK,0.95*k2,YE,5,k2)
    g.text("ALTMAN'S TEAM:","Anton",54,g.cx,g.cy+10*g.u,GY,k2)
    s3=(wt('new') or 4)-0.3; k3=ap(lt,s3)
    passport(g,g.cx-200*g.u,g.cy+170*g.u,220,k2,-0.1,(0.3,0.3,0.35))
    g.text("→","DejaVu Sans",90,g.cx,g.cy+200*g.u,WH,k3)
    passport(g,g.cx+200*g.u,g.cy+170*g.u,220,k3,0.06,NAVY)
    g.text("NEW PASSPORT","Anton",50,g.cx+200*g.u,g.cy+330*g.u,GR,k3)

@vis('pploop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE LESSON","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    passport(g,g.cx,g.cy-290*g.u,300,k0)
    s1=(wt('weakest') or 2.5)-0.3; k1=ap(lt,s1)
    for i in range(5):
        x=g.cx+(i-2)*175*g.u; y=g.cy-40*g.u; weak=(i==3)
        col=RD if (weak and k1>0) else CY
        g.box(x-70*g.u,y-50*g.u,140*g.u,100*g.u,14*g.u,DK,0.95*k0,col,4,k0)
        padlock(g,x,y+8*g.u,56,open_=(1 if weak and k1>0 else 0),col=col,a=k0)
    g.text("SAFE AS THE","Anton",70,g.cx,g.cy+140*g.u,WH,k1)
    g.text("WEAKEST WEBSITE","Anton",110,g.cx,g.cy+270*g.u,RD,k1,outline=6)
    s2=(wt('Even') or 5)-0.3
    g.text("EVEN FOR BILLIONAIRES","Anton",56,g.cx,g.cy+390*g.u,YE,ap(lt,s2))


# ---------------- Ep23: GPT-6.3 Astra — same token price, ~1/10 cost per task (12 Dec 2026)
def receipt(g,x,y,w,h,title,amt,col,a=1.0,rot=0.0,n=6,p=1.0):
    g.push(x,y,1.0,rot); u=g.u
    hh=h*p
    g.box(-w/2*u,-h/2*u,w*u,hh*u,14*u,(0.93,0.95,0.98),0.97*a,col,5,a)
    g.text(title,"Anton",54,0,(-h/2+70)*u,BG,a)
    for i in range(n):
        yy=-h/2+110+i*44
        if yy+20>-h/2+hh-110: break
        g.box((-w/2+40)*u,yy*u,(w*0.45)*u,16*u,8*u,GY,0.8*a); g.box((w/2-40-w*0.2)*u,yy*u,(w*0.2)*u,16*u,8*u,GY,0.8*a)
    if p>=0.99:
        g.box((-w/2+30)*u,(h/2-120)*u,(w-60)*u,4*u,2*u,BG,0.6*a)
        g.text("TOTAL","Anton",44,(-w/2+40)*u,(h/2-50)*u,BG,a,'l')
        g.text(amt,"Anton",76,(w/2-36)*u,(h/2-44)*u,col,a,'r')
    g.pop()
def tokrow(g,x,y,n,shown,col,a=1.0,sz=34,per=10):
    for i in range(min(n,shown)):
        r,c=divmod(i,per); g.box(x+c*(sz+8)*g.u,y+r*(sz+8)*g.u,sz*g.u,sz*g.u,7*g.u,col,0.9*a)

@vis('gahook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-200*g.u,620*g.u,GR,0.16)
    g.text("SAME PRICE.","Anton",130,g.cx,g.cy-540*g.u,WH,1.0,outline=6)
    g.text("1/10 THE BILL?".replace(" THE",""),"Anton",130,g.cx,g.cy-395*g.u,YE,1.0,outline=6)
    receipt(g,g.cx-235*g.u,g.cy-30*g.u,400,560,"OPENAI ASTRA","$4.40",GR,1.0,-0.04)
    receipt(g,g.cx+235*g.u,g.cy-30*g.u,400,560,"RIVAL AI","$49.98",RD,1.0,0.04)
    s=(wt('ten') or 3.5)-0.3; k=ap(lt,s,0.3)
    g.push(g.cx,g.cy+340*g.u,pulse(lt) if k>=1 else 1)
    g.box(-420*g.u,-70*g.u,840*g.u,140*g.u,24*g.u,DK,0.95,YE,5,1)
    g.text("SAME $ PER TOKEN","Anton",76,0,28*g.u,YE,1.0); g.pop()

@vis('galaunch')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("FRIDAY, DEC 11","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('GPT-6.3') or wt('GPT') or 1.0)-0.4; k1=ap(lt,s1)
    g.push(g.cx,g.cy-270*g.u,lerp(1.4,1,k1)); g.box(-420*g.u,-130*g.u,840*g.u,260*g.u,34*g.u,DK,0.95*k1,GR,7,k1)
    g.text("GPT-6.3","Anton",120,0,-10*g.u,WH,k1); g.text("ASTRA","Anton",90,0,95*g.u,GR,k1); g.pop()
    g.glow(g.cx,g.cy-270*g.u,500*g.u,GR,0.15*k1)
    s2=(wt('month') or 3.2)-0.3; k2=ap(lt,s2)
    g.box(g.cx-420*g.u,g.cy-40*g.u,840*g.u,220*g.u,30*g.u,DK,0.95*k2,GY,4,k2)
    g.text("GPT-6.2  ·  NOV 17","Anton",70,g.cx,g.cy+50*g.u,GY,k2)
    g.text("24 DAYS EARLIER","Anton",54,g.cx,g.cy+130*g.u,WH,k2)
    s3=(wt('flat') or 4.5)-0.3
    stamp(g,"FELL FLAT",g.cx,g.cy+330*g.u,560,RD,ap(lt,s3,0.3),-0.05,110)

@vis('gaprice')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("PRICE PER 1M TOKENS","Anton",96,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('8') or wt('eight') or 0.8)-0.3; s2=(wt('40') or wt('forty') or 2.2)-0.3; s3=(wt('Fable') or 4.5)-0.4
    for j,(nm,col,st) in enumerate((("ASTRA",GR,s1),("FABLE",RD,s3))):
        k=ap(lt,st); x=g.cx+(j*2-1)*230*g.u
        g.box(x-205*g.u,g.cy-420*g.u,410*g.u,560*g.u,30*g.u,DK,0.95*k,col,6,k)
        g.text(nm,"Anton",80,x,g.cy-320*g.u,col,k)
        g.text("IN","Anton",44,x,g.cy-230*g.u,GY,k); g.text("$8","Anton",120,x,g.cy-110*g.u,WH,k if j else ap(lt,s1))
        g.text("OUT","Anton",44,x,g.cy-30*g.u,GY,k); g.text("$40","Anton",120,x,g.cy+90*g.u,WH,k if j else ap(lt,s2))
    g.text("=","Anton",130,g.cx,g.cy-90*g.u,YE,ap(lt,s3+0.4))
    stamp(g,"IDENTICAL",g.cx,g.cy+330*g.u,560,YE,ap(lt,s3+0.7,0.3),-0.04,110,BG)

@vis('gatask')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("1 CODING TASK","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    g.text("OPENAI'S OWN TEST","Anton",50,g.cx,g.cy-430*g.u,GY,k0)
    s1=(wt('4') or wt('dollars') or 2.0)-0.5; s2=(wt('Fable') or 4.0)-0.3
    base=g.cy+250*g.u; maxh=560*g.u
    h1=maxh*(4.40/49.98)*eo(cl((lt-s1)/0.5)); k1=ap(lt,s1)
    g.box(g.cx-330*g.u,base-h1,240*g.u,h1,14*g.u,GR,0.95*k1)
    g.text("$4.40","Anton",90,g.cx-210*g.u,base-h1-30*g.u,GR,k1); g.text("ASTRA","Anton",60,g.cx-210*g.u,base+80*g.u,GR,k1)
    p2=eo(cl((lt-s2)/1.0)); h2=maxh*p2; k2=ap(lt,s2)
    g.box(g.cx+90*g.u,base-h2,240*g.u,h2,14*g.u,RD,0.95*k2)
    g.text(f"${49.98*p2:.2f}","Anton",90,g.cx+210*g.u,base-h2-30*g.u,RD,k2); g.text("FABLE","Anton",60,g.cx+210*g.u,base+80*g.u,RD,k2)
    g.text("~11X CHEAPER","Anton",96,g.cx,g.cy+430*g.u,YE,ap(lt,s2+1.1),outline=6)

@vis('gatokens')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE TRICK","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('fewer') or 3)-0.4
    tot=int(cl(lt/max(d-0.5,1))*100)+1
    g.text("RIVAL","Anton",60,g.cx-440*g.u,g.cy-390*g.u,RD,k0,'l')
    tokrow(g,g.cx-440*g.u,g.cy-360*g.u,100,tot,RD,k0,34,20)
    k1=ap(lt,s1)
    g.text("ASTRA","Anton",60,g.cx-440*g.u,g.cy-30*g.u,GR,k1,'l')
    tokrow(g,g.cx-440*g.u,g.cy,9,int(cl((lt-s1)/0.6)*9),GR,k1,34,20)
    g.text("FEWER TOKENS","Anton",110,g.cx,g.cy+200*g.u,YE,k1,outline=6)
    g.text("= SMALLER BILL","Anton",90,g.cx,g.cy+320*g.u,WH,ap(lt,s1+0.6))

@vis('gausage')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("CHATGPT USERS","Anton",116,g.cx,g.cy-520*g.u,WH,k0)
    for i,pl in enumerate(("PLUS","PRO","BUSINESS")):
        k=ap(lt,0.3+0.25*i,0.3); x=g.cx+(i-1)*300*g.u
        g.box(x-135*g.u,g.cy-440*g.u,270*g.u,100*g.u,50*g.u,DK,0.95*k,CY,4,k); g.text(pl,"Anton",50,x,g.cy-372*g.u,CY,k)
    s1=(wt('three') or 2.5)-0.3
    for i in range(3):
        k=ap(lt,s1+0.25*i,0.35); x=g.cx+(i-1)*300*g.u; y=g.cy-130*g.u
        g.box(x-110*g.u,y-150*g.u,220*g.u,300*g.u,24*g.u,DK,0.95*k,GR,5,k)
        icon(g,'chat',x,y-20*g.u,140,GR,k)
    bigmoney(g,"3X USAGE",g.cx,g.cy+130*g.u,150,GR,ap(lt,s1+0.6),1,lt)
    s2=(wt('Same') or 4.5)-0.3
    pricetag(g,g.cx,g.cy+330*g.u,560,130,"SAME PRICE",YE,ap(lt,s2),70)

@vis('gahours')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("PERSISTENT MODE","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    robot(g,g.cx-230*g.u,g.cy-160*g.u,330,CY,k0,lt,1.0)
    laptop(g,g.cx+230*g.u,g.cy-170*g.u,300,CY,k0)
    g.text(gib(3,lt,9),"DejaVu Sans Mono",32,g.cx+230*g.u,g.cy-190*g.u,GR,k0)
    s1=(wt('hours') or 2)-0.4; s2=(wt('day') or 4)-0.3
    hrs=int(lerp(0,12,eo(cl((lt-s1)/1.2)))) if lt<s2 else int(lerp(12,24,eo(cl((lt-s2)/0.8))))
    clockface(g,g.cx,g.cy+170*g.u,120*g.u,lt*4*math.pi,WH,ap(lt,s1))
    if lt>s2+0.7: hrs=24
    g.text(f"{hrs}+ HOURS" if hrs>=24 else f"{hrs} HOURS","Anton",110,g.cx,g.cy+400*g.u,YE if hrs<24 else GR,ap(lt,s1),outline=6)

@vis('gacatch')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE CATCH","Anton",130,g.cx,g.cy-520*g.u,RD,k0,outline=6)
    s1=(wt('own') or 1.6)-0.3; k1=ap(lt,s1)
    doc(g,g.cx-230*g.u,g.cy-210*g.u,320,CY,k1,"TEST",-0.05,5)
    g.text("RUN BY OPENAI","Anton",56,g.cx-230*g.u,g.cy+0*g.u,CY,k1)
    s2=(wt('more') or 4)-0.3; k2=ap(lt,s2)
    robot(g,g.cx+230*g.u,g.cy-200*g.u,300,YE,k2,lt,1.0)
    g.text("DID MORE THAN ASKED","Anton",56,g.cx+230*g.u,g.cy+0*g.u,YE,k2)
    stamp(g,"IN SOME TESTS",g.cx,g.cy+220*g.u,640,RD,ap(lt,s2+0.5,0.3),-0.04,100)

@vis('galoop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE LESSON","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('token') or 1.2)-0.3; k1=ap(lt,s1)
    g.box(g.cx-430*g.u,g.cy-410*g.u,860*g.u,180*g.u,28*g.u,DK,0.95*k1,GY,4,k1)
    g.text("PRICE PER TOKEN","Anton",84,g.cx,g.cy-290*g.u,GY,k1)
    if lt>s1+0.6:
        cr=g.cr; cr.set_source_rgba(*RD,ap(lt,s1+0.6)); cr.set_line_width(12*g.u)
        cr.move_to(g.cx-400*g.u,g.cy-320*g.u); cr.line_to(g.cx+400*g.u,g.cy-320*g.u); cr.stroke()
    s2=(wt('job') or 3)-0.3; k2=ap(lt,s2)
    g.push(g.cx,g.cy-30*g.u,pulse(lt) if k2>=1 else lerp(1.3,1,k2))
    g.box(-430*g.u,-120*g.u,860*g.u,240*g.u,30*g.u,DK,0.95*k2,GR,7,k2)
    g.text("PRICE PER JOB","Anton",120,0,45*g.u,GR,k2); g.pop()
    receipt(g,g.cx,g.cy+330*g.u,420,300,"YOUR BILL","$?",YE,ap(lt,s2+0.5),0.0,3)


# ---------------- Ep24: oil -6% on Fri 11 Dec 2026 -> what it means at the pump
def barrel(g,x,y,sz,col=(0.25,0.27,0.32),a=1.0,label="OIL"):
    s=sz*g.u; cr=g.cr
    g.box(x-s*0.36,y-s*0.5,s*0.72,s,s*0.1,col,0.97*a,WH,3,0.5*a)
    for f in (-0.28,0.0,0.28):
        g.box(x-s*0.38,y+s*f-s*0.035,s*0.76,s*0.07,s*0.03,(0.12,0.13,0.16),0.95*a)
    cr.set_source_rgba(*YE,0.95*a); cr.arc(x,y-s*0.14,s*0.075,0,7); cr.fill()
    g.text(label,"Anton",sz*0.2,x,y+s*0.17,WH,a)
def pump(g,x,y,sz,col=CY,a=1.0,screen="$?",scol=YE):
    s=sz*g.u; cr=g.cr
    g.box(x-s*0.3,y-s*0.5,s*0.6,s,s*0.06,DK,0.97*a,col,5,a)
    g.box(x-s*0.22,y-s*0.42,s*0.44,s*0.26,s*0.03,(0.02,0.03,0.05),0.98*a,col,3,a)
    g.text(screen,"Anton",sz*0.15,x,y-s*0.235,scol,a)
    for i in range(3): g.box(x-s*0.2+i*s*0.14,y-s*0.05,s*0.11,s*0.11,s*0.02,GY,0.6*a)
    g.box(x-s*0.36,y+s*0.44,s*0.72,s*0.08,s*0.02,col,0.9*a)
    cr.set_source_rgba(*col,a); cr.set_line_width(s*0.035); cr.set_line_cap(1)
    cr.move_to(x+s*0.3,y-s*0.2); cr.curve_to(x+s*0.5,y-s*0.2,x+s*0.5,y+s*0.3,x+s*0.4,y+s*0.36); cr.stroke()
    g.box(x+s*0.32,y-s*0.34,s*0.09,s*0.2,s*0.02,col,0.95*a)
def rocket(g,x,y,sz,col=RD,a=1.0,t=0.0):
    s=sz*g.u; cr=g.cr; cr.save(); cr.translate(x,y)
    flame(g,0,s*0.62,sz*0.32,t,a)
    cr.set_source_rgba(*WH,a); cr.move_to(0,-s*0.55); cr.curve_to(s*0.22,-s*0.3,s*0.2,s*0.2,s*0.16,s*0.4); cr.line_to(-s*0.16,s*0.4); cr.curve_to(-s*0.2,s*0.2,-s*0.22,-s*0.3,0,-s*0.55); cr.fill()
    cr.set_source_rgba(*col,a)
    cr.move_to(-s*0.16,s*0.1); cr.line_to(-s*0.32,s*0.45); cr.line_to(-s*0.16,s*0.4); cr.fill()
    cr.move_to(s*0.16,s*0.1); cr.line_to(s*0.32,s*0.45); cr.line_to(s*0.16,s*0.4); cr.fill()
    cr.arc(0,-s*0.12,s*0.08,0,7); cr.fill(); cr.restore()
def feather(g,x,y,sz,col=WH,a=1.0,rot=0.0):
    s=sz*g.u; cr=g.cr; cr.save(); cr.translate(x,y); cr.rotate(rot)
    cr.set_source_rgba(*col,0.92*a); cr.move_to(0,-s*0.5); cr.curve_to(s*0.28,-s*0.3,s*0.22,s*0.25,0,s*0.42); cr.curve_to(-s*0.22,s*0.25,-s*0.28,-s*0.3,0,-s*0.5); cr.fill()
    cr.set_source_rgba(*BG,0.8*a); cr.set_line_width(s*0.025); cr.move_to(0,-s*0.45); cr.line_to(0,s*0.55); cr.stroke()
    for i in range(6):
        yy=-s*0.3+i*s*0.12; cr.move_to(0,yy); cr.line_to(s*0.18,yy-s*0.08); cr.move_to(0,yy); cr.line_to(-s*0.18,yy-s*0.08)
    cr.set_line_width(s*0.012); cr.stroke(); cr.restore()
OILPTS=[(0,0.05),(0.12,0.12),(0.24,0.08),(0.36,0.2),(0.48,0.16),(0.6,0.3),(0.7,0.26),(0.8,0.42),(0.86,0.4),(1,0.95)]

@vis('oihook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-300*g.u,620*g.u,RD,0.18)
    g.text("OIL -6%","Anton",170,g.cx,g.cy-500*g.u,RD,1.0,outline=7)
    g.text("YOUR TANK?","Anton",130,g.cx,g.cy-345*g.u,YE,1.0,outline=6)
    barrel(g,g.cx-250*g.u,g.cy-20*g.u,330)
    downchart(g,g.cx-430*g.u,g.cy-210*g.u,360*g.u,300*g.u,1.0,RD,10,OILPTS)
    s=(wt('your') or 3)-0.2; k=ap(lt,s,0.3)
    pump(g,g.cx+240*g.u,g.cy-20*g.u,360,CY,1.0,"$?" if k<1 else ("$?" if int(lt*3)%2 else "...") ,YE)
    g.push(g.cx,g.cy+300*g.u,pulse(lt) if k>=1 else 1)
    g.box(-420*g.u,-75*g.u,840*g.u,150*g.u,24*g.u,DK,0.95,YE,5,1)
    g.text("HOW MUCH CHEAPER?","Anton",78,0,28*g.u,YE,1.0); g.pop()

@vis('oidrop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("FRIDAY, DEC 11","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('Brent') or 0.8)-0.3; k1=ap(lt,s1)
    barrel(g,g.cx-300*g.u,g.cy-200*g.u,260,a=k1,label="BRENT")
    p=eo(cl((lt-s1)/1.4))
    g.box(g.cx-110*g.u,g.cy-390*g.u,540*g.u,380*g.u,24*g.u,DK,0.9*k1,GY,3,k1)
    end=downchart(g,g.cx-80*g.u,g.cy-350*g.u,480*g.u,300*g.u,p,RD,10,OILPTS) if k1>0 else None
    s2=(wt('5') or wt('five') or 2)-0.3; k2=ap(lt,s2)
    bigmoney(g,"-$5.41",g.cx,g.cy+60*g.u,150,RD,k2,1,lt)
    g.text("BRENT SETTLED  $84.77","Anton",58,g.cx,g.cy+200*g.u,WH,k2)
    s3=(wt('August') or 4)-0.3
    stamp(g,"LOWEST SINCE AUGUST",g.cx,g.cy+360*g.u,800,YE,ap(lt,s3,0.3),-0.04,84,BG)

@vis('oiwhy')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("WHY?","Anton",150,g.cx,g.cy-500*g.u,WH,k0)
    s1=(wt('betting') or 0.8)-0.3; k1=ap(lt,s1)
    g.text("TRADERS BET THE WAR","Anton",80,g.cx,g.cy-350*g.u,WH,k1)
    s2=(wt('cooling') or 2)-0.3; k2=ap(lt,s2); p=eo(cl((lt-s2)/1.2))
    fs=lerp(1.0,0.35,p)
    flame(g,g.cx-220*g.u,g.cy-10*g.u,400*fs,lt,k1)
    g.text("FEAR","Anton",56,g.cx-220*g.u,g.cy+160*g.u,RD,k1)
    # premium bar draining
    bx=g.cx+60*g.u; by=g.cy-200*g.u; bw=330*g.u; bh=320*g.u
    g.box(bx,by,bw,bh,20*g.u,DK,0.95*k1,GY,4,k1)
    fh=bh*lerp(0.9,0.15,p)
    g.box(bx+12*g.u,by+bh-fh-0*g.u+0,bw-24*g.u,fh-12*g.u,14*g.u,RD,0.85*k1)
    g.text("WAR PREMIUM","Anton",50,bx+bw/2,by+bh+70*g.u,RD,k1)
    g.text("IS COOLING","Anton",120,g.cx,g.cy+360*g.u,CY,k2,outline=6)

@vis('oirule')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE RULE OF THUMB","Anton",104,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('1') or wt('dollar') or 1.2)-0.3; k1=ap(lt,s1)
    barrel(g,g.cx-250*g.u,g.cy-170*g.u,280,a=k1)
    g.text("-$1","Anton",120,g.cx-250*g.u,g.cy+80*g.u,RD,k1,outline=6)
    g.text("PER BARREL","Anton",46,g.cx-250*g.u,g.cy+150*g.u,GY,k1)
    s2=(wt('2.4') or wt('cents') or 3)-0.4; k2=ap(lt,s2)
    g.text("=","Anton",130,g.cx,g.cy-110*g.u,YE,k2)
    pump(g,g.cx+250*g.u,g.cy-170*g.u,300,GR,k2,"-2.4","GR" and GR)
    g.text("-2.4 CENTS","Anton",96,g.cx+250*g.u,g.cy+80*g.u,GR,k2,outline=6)
    g.text("PER GALLON","Anton",46,g.cx+250*g.u,g.cy+150*g.u,GY,k2)
    g.text("1 BARREL = 42 GALLONS","Anton",60,g.cx,g.cy+330*g.u,CY,ap(lt,s2+0.8))

@vis('oitank')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("DO THE MATH","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    g.text("$5 x 2.4 CENTS","Anton",96,g.cx,g.cy-380*g.u,GY,k0)
    s1=(wt('12') or wt('twelve') or 1.2)-0.3; k1=ap(lt,s1)
    g.text("= 12 CENTS / GALLON","Anton",90,g.cx,g.cy-255*g.u,GR,k1,outline=6)
    s2=(wt('15-gallon') or wt('15') or wt('tank') or 2.5)-0.3; k2=ap(lt,s2)
    # tank gauge
    p=eo(cl((lt-s2)/1.0))
    tx=g.cx-330*g.u; ty=g.cy-150*g.u
    g.box(tx,ty,660*g.u,150*g.u,30*g.u,DK,0.95*k2,CY,5,k2)
    g.box(tx+14*g.u,ty+14*g.u,(632*p)*g.u,122*g.u,22*g.u,CY,0.75*k2)
    g.text(f"{int(15*p)} GALLONS","Anton",70,g.cx,ty+100*g.u,WH,k2)
    s3=(wt('80') or wt('eighty') or 4)-0.5; k3=ap(lt,s3,0.3)
    g.text("YOU SAVE","Anton",64,g.cx,g.cy+120*g.u,WH,k3)
    bigmoney(g,"$1.80",g.cx,g.cy+250*g.u,200,YE,k3,1,lt)

@vis('oipie')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("WHAT YOU PAY FOR","Anton",110,g.cx,g.cy-520*g.u,WH,k0)
    cx=g.cx; cy=g.cy-80*g.u; r=270*g.u; cr=g.cr
    s1=(wt('half') or 2.5)-0.3; k1=ap(lt,s1)
    segs=[(0.5,YE),(0.18,CY),(0.16,(0.45,0.3,1.0)),(0.16,GY)]
    a0=-math.pi/2; p=eo(cl(lt/0.9))
    for i,(f,col) in enumerate(segs):
        a1=a0+f*2*math.pi*p; off=(18*g.u*k1 if i==0 else 0)
        mx=math.cos((a0+a1)/2)*off; my=math.sin((a0+a1)/2)*off
        cr.move_to(cx+mx,cy+my); cr.arc(cx+mx,cy+my,r,a0,a1); cr.close_path(); cr.set_source_rgba(*col,0.92*k0); cr.fill()
        a0=a1
    g.text("CRUDE","Anton",64,cx+130*g.u,cy-20*g.u,BG,k1); g.text("~HALF","Anton",64,cx+130*g.u,cy+55*g.u,BG,k1)
    k2=ap(lt,s1+0.6)
    for i,(nm,col) in enumerate((("TAXES",CY),("REFINING",(0.45,0.3,1.0)),("STATIONS",GY))):
        x=g.cx+(i-1)*300*g.u
        g.box(x-135*g.u,g.cy+250*g.u,270*g.u,90*g.u,45*g.u,DK,0.95*k2,col,4,k2); g.text(nm,"Anton",48,x,g.cy+313*g.u,col,k2)

@vis('oifeather')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    s1=(wt('rockets') or 1.2)-0.3; k1=ap(lt,s1)
    g.text("ROCKETS AND FEATHERS","Anton",92,g.cx,g.cy-520*g.u,YE,k1,outline=6)
    p=cl((lt-s1)/3.0)
    rocket(g,g.cx-230*g.u,g.cy+130*g.u-eo(p)*380*g.u,330,RD,k1,lt)
    g.text("PRICES UP:","Anton",50,g.cx-230*g.u,g.cy+380*g.u,RD,k1); g.text("FAST","Anton",90,g.cx-230*g.u,g.cy+480*g.u,RD,k1)
    s2=(wt('down') or 3)-0.4; k2=ap(lt,s2); q=cl((lt-s2+0.6)/4.0)
    feather(g,g.cx+230*g.u+math.sin(lt*2.2)*60*g.u,g.cy-260*g.u+q*330*g.u,300,WH,k2,0.6+math.sin(lt*2.2)*0.35)
    g.text("PRICES DOWN:","Anton",50,g.cx+230*g.u,g.cy+380*g.u,GR,k2); g.text("SLOW","Anton",90,g.cx+230*g.u,g.cy+480*g.u,GR,k2)

@vis('oisince')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("SINCE LATE OCTOBER","Anton",100,g.cx,g.cy-520*g.u,WH,k0)
    g.text("US AVERAGE, REGULAR (AAA)","Anton",46,g.cx,g.cy-440*g.u,GY,k0)
    s1=(wt('4') or wt('dollars') or 1.6)-0.3; s2=(wt('46') or 4.8)-1.0
    p=eo(cl((lt-s2)/1.0)); v=lerp(4.20,3.46,p)
    k1=ap(lt,s1)
    g.box(g.cx-300*g.u,g.cy-360*g.u,600*g.u,420*g.u,30*g.u,DK,0.97*k1,YE,6,k1)
    g.text("REGULAR","Anton",56,g.cx,g.cy-280*g.u,YE,k1)
    g.text(f"${v:.2f}","Anton",190,g.cx,g.cy-60*g.u,RD if p<0.5 else GR,k1,outline=6)
    g.box(g.cx-20*g.u,g.cy+60*g.u,40*g.u,220*g.u,8*g.u,GY,0.8*k1)
    g.text("OCT 30","Anton",52,g.cx-260*g.u,g.cy+170*g.u,GY,k1); g.text("DEC 10","Anton",52,g.cx+260*g.u,g.cy+170*g.u,GY,ap(lt,s2))
    stamp(g,"-74 CENTS",g.cx,g.cy+380*g.u,560,GR,ap(lt,s2+1.0,0.3),-0.04,110,BG)

@vis('oicatch')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE CATCH","Anton",140,g.cx,g.cy-520*g.u,RD,k0,outline=6)
    s1=(wt('not') or 1.4)-0.3
    stamp(g,"WAR NOT OVER",g.cx,g.cy-330*g.u,700,RD,ap(lt,s1,0.3),-0.04,100)
    s2=(wt('headline') or 3)-0.3; k2=ap(lt,s2)
    doc(g,g.cx-280*g.u,g.cy-20*g.u,280,CY,k2,"NEWS",-0.06,5)
    s3=(wt('up') or 4.2)-0.6; p=eo(cl((lt-s3)/1.0))
    pts=[(0,0.9),(0.15,0.8),(0.3,0.85),(0.45,0.6),(0.6,0.5),(0.75,0.3),(0.9,0.2),(1,0.05)]
    k3=ap(lt,s3)
    g.box(g.cx-80*g.u,g.cy-170*g.u,500*g.u,330*g.u,24*g.u,DK,0.9*k3,GY,3,k3)
    if k3>0: downchart(g,g.cx-50*g.u,g.cy-140*g.u,440*g.u,270*g.u,p,RD,10,pts)
    g.text("OIL BACK UP?","Anton",110,g.cx,g.cy+330*g.u,YE,k3,outline=6)

@vis('oiloop')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("THE LESSON","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('cheer') or 0.6)-0.3; k1=ap(lt,s1)
    g.box(g.cx-430*g.u,g.cy-410*g.u,860*g.u,170*g.u,28*g.u,DK,0.95*k1,GY,4,k1)
    g.text("OIL -6%!","Anton",96,g.cx,g.cy-290*g.u,GY,k1)
    if lt>s1+0.7:
        cr=g.cr; cr.set_source_rgba(*RD,ap(lt,s1+0.7)); cr.set_line_width(12*g.u)
        cr.move_to(g.cx-380*g.u,g.cy-325*g.u); cr.line_to(g.cx+380*g.u,g.cy-325*g.u); cr.stroke()
    s2=(wt('math') or 2)-0.3; k2=ap(lt,s2)
    g.push(g.cx,g.cy-30*g.u,pulse(lt) if k2>=1 else lerp(1.3,1,k2))
    g.box(-440*g.u,-130*g.u,880*g.u,260*g.u,30*g.u,DK,0.95*k2,GR,7,k2)
    g.text("$ OFF A BARREL","Anton",80,0,-20*g.u,WH,k2); g.text("x 2.4 CENTS","Anton",90,0,90*g.u,GR,k2); g.pop()
    pump(g,g.cx,g.cy+330*g.u,260,YE,ap(lt,s2+0.5),"$?",YE)


# ---------------- Ep25: Principal 401(k) lockout (since 3 Dec 2026)
def acct(g,x,y,w,h,a=1.0,locked=1.0,bal="$84,210",col=CY,t=0.0):
    u=g.u; g.box(x-w/2*u,y-h/2*u,w*u,h*u,26*u,DK,0.97*a,col,5,a)
    g.box(x-w/2*u,y-h/2*u,w*u,70*u,26*u,col,0.9*a)
    g.text("MY 401(K)","Anton",42,x,y-h/2*u+50*u,BG,a)
    g.text("BALANCE","Anton",36,x,y-h/2*u+130*u,GY,a)
    g.text(bal,"Anton",80,x,y-h/2*u+215*u,WH,a*(1-0.6*locked))
    for i,lab in enumerate(("WITHDRAW","LOAN","SWITCH FUNDS")):
        yy=y-h/2*u+270*u+i*80*u
        g.box(x-(w/2-30)*u,yy,(w-60)*u,62*u,31*u,mix(GY,BG,0.5) if locked>0.5 else GR,0.9*a)
        g.text(lab,"Anton",34,x,yy+44*u,WH,a*(1-0.5*locked))
    if locked>0:
        g.cr.set_source_rgba(*BG,0.45*locked*a); g.rr(x-w/2*u,y-h/2*u,w*u,h*u,26*u); g.cr.fill()
        padlock(g,x,y+40*u,200*lerp(1.4,1,locked),col=RD,a=a*locked)

@vis('prhook')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-100*g.u,560*g.u,RD,0.2)
    g.text("11 MILLION","Anton",170,g.cx,g.cy-500*g.u,YE,1.0,outline=7)
    g.text("LOCKED OUT","Anton",120,g.cx,g.cy-360*g.u,RD,1.0,outline=6)
    sh=math.sin(lt*45)*6*g.u*cl((lt-0.3)*3)*cl((1.4-lt)*2)
    acct(g,g.cx+sh,g.cy+40*g.u,560,560,1.0,1.0)
    k=1.0
    g.push(g.cx,g.cy+420*g.u,pulse(lt))
    g.box(-380*g.u,-70*g.u,760*g.u,140*g.u,24*g.u,DK,0.95*k,YE,5,k)
    g.text("WHERE IS IT?","Anton",84,0,30*g.u,YE,k); g.pop()

@vis('prshut')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); calendar(g,g.cx-250*g.u,g.cy-400*g.u,260,"DEC","3","2026",RD,k0)
    s1=(wt('Principal') or 0.8)-0.3; k1=ap(lt,s1)
    icon(g,'bank',g.cx+200*g.u,g.cy-420*g.u,300,CY,k1)
    g.text("PRINCIPAL","Anton",64,g.cx+200*g.u,g.cy-210*g.u,WH,k1)
    g.text("BIG 401(K) PROVIDER","Anton",44,g.cx+200*g.u,g.cy-150*g.u,GY,k1)
    s2=(wt('shut') or 2)-0.3; k2=ap(lt,s2)
    for i in range(5):
        kk=ap(lt,s2+0.08*i,0.3); x=g.cx+(i-2)*170*g.u
        icon(g,'person',x,g.cy+40*g.u,130,GY,kk)
    stamp(g,"ACCESS: OFF",g.cx,g.cy+40*g.u,640,RD,ap(lt,s2+0.5,0.3),-0.05,96)
    s3=(wt('suspicious') or 4)-0.3
    g.text("\"SUSPICIOUS ACTIVITY\"","Anton",78,g.cx,g.cy+330*g.u,YE,ap(lt,s3),outline=6)

@vis('prfrozen')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("IN ITS 401(K) PLANS","Anton",90,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('625') or 0.8)-0.3; k1=ap(lt,s1); p=eo(cl((lt-s1)/1.0))
    for i in range(6): money_stack(g,g.cx+(i-2.5)*150*g.u,g.cy-90*g.u,int(4+6*p)+i%2*2,GR,k1,120)
    if lt>s1+0.6:
        kk=ap(lt,s1+0.6); g.cr.set_source_rgba(0.6,0.85,1.0,0.28*kk); g.rr(g.cx-470*g.u,g.cy-420*g.u,940*g.u,380*g.u,30*g.u); g.cr.fill()
        g.box(g.cx-470*g.u,g.cy-420*g.u,940*g.u,380*g.u,30*g.u,(0,0,0),0.0,(0.7,0.9,1.0),5,kk)
    bigmoney(g,f"${int(625*p)} BILLION",g.cx,g.cy+120*g.u,140,GR,k1,1,lt)
    s2=(wt('date') or 3.5)-0.3
    stamp(g,"REOPEN DATE: NONE",g.cx,g.cy+340*g.u,800,RD,ap(lt,s2,0.3),-0.04,88)

@vis('prblock')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("YOU CAN'T...","Anton",130,g.cx,g.cy-520*g.u,WH,k0)
    rows=[("withdrawals","WITHDRAW"),("loans","TAKE A LOAN"),("switch","SWITCH FUNDS")]
    for i,(w,lab) in enumerate(rows):
        st=(wt(w) or 0.3+1.0*i)-0.3; k=ap(lt,st); y=g.cy-370*g.u+i*250*g.u
        g.box(g.cx-450*g.u,y,900*g.u,200*g.u,26*g.u,DK,0.95*k,RD,5,k)
        g.text(lab,"Anton",80,g.cx-400*g.u,y+130*g.u,WH,k,'l')
        icon(g,'x',g.cx+360*g.u,y+100*g.u,130,RD,ap(lt,st+0.25,0.3))

@vis('prsafe')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("PRINCIPAL SAYS:","Anton",100,g.cx,g.cy-520*g.u,GY,k0)
    s1=(wt('safe') or 1)-0.3; k1=ap(lt,s1)
    g.box(g.cx-450*g.u,g.cy-430*g.u,900*g.u,180*g.u,26*g.u,DK,0.95*k1,GR,5,k1)
    icon(g,'check',g.cx-360*g.u,g.cy-340*g.u,120,GR,k1); g.text("SAFE","Anton",100,g.cx+30*g.u,g.cy-300*g.u,GR,k1)
    s2=(wt('invested') or 2)-0.3; k2=ap(lt,s2)
    g.box(g.cx-450*g.u,g.cy-210*g.u,900*g.u,180*g.u,26*g.u,DK,0.95*k2,GR,5,k2)
    icon(g,'check',g.cx-360*g.u,g.cy-120*g.u,120,GR,k2); g.text("STILL INVESTED","Anton",90,g.cx+40*g.u,g.cy-80*g.u,GR,k2)
    s3=(wt('catch') or 3.5)-0.4; k3=ap(lt,s3,0.3)
    g.push(g.cx,g.cy+230*g.u,pulse(lt) if k3>=1 else lerp(1.4,1,k3))
    g.text("THE CATCH","Anton",150,0,50*g.u,RD,k3,outline=7); g.pop()

@vis('prmarket')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("INVESTED = IT MOVES","Anton",96,g.cx,g.cy-520*g.u,YE,k0,outline=5)
    s1=(wt('S&P') or wt('500') or 1.5)-0.3; k1=ap(lt,s1); p=eo(cl((lt-s1)/1.6))
    g.box(g.cx-450*g.u,g.cy-420*g.u,900*g.u,440*g.u,26*g.u,DK,0.95*k1,GY,3,k1)
    g.text("S&P 500 · DEC 7-11","Anton",46,g.cx-410*g.u,g.cy-360*g.u,GY,k1,'l')
    pts=[(0,0.1),(0.2,0.22),(0.35,0.15),(0.5,0.45),(0.62,0.38),(0.8,0.7),(1,0.62)]
    if k1>0: downchart(g,g.cx-400*g.u,g.cy-320*g.u,800*g.u,300*g.u,p,RD,10,pts)
    s2=(wt('3') or wt('percent') or 2.6)-0.3
    stamp(g,"-3.2% WEEK",g.cx+150*g.u,g.cy-60*g.u,520,RD,ap(lt,s2,0.3),-0.05,96)
    s3=(wt('touch') or wt('couldnt') or 4.5)-0.6; k3=ap(lt,s3)
    g.box(g.cx-420*g.u,g.cy+170*g.u,840*g.u,250*g.u,26*g.u,DK,0.95*k3,RD,5,k3)
    padlock(g,g.cx-300*g.u,g.cy+290*g.u,130,col=RD,a=k3)
    g.text("SAVERS","Anton",60,g.cx+60*g.u,g.cy+265*g.u,GY,k3); g.text("COULDN'T ACT","Anton",80,g.cx+60*g.u,g.cy+360*g.u,WH,k3)

@vis('prsue')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("NOW: A LAWSUIT","Anton",120,g.cx,g.cy-520*g.u,WH,k0)
    doc(g,g.cx-270*g.u,g.cy-220*g.u,330,YE,k0,"LAWSUIT",-0.06,6)
    s1=(wt('move') or 1.5)-0.3; k1=ap(lt,s1)
    g.box(g.cx-20*g.u,g.cy-400*g.u,450*g.u,140*g.u,20*g.u,DK,0.95*k1,CY,4,k1); g.text("TARGET 2035 FUND","Anton",44,g.cx+205*g.u,g.cy-315*g.u,CY,k1)
    g.text("↓","DejaVu Sans",80,g.cx+205*g.u,g.cy-130*g.u,WH,k1)
    g.box(g.cx-20*g.u,g.cy-40*g.u,450*g.u,140*g.u,20*g.u,DK,0.95*k1,GR,4,k1); g.text("SAFER FUND","Anton",50,g.cx+205*g.u,g.cy+45*g.u,GR,k1)
    stamp(g,"BLOCKED",g.cx+205*g.u,g.cy-150*g.u,380,RD,ap(lt,s1+0.7,0.3),-0.08,80)
    s2=(wt('lost') or 3.5)-0.3; k2=ap(lt,s2)
    g.text("HE SAYS HIS FUND","Anton",64,g.cx,g.cy+200*g.u,WH,k2)
    g.text("LOST VALUE","Anton",130,g.cx,g.cy+330*g.u,RD,k2,outline=6)
    g.text("WHILE HE WAITED","Anton",54,g.cx,g.cy+420*g.u,GY,ap(lt,s2+0.5))

@vis('prdo')
def _(g,b,lt,d,wt):
    k0=ap(lt,0); g.text("SO WHAT DO YOU DO?","Anton",96,g.cx,g.cy-520*g.u,WH,k0)
    s1=(wt('panic') or wt('Dont') or 1)-0.3; k1=ap(lt,s1)
    g.push(g.cx,g.cy-330*g.u,lerp(1.3,1,k1))
    g.box(-440*g.u,-90*g.u,880*g.u,180*g.u,26*g.u,RD,0.95*k1); g.text("DON'T PANIC CASH OUT","Anton",78,0,30*g.u,WH,k1); g.pop()
    s2=(wt('59') or 2.6)-0.3; k2=ap(lt,s2)
    g.text("UNDER 59 1/2?","Anton",80,g.cx,g.cy-110*g.u,GY,k2)
    s3=(wt('10') or 3.6)-0.3; k3=ap(lt,s3)
    bigmoney(g,"-10% PENALTY",g.cx,g.cy+60*g.u,130,RD,k3,1,lt)
    s4=(wt('tax') or 5)-0.3
    g.text("+ INCOME TAX","Anton",96,g.cx,g.cy+230*g.u,YE,ap(lt,s4),outline=5)

@vis('prsave')
def _(g,b,lt,d,wt):
    k0=ap(lt,0)
    s1=(wt('statement') or 1)-0.3; k1=ap(lt,s1)
    g.text("1. SAVE YOUR","Anton",80,g.cx,g.cy-520*g.u,WH,k0); g.text("LAST STATEMENT","Anton",90,g.cx,g.cy-420*g.u,CY,k0)
    doc(g,g.cx,g.cy-170*g.u,330,CY,k1,"STATEMENT",0.04,6)
    s2=(wt('reopens') or 2.2)-0.3; k2=ap(lt,s2)
    g.text("2. WHEN IT REOPENS","Anton",76,g.cx,g.cy+90*g.u,WH,k2)
    s3=(wt('number') or 3.4)-0.3; k3=ap(lt,s3)
    for i,lab in enumerate(("BALANCE","TRADES","EMAIL & BANK")):
        x=g.cx+(i-1)*300*g.u; kk=ap(lt,s3+0.15*i,0.3)
        g.box(x-135*g.u,g.cy+170*g.u,270*g.u,170*g.u,24*g.u,DK,0.95*kk,GR,4,kk)
        icon(g,'check',x,g.cy+235*g.u,70,GR,kk); g.text(lab,"Anton",36,x,g.cy+315*g.u,WH,kk)
    g.text("CHECK EVERY NUMBER","Anton",80,g.cx,g.cy+450*g.u,YE,ap(lt,s3+0.5),outline=5)

@vis('prloop')
def _(g,b,lt,d,wt):
    g.glow(g.cx,g.cy-100*g.u,560*g.u,RD,0.18)
    k0=ap(lt,0); g.text("RIGHT NOW...","Anton",120,g.cx,g.cy-500*g.u,WH,k0)
    s1=(wt('11') or 0.8)-0.3; k1=ap(lt,s1)
    for i in range(10):
        kk=ap(lt,s1+0.06*i,0.25); r,c=divmod(i,5)
        icon(g,'person',g.cx+(c-2)*170*g.u,g.cy-260*g.u+r*200*g.u,140,RD if kk>0.5 else GY,kk)
    bigmoney(g,"11 MILLION",g.cx,g.cy+230*g.u,170,YE,k1,1,lt)


# ---------------- pipeline
def load(spec,which):
    sp=importlib.util.spec_from_file_location('s',spec); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return getattr(m,which)

def tts(beats,out):
    import edge_tts, edge_tts.communicate as c
    ca=os.path.expanduser("~/.ccr/ca-bundle.crt")
    if os.path.exists(ca): c._SSL_CTX=c.SSL_CTX=ssl.create_default_context(cafile=ca)
    async def one(i,text):
        mp3=f"{out}/v{i:02d}.mp3"; js=mp3+".json"
        if os.path.exists(js) and json.load(open(js)).get('text')==text and json.load(open(js)).get('voice')==VOICE: return json.load(open(js))['words']
        for k in range(8):
            try:
                com=edge_tts.Communicate(text,VOICE,rate="+8%",boundary="WordBoundary"); ws=[]; au=bytearray()
                async for ch in com.stream():
                    if ch["type"]=="audio": au+=ch["data"]
                    elif ch["type"]=="WordBoundary": ws.append([ch["offset"]/1e7,(ch["offset"]+ch["duration"])/1e7,ch["text"]])
                if not au or not ws: raise RuntimeError("empty")
                open(mp3,"wb").write(au); json.dump({'text':text,'words':ws,'voice':VOICE},open(js,"w")); return ws
            except Exception as e: print("tts retry",i,e,flush=True); await asyncio.sleep(4)
        raise SystemExit("TTS failed")
    async def main(): return [await one(i,re.sub(r"\*","",b['t'])) for i,b in enumerate(beats)]
    return asyncio.run(main())

def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode())

def attach_punct(words,text):
    """edge-tts words lack punctuation: re-attach from the script text"""
    toks=re.sub(r"\*","",text).split(); out=[]; j=0
    for (a,b,w) in words:
        best=w
        for k in range(j,min(j+4,len(toks))):
            if re.sub(r"[^\w']","",toks[k]).lower().startswith(re.sub(r"[^\w']","",w).lower()[:3] or w.lower()):
                nw=max(1,len(w.split())); best=' '.join(toks[k:k+nw]); j=k+nw; break
        out.append([a,b,best])
    return out

def build_timeline(beats,words,out,short):
    gap=0.18 if short else 0.32; T=[]; t=0.0
    lst=open(f"{out}/alist.txt","w")
    for i,b in enumerate(beats):
        mp3=f"{out}/v{i:02d}.mp3"; d=dur(mp3)+gap
        if b['v']=='chapter': d+=0.5
        wav=f"{out}/p{i:02d}.wav"
        subprocess.run(["ffmpeg","-y","-loglevel","error","-i",mp3,"-af","apad","-t",f"{d:.4f}","-ar","44100","-ac","2",wav],check=True)
        lst.write(f"file 'p{i:02d}.wav'\n")
        keys={x.lower() for m_ in re.findall(r"\*([^*]+)\*",b['t']) for x in re.findall(r"[\w',\-]+",m_)}
        T.append(dict(s=t,d=d,words=attach_punct(words[i],b['t']),keys=keys)); t+=d
    lst.close(); return T,t

def make_frame(beats,T,bg,W,H,short,t,surf=None):
    sf=surf or cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); cr=cairo.Context(sf); g=G(cr,W,H,short)
    bg.draw(g,t)
    i=max(0,max(k for k in range(len(T)) if T[k]['s']<=t+1e-6) if t>=0 else 0); b=beats[i]; lt=t-T[i]['s']; d=T[i]['d']
    words=T[i]['words']
    def wt(w):
        for a,_,x in words:
            if re.sub(r"[^\w]","",x).lower()==re.sub(r"[^\w]","",w).lower(): return a
        return None
    # beat push-in + flash-in
    WIDE={'prhook','prshut','prfrozen','prblock','prsafe','prmarket','prsue','prdo','prsave','prloop','oihook','oidrop','oiwhy','oirule','oitank','oipie','oifeather','oisince','oicatch','oiloop','gahook','galaunch','gaprice','gatask','gatokens','gausage','gahours','gacatch','galoop','pphook','ppsix','ppwhy','ppsearch','ppvisa','ppcount','ppchangi','ppfix','pploop','nshook','nssite','nsdeal','nsloss','nsdebt','nspause','nsdow','nslesson','nsloop','uhook','umap','udead','uwhy','uswap','uai','ucovid','uprobe','uloop','hvhook','hvquit','hvprice','hvexec','hvprofit','hvshares','hvmove','hvday','hvloop','nlhook','nlwho','nlwords','nlnums','nlhack','nlcaught','nlban','nlloop','mshook','msoff','msrev','msworth','msprice','mscrash','msvotes','msloop','rhook','rbuild','rboss','rprice','rtotal','rrent','rsplit','repic','rloop','yhook','yfall','ystack','ybreak','ybills','ycash','yshares','ynever','yloop','thook','tclock','tbreak','tasia','tkorea','tthin','trules','tblue','tloop','nhook','nreport','nnote','nprobe','nchecks','ncrash','ncal','nclock','nloop','phook','pmean','pwhy','pproof','pcrash','pliq','pquant','pdeny','ploop','jhook','jmiss','jrate','jtwo','jvanish','jsplit','jshrink','jrevise','jloop','ohook','oburn','oplan','orev','otarget','osell','obet','oipo','oloop','qhook','qla','qwaves','qsensors','qrace','qseconds','qmiss','qmoney','qloop','xhook','xnsa','xlogos','xcurve','xchart','xwipe','xwin','xcatch','xloop','chook','hours','oath','route','records','loan','serial','dummy','loopC','bhook','bdate','house','pie','kids3','vote','deadline','dynasty','loopB','ahook','emma','tokens','guess','poem','leak','cost','loopA','rules','datecard','factor','bars','risklist','browser','oldmath','curve','timeline','digits','gpus','keys','split3','infra','viral'}
    base=(1.04 if b['v'] in WIDE else 1.2) if short else 1.06
    sc=base*(1.0+0.035*cl(lt/max(d,0.1)))
    cr.save(); cr.translate(g.cx,g.cy); cr.scale(sc,sc); cr.translate(-g.cx,-g.cy)
    V[b['v']](g,b,lt,d,wt)
    cr.restore()
    fin=cl(1-lt/0.16)
    if fin>0 and i>0:
        rnd=random.Random(i*31+int(lt*60))
        for _ in range(7):
            yy=rnd.random()*H; hh=rnd.uniform(4,26)*g.u
            cr.set_source_rgba(*(CY if rnd.random()<0.6 else RD),0.55*fin); cr.rectangle(0,yy,W,hh); cr.fill()
        cr.set_source_rgba(1,1,1,0.06*fin); cr.paint()
    # chrome
    if not short:
        g.text("VIRAL","Anton",34,40*g.u,64*g.u,WH,0.85,'l'); g.text("DECODED","Anton",34,40*g.u+g.tw("VIRAL ","Anton",34),64*g.u,CY,0.85,'l')
        cr.set_source_rgba(*CY,0.8); cr.rectangle(0,H-6*g.u,W*cl(t/T[-1]['s']/1.0 if T[-1]['s'] else 0),6*g.u); cr.fill()
    else:
        g.text("VIRAL DECODED","Anton",40,g.cx,150*g.u,WH,0.0)
    captions(g,words,lt,T[i]['keys'])
    return sf

def render_beat(args):
    spec,which,out,short,i=args
    beats=load(spec,which); T=json.load(open(f"{out}/timeline.json"))
    for x in T: x['keys']=set(x['keys'])
    W,H=(1080,1920) if short else (1920,1080); bg=Bg(W,H)
    s=T[i]['s']; n=int(round((s+T[i]['d'])*FPS))-int(round(s*FPS))
    f0=int(round(s*FPS)); tmp=f"{out}/seg{i:02d}.tmp.mp4"
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p","-r",str(FPS),tmp],stdin=subprocess.PIPE)
    sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H)
    for f in range(n):
        make_frame(beats,T,bg,W,H,short,(f0+f)/FPS,sf); sf.flush(); ff.stdin.write(bytes(sf.get_data()))
    ff.stdin.close(); assert ff.wait()==0; os.rename(tmp,f"{out}/seg{i:02d}.mp4"); return i

def sfx(T,total,out,short):
    SR=44100; n=int(total*SR)+SR; a=np.zeros(n); rng=np.random.default_rng(1)
    for k,x in enumerate(T):
        if k==0: continue
        i0=int(x['s']*SR)-int(0.12*SR); L=int(0.35*SR); tt=np.arange(L)/SR
        noise=rng.standard_normal(L); env=np.sin(np.pi*np.clip(tt/0.35,0,1))**2
        # simple lowpass sweep via cumulative smoothing
        sm=np.convolve(noise,np.ones(30)/30,mode='same'); w=sm*env*0.5
        if i0>=0: a[i0:i0+L]+=w[:max(0,min(L,n-i0))]
    np.clip(a,-1,1,out=a); import wave
    with wave.open(f"{out}/sfx.wav","w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes((a*32767*0.6).astype(np.int16).tobytes())

def main():
    spec,which,out=sys.argv[1],sys.argv[2],sys.argv[3]; os.makedirs(out,exist_ok=True)
    short=(which=='SHORT'); beats=load(spec,which); W,H=(1080,1920) if short else (1920,1080)
    words=tts(beats,out); T,total=build_timeline(beats,words,out,short)
    json.dump([dict(x,keys=sorted(x['keys'])) for x in T],open(f"{out}/timeline.json","w"))
    print("total",round(total,2),"s",flush=True)
    if '--frames' in sys.argv:
        ts=[float(x) for x in sys.argv[sys.argv.index('--frames')+1].split(',')]; bg=Bg(W,H)
        for x in T: pass
        for k,t in enumerate(ts):
            make_frame(beats,T,bg,W,H,short,t).write_to_png(f"{out}/f{k}.png")
        return
    only=None
    if '--only' in sys.argv: only=[int(x) for x in sys.argv[sys.argv.index('--only')+1].split(',')]
    from multiprocessing import Pool
    todo=[i for i in range(len(beats)) if (only is None or i in only)]
    if only is None: todo=[i for i in todo if not os.path.exists(f"{out}/seg{i:02d}.mp4")]
    with Pool(2) as p:
        for i in p.imap_unordered(render_beat,[(spec,which,out,short,i) for i in todo]): print("seg",i,flush=True)
    with open(f"{out}/vlist.txt","w") as f:
        for i in range(len(beats)): f.write(f"file 'seg{i:02d}.mp4'\n")
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",f"{out}/vlist.txt","-c","copy",f"{out}/video.mp4"],check=True)
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",f"{out}/alist.txt","-c","copy",f"{out}/voice.wav"],check=True)
    sfx(T,total,out,short)
    subprocess.run(["python3",os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../mmf/kit/music.py"),str(total+1)],cwd=out,check=True)
    final=f"{out}/final.mp4"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",f"{out}/video.mp4","-i",f"{out}/voice.wav","-i",f"{out}/music.wav","-i",f"{out}/sfx.wav",
        "-filter_complex","[2:a]volume=0.07[m];[3:a]volume=0.35[s];[1:a][m][s]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
        "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",final],check=True)
    print("DONE",final,round(total,1))

if __name__=="__main__": main()
