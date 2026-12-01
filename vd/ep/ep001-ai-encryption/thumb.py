import os, sys, math, random, cairo
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../kit"))
from engine import G, padlock, CY, YE, RD, WH, BG, BG2
W,H=1280,720
sf=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H); cr=cairo.Context(sf); g=G(cr,W,H,False); g.u=W/1920*1.0
# background: deep navy -> red heat on the right
lg=cairo.LinearGradient(0,0,W,0); lg.add_color_stop_rgb(0,0.02,0.03,0.07); lg.add_color_stop_rgb(1,0.16,0.03,0.07); cr.set_source(lg); cr.paint()
random.seed(4); cr.select_font_face("DejaVu Sans Mono",0,1); cr.set_font_size(22)
for y in range(20,H,30):
    for x in range(0,W,16):
        if random.random()<0.5: cr.set_source_rgba(*CY,0.06+0.08*random.random()); cr.move_to(x,y); cr.show_text(random.choice("01"))
cr.new_path()
# big glowing cracked lock on right
gx,gy=930,360
for r,a in ((420,0.35),(260,0.35)):
    rg=cairo.RadialGradient(gx,gy,0,gx,gy,r); rg.add_color_stop_rgba(0,*RD,a); rg.add_color_stop_rgba(1,*RD,0); cr.set_source(rg); cr.arc(gx,gy,r,0,7); cr.fill()
g.u=1.0
padlock(g,gx,gy-10,500,open_=0.12,crack=1.0,col=RD)
# white crack highlight
cr.set_source_rgb(1,1,1); cr.set_line_width(9); pts=[(gx,gy-35),(gx+40,gy+50),(gx-30,gy+115),(gx+50,gy+200),(gx-15,gy+290),(gx+25,gy+355)]
cr.move_to(*pts[0]); [cr.line_to(*p) for p in pts[1:]]; cr.stroke()
# text left
def txt(s,size,x,y,col,stroke=14):
    cr.select_font_face("Anton",0,0); cr.set_font_size(size)
    cr.move_to(x,y); cr.text_path(s); cr.set_source_rgb(0,0,0); cr.set_line_width(stroke); cr.set_line_join(1); cr.stroke_preserve(); cr.set_source_rgb(*col); cr.fill()
txt("AI vs",190,60,250,WH)
txt("YOUR",190,60,455,YE)
txt("BANK?",190,60,660,YE)
sf.write_to_png(sys.argv[1] if len(sys.argv)>1 else 'thumb.png')
