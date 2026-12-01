import cairo, math, random
BG=(0.043,0.059,0.102); CY=(0.133,0.894,1.0); YE=(1.0,0.824,0.247); RD=(1.0,0.231,0.36); WH=(1,1,1)

def grid(cr,w,h,step,alpha):
    cr.set_line_width(1.5)
    cr.set_source_rgba(*CY,alpha)
    for x in range(0,w,step): cr.move_to(x,0); cr.line_to(x,h)
    for y in range(0,h,step): cr.move_to(0,y); cr.line_to(w,y)
    cr.stroke()

def binary(cr,w,h,size,alpha,seed=3,skip=None):
    random.seed(seed); cr.select_font_face("DejaVu Sans Mono",0,1); cr.set_font_size(size)
    for y in range(int(size),h,int(size*1.6)):
        for x in range(0,w,int(size*0.9)):
            if skip and skip(x,y): continue
            if random.random()<0.55:
                a=alpha*random.random(); cr.set_source_rgba(*CY,a); cr.move_to(x,y); cr.show_text(random.choice("01"))

def text_c(cr,txt,font,size,cx,y,col):
    cr.select_font_face(font,0,0); cr.set_font_size(size)
    e=cr.text_extents(txt); cr.move_to(cx-e.x_advance/2,y); cr.set_source_rgb(*col); cr.show_text(txt); return e

def brackets(cr,cx,cy,w,h,lw,col):
    cr.set_line_width(lw); cr.set_source_rgb(*col); cr.set_line_cap(1); cr.set_line_join(1)
    for s in (-1,1):
        x=cx+s*w/2
        cr.move_to(x-s*h*0.32,cy-h/2); cr.line_to(x,cy); cr.line_to(x-s*h*0.32,cy+h/2); cr.stroke()

def avatar(path):
    S=800; sf=cairo.ImageSurface(cairo.FORMAT_RGB24,S,S); cr=cairo.Context(sf)
    cr.set_source_rgb(*BG); cr.paint()
    g=cairo.RadialGradient(S/2,S/2,50,S/2,S/2,S*0.6); g.add_color_stop_rgba(0,*CY,0.28); g.add_color_stop_rgba(1,*CY,0)
    cr.set_source(g); cr.paint()
    binary(cr,S,S,22,0.25,skip=lambda x,y:(x-S/2)**2+(y-S/2)**2<300**2)
    brackets(cr,S/2,S/2,610,300,30,CY)
    cr.select_font_face("Anton",0,0); cr.set_font_size(330)
    e=cr.text_extents("VD"); x=S/2-e.x_advance/2; y=S/2+e.height/2-8
    cr.move_to(x,y); cr.text_path("VD"); cr.set_source_rgb(*WH); cr.fill()
    # scan line "decoding" bar
    cr.set_source_rgb(*YE); cr.rectangle(S/2-210,S/2+190,420,22); cr.fill()
    sf.write_to_png(path)

def banner(path):
    W,H=2560,1440; sf=cairo.ImageSurface(cairo.FORMAT_RGB24,W,H); cr=cairo.Context(sf)
    cr.set_source_rgb(*BG); cr.paint()
    grid(cr,W,H,80,0.06)
    g=cairo.RadialGradient(W/2,H/2,100,W/2,H/2,1100); g.add_color_stop_rgba(0,*CY,0.22); g.add_color_stop_rgba(1,*CY,0)
    cr.set_source(g); cr.paint()
    sx,sy,sw,sh=(W-1546)/2,(H-423)/2,1546,423
    binary(cr,W,H,26,0.35,skip=lambda x,y: sx-60<x<sx+sw+60 and sy-40<y<sy+sh+40)
    cx=W/2
    brackets(cr,cx,sy+150,1500,170,14,CY)
    cr.select_font_face("Anton",0,0); cr.set_font_size(176)
    a=cr.text_extents("VIRAL "); b=cr.text_extents("DECODED")
    tot=a.x_advance+b.x_advance; x=cx-tot/2; y=sy+150+b.height/2-6
    cr.move_to(x,y); cr.set_source_rgb(*WH); cr.show_text("VIRAL ")
    cr.move_to(x+a.x_advance,y); cr.set_source_rgb(*CY); cr.show_text("DECODED")
    cr.set_source_rgb(*YE); cr.rectangle(cx-160,sy+275,320,10); cr.fill()
    text_c(cr,"The internet's biggest stories, explained.","Inter Black",58,cx,sy+370,WH)
    sf.write_to_png(path)

if __name__=="__main__":
    avatar("out/viraldecoded_profile_800.png"); banner("out/viraldecoded_banner_2560x1440.png")
    # safe-area check overlay
    import PIL.Image as I, PIL.ImageDraw as D
    im=I.open("out/viraldecoded_banner_2560x1440.png").convert("RGB"); d=D.Draw(im)
    d.rectangle([(2560-1546)//2,(1440-423)//2,(2560+1546)//2,(1440+423)//2],outline=(255,0,0),width=4)
    im.resize((1280,720)).save("out/_banner_check.jpg")
