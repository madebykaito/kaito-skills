"""Edit the scenes in a project copy. Run from any directory with --help."""
import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
import wave
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk
import sculpture

ROOT = Path(__file__).resolve().parents[1]
INK, WHITE, PAPER = "161616", "FFFFFF", "F2F1EE"
DURATION = 10
# Times are shared with the audio renderer. The camera moves independently.
FAN, SNAP, PRESS, PRINT, STAMP, LOGO = .43, 2.64, 3.80, 4.42, 5.65, 8.19
SETTINGS = json.loads((ROOT / "example.json").read_text(encoding="utf-8"))

def smooth(t, a, b):
    x = max(0, min(1, (t-a)/(b-a)))
    return x*x*(3-2*x)

def spring(t, a, b):
    q = max(0, min(1, (t-a)/(b-a))) - 1
    return 1 + 2.32*q**3 + 1.32*q**2

def blend(x, y, k):
    return x + (y-x)*k

def paint(color, alpha=1, stroke=0, blur=0):
    argb = (round(255*min(1,max(0,alpha)))<<24) | int(color,16)
    p = sk.Paint(AntiAlias=True, Color=argb)
    if stroke:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.BlurStyle.kNormal_BlurStyle,blur))
    return p

def box(c,x,y,w,h,r,color,alpha=1,stroke=0,blur=0):
    c.drawRoundRect(sk.Rect.MakeXYWH(x-w/2,y-h/2,w,h),r,r,paint(color,alpha,stroke,blur))

@contextmanager
def move(c,x,y,scale=1,angle=0):
    c.save()
    c.translate(x,y)
    c.rotate(angle)
    c.scale(max(.0001,scale),max(.0001,scale))
    try:
        yield
    finally:
        c.restore()

@lru_cache(None)
def typeface(bold):
    style = sk.FontStyle.Bold() if bold else sk.FontStyle.Normal()
    manager = sk.FontMgr.RefDefault()
    for family in ["Inter","Helvetica Neue","Arial","Liberation Sans","DejaVu Sans"]:
        face = manager.matchFamilyStyle(family, style)
        if face:
            return face
    raise RuntimeError("Install a supported sans-serif font or set your typeface in typeface().")

@lru_cache(512)
def typeset(label, size, bold):
    font = sk.Font(typeface(bold), size)
    font.setHinting(sk.FontHinting.kNone)
    font.setSubpixel(True)
    font.setEdging(sk.Font.Edging.kAntiAlias)
    glyphs = font.textToGlyphs(label)
    if 0 in glyphs:
        raise ValueError(f"Missing glyph in {label!r}. Select a font with full coverage.")
    track = (-.064 if bold else -.027)*size
    x, pts = 0, []
    for width in font.getWidths(glyphs):
        pts.append(sk.Point(x,0))
        x += width+track
    return sk.TextBlob.MakeFromPosText(label,pts,font), x-track

def label(c,txt,x,y,size,limit,color=INK,align=.5,bold=True,k=1):
    if k <= 0 or not txt:
        return
    blob, width = typeset(txt,size,bold)
    with move(c,x,y,min(1,limit/width)):
        c.clipRect(sk.Rect.MakeLTRB(-width-30,-size,width+30,.27*size))
        c.drawTextBlob(blob,-width*align,(1-k)*1.25*size,paint(color))

def burst(c,x,y,r,color,angle=0):
    with move(c,x,y,1,angle):
        for _ in range(6):
            box(c,0,0,r*2,r*.31,r*.04,color)
            c.rotate(30)

def card(c,t,x,y,z,angle,index):
    accent = SETTINGS["accent"]
    color = [accent,"B9C9FF","C5F98A"][index]
    with move(c,x,y,z,angle):
        box(c,9,38,550,748,42,INK,.20,blur=32)
        box(c,1,8,558,750,36,INK,.16,blur=6)
        box(c,0,0,560,750,36,color)
        box(c,0,0,556,746,35,WHITE,.5,2)
        if index:
            with move(c,0,0,.94,t*22):
                for i in range(24):
                    with move(c,0,0,1,i*7.5):
                        if index==1:
                            box(c,0,0,455-i*6,435-i*4,25+i*2,INK,.8,3)
                        else:
                            c.drawOval(sk.Rect.MakeXYWH(-235,-66,470,132),paint(INK,.84,3))
        else:
            rgb = tuple(bytes.fromhex(accent))
            with move(c,0,2):
                sculpture.draw(c,t,224,rgb,math.pi*smooth(t,1.82,2.77))
        label(c,[SETTINGS["product"],"Form","Grid"][index],-240,-243,105,406,align=0)
        burst(c,210,-278,31,INK,t*30)
        box(c,0,262,476,2,1,INK,.72)
        label(c,[SETTINGS["category"],"Presets","Patterns"][index],-237,332,45,390,align=0,bold=False)
        c.drawCircle(205,316,27,paint(INK))
        p = sk.Path()
        p.addPoly([(198,303),(198,329),(220,316)],True)
        c.drawPath(p,paint(color))

def checkout(c,t,tall):
    d = SETTINGS
    h = spring(t,2.14,2.86)
    if h<=0:
        return
    with move(c,540 if tall else 960,940 if tall else 540,h):
        w,b = (829,1320) if tall else (1360,820)
        box(c,0,40,w-20,b-14,69,INK,.14,blur=49)
        box(c,0,0,w,b,69,WHITE)
        with move(c,0 if tall else 292,256 if tall else -21):
            y = -29 if tall else -88
            label(c,d["product"],-286,y,94,550,align=0,k=smooth(t,2.36,2.75))
            label(c,d["category"],-282,y+66,48,546,"666666",0,False,smooth(t,2.47,2.81))
            label(c,d["price"],-284,y+191,81,550,align=0,k=smooth(t,2.54,2.92))
            if t>2.65:
                touch = math.exp(-((t-PRESS)/.065)**2)
                with move(c,0,y+309,spring(t,2.65,3.14)-touch*.08):
                    box(c,0,0,578,138,69,INK if t<PRESS else d["accent"])
                    label(c,d["button"],-24,20,61,340,WHITE)
                    c.drawLine(177,16,214,-21,paint(WHITE,1,6))
                    c.drawLine(182,-21,214,-21,paint(WHITE,1,6))
                    c.drawLine(214,11,214,-21,paint(WHITE,1,6))

def intro(c,t,tall):
    d = SETTINGS
    accent = d["accent"]
    X,Y = (540,1123) if tall else (1370,539)
    if t<2.61:
        depart = smooth(t,1.91,2.48)
        with move(c,540 if tall else 109,(305 if tall else 360)-899*depart):
            align = .5 if tall else 0
            burst(c,0 if tall else 50,-119,56,accent,-70+78*smooth(t,0,.76))
            for j,word in enumerate(d["headline"]):
                label(c,word,0,114+165*j,176,880 if tall else 755,align=align,
                      k=smooth(t,.077+j*.151,.51+j*.16))
        for i in range(3):
            c.drawCircle(X,Y,401+i*71+13*math.sin(3*t+i),paint(INK,.117*(1-depart),2))
    checkout(c,t,tall)
    for i,side in [(1,-1),(2,1)]:
        k = spring(t,FAN+i*.086-.09,1.14+i*.07)
        z = smooth(t,1.82+.07*i,2.41+.07*i)
        if z<1:
            card(c,t,X+side*(209*k+1090*z),Y+29-501*z,.66+.064*k,side*(22*k+41*z),i)
    u = smooth(t,1.97,SNAP+.09)
    x = blend(X+16*math.cos(3*t),540 if tall else 623,u)
    y = blend(Y+18*math.sin(3*t),739 if tall else 540,u)-62*math.sin(math.pi*u)
    zoom = 1+1.86*(1-smooth(t,-.28,.45))
    card(c,t,x,y,(.87+.081*math.sin(math.pi*u))*zoom,
         (1-u)*(-8+9*math.sin(3.2*t))+12*math.sin(2*math.pi*u),0)
    if t>3.1:
        u = 1-smooth(t,3.1,PRESS-.11)
        with move(c,(723 if tall else 1435)+602*u,(1463 if tall else 705)+440*u,
                  .96-.2*math.exp(-((t-PRESS)/.07)**2),-9):
            p = sk.Path()
            p.addPoly([(0,0),(6,90),(27,70),(48,112),(65,103),(44,62),(74,60)],True)
            c.drawPath(p,paint(WHITE,1,10))
            c.drawPath(p,paint(INK))

@lru_cache(None)
def scatter(seed):
    return np.random.default_rng(seed).random((86,6)).tolist()

def receipt(c,t,tall):
    d = SETTINGS
    t0 = smooth(t,4.14,4.62)
    with move(c,540 if tall else 110, (325 if tall else 478)+1030*(1-t0)):
        burst(c,0 if tall else 49,-121,54,d["accent"],t*38)
        label(c,d["result"],0,144,234,811,align=.5 if tall else 0,k=smooth(t,4.29,4.81))
    X,Y = (540,615) if tall else (1360,149)
    with move(c,X,Y+1200*(1-t0),1 if tall else .84):
        box(c,0,4,836,91,46,INK,.15,blur=18)
        box(c,0,0,843,94,47,"D0D0CE")
        box(c,0,0,780,35,18,INK)
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(-498,0,498,1200))
        shift = -955*(1-smooth(t,PRINT,5.24)) + 11*math.exp(-((t-STAMP)/.046)**2)
        with move(c,0,shift):
            box(c,9,472,668,925,23,INK,.18,blur=31)
            p = sk.Path()
            p.addPoly([(-340,-105),(340,-105)]+[(340-17*j,918+17*(j%2)) for j in range(41)],True)
            c.drawPath(p,paint(WHITE))
            burst(c,0,124,59,d["accent"])
            label(c,d["receipt"],0,274,79,573)
            for y in (330,537):
                for i in range(26):
                    box(c,-276+22*i,y,12,3,1,"B7B7B7")
            label(c,d["product"],-282,430,54,299,align=0)
            label(c,d["price"],282,430,54,243,align=1)
            label(c,d["category"],-282,485,42,530,"666666",0,False)
            if t>STAMP-.24:
                k = spring(t,STAMP-.24,STAMP+.09)
                with move(c,0,665,1+.88*(1-k),-5):
                    box(c,0,0,428,146,73,d["accent"],k)
                    label(c,d["stamp"],0,30,90,339,WHITE,k=k)
            for x in range(-257,254,9):
                box(c,x,828,2+(x*x%7),78,0,INK)
        box(c,0,-13,680,39,0,INK,.29,blur=23)
        c.restore()
        for i,(l,v,g,a,b,z) in enumerate(scatter(d["seed"])):
            dt = t-STAMP-.15*l
            if dt<=0:
                continue
            x = (-1)**i*(280+dt*(140+v*1176)/(1+.42*dt))
            y = 663-dt*(426+g*1716)+dt*960*dt
            co = [d["accent"],"93A6FF",INK,"A7D455"][i%4]
            with move(c,x,y,(.37+.7*z)*smooth(dt,0,.1),a*360+dt*620):
                c.scale(1,.17+.83*abs(math.sin(dt*10+b*7)))
                box(c,0,0,22,47,3,co)

def scene(t,w,h):
    sf = sk.Surface(w,h)
    c = sf.getCanvas()
    tall = h>w
    W,H = (1080,1920) if tall else (1920,1080)
    c.scale(w/W,h/H)
    c.clear(int("ff"+PAPER,16))
    accent = SETTINGS["accent"]
    if t<4.09:
        intro(c,t,tall)
    else:
        receipt(c,t,tall)
    if PRESS<t<4.49:
        k = smooth(t,PRESS,4.09)
        x = blend(723 if tall else 1435,W/2,k)
        y = blend(1463 if tall else 705,H/2,k)
        if t<4.09:
            c.drawCircle(x,y,1460*k,paint(accent))
        else:
            p = sk.Path()
            p.addCircle(W/2,H/2,1250*smooth(t,4.16,4.49))
            c.save()
            c.clipPath(p,sk.ClipOp.kDifference,True)
            c.drawColor(int("ff"+accent,16))
            c.restore()
        if t<4.26:
            burst(c,x,y,124*spring(t,3.945,4.14)*(1-smooth(t,4.16,4.26)),WHITE,t*180)
    for i,co in enumerate([INK,WHITE,accent]):
        k = smooth(t,7.23+.101*i,7.95+.101*i)
        if k:
            with move(c,W/2,H/2,1,-34):
                box(c,0,2440*(1-k),2700,2420,0,co)
    if t>LOGO-.23:
        with move(c,W/2,H/2-17):
            burst(c,0,-179,92*spring(t,LOGO-.23,8.5),WHITE,-68*smooth(t,8,8.65))
            label(c,SETTINGS["brand"],0,88,198,W*.79,WHITE,k=smooth(t,8.21,8.73))
            label(c,SETTINGS["tagline"],0,205,49,W*.75,WHITE,bold=False,k=smooth(t,8.61,9.12))
    return sf

def effects(path):
    """Short nonmusical contact transients. The visual event constants are seconds."""
    sr = 48000
    rng = np.random.default_rng(SETTINGS["seed"])
    samples = np.zeros((DURATION*sr,2))
    def hit(when,pan,level,length,body):
        t = np.arange(round(length*sr))/sr
        v = sum(np.sin(2*np.pi*body*k*t)*np.exp(-t*(6+k*.9)/length)
                for k in (1,1.39,2.19,3.86,5.62))/3
        v += .086*rng.normal(size=len(t))*np.exp(-t*45/length)
        v *= 1-np.exp(-t*9800)
        start = round(sr*when)
        samples[start:start+len(v)] += level*v[:,None]*np.sqrt([1-pan,1+pan])
    for at,pan,v,d,f in [(.09,0,.62,.34,90),(FAN,.18,.38,.07,510),
            (FAN+.096,.31,.29,.085,420),(SNAP,-.2,.65,.16,180),
            (PRESS,.31,.77,.1,420),(PRESS+.055,.27,.39,.066,540),
            (4.063,0,.56,.27,112),(5.24,.14,.41,.13,217),
            (STAMP,0,.78,.26,105),(LOGO,0,.71,.3,102),(8.64,.1,.33,.09,306)]:
        hit(at,pan,v,d,f)
    for j in range(12):
        hit(PRINT+.06*j,.19,.099,.063,rng.uniform(350,480))
    for j in range(22):
        hit(STAMP+rng.uniform(.016,.72),rng.uniform(-.75,.75),
            rng.uniform(.048,.22),rng.uniform(.065,.19),rng.uniform(824,1750))
    with wave.open(str(path),"wb") as track:
        track.setparams((2,2,sr,0,"NONE","not compressed"))
        track.writeframes((np.tanh(samples*1.65)*26500).astype("<i2").tobytes())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--layout",choices=["wide","tall"],default="wide")
    parser.add_argument("--size",type=int,choices=[360,540,720,1080,2160],default=1080,
                        help="Short edge in pixels")
    parser.add_argument("--fps",type=int,choices=[24,30,60],default=60)
    parser.add_argument("--config",type=Path,help="JSON overrides for example.json")
    parser.add_argument("--still",type=float,help="Render a single PNG at this time in seconds")
    parser.add_argument("--mute",action="store_true")
    args = parser.parse_args()
    if args.config:
        data = json.loads(args.config.read_text(encoding="utf-8-sig"))
        if set(data)-set(SETTINGS):
            parser.error("Unknown config key. Check example.json.")
        SETTINGS.update(data)
    if len(SETTINGS["headline"])!=2 or len(bytes.fromhex(SETTINGS["accent"]))!=3:
        parser.error("Use two headline lines and a six-digit RGB accent without #.")
    w,h = args.size*16//9,args.size
    if args.layout=="tall":
        w,h = h,w
    output = args.out.resolve()
    if output.exists():
        parser.error("Output exists. Choose a new name.")
    output.parent.mkdir(exist_ok=True,parents=True)
    if args.still is not None:
        if not 0<=args.still<DURATION or output.suffix.lower()!=".png":
            parser.error("Use 0 <= still < 10 and a PNG path.")
        scene(args.still,w,h).makeImageSnapshot().save(str(output),sk.kPNG)
        return
    if output.suffix.lower()!=".mp4" or not shutil.which("ffmpeg"):
        parser.error("Use an MP4 path with FFmpeg on PATH.")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        tmp = Path(tmp)
        cmd = ["ffmpeg","-v","error","-nostdin","-f","rawvideo","-pix_fmt","rgba",
               "-s",f"{w}x{h}","-r",str(args.fps),"-i","pipe:0"]
        if not args.mute:
            effects(tmp/"fx.wav")
            cmd += ["-i",str(tmp/"fx.wav"),"-c:a","aac","-b:a","224k"]
        cmd += ["-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
                      "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
                "-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709",
                "-c:v","libx264","-preset","fast","-crf","15","-movflags","+faststart",
                str(tmp/"video.mp4")]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
            for i in range(DURATION*args.fps):
                frame = scene(i/args.fps,w,h).toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
                encoder.stdin.write(frame.tobytes())
                if i%args.fps==0:
                    print(f"{i//args.fps}/{DURATION} s",flush=True)
        if encoder.returncode:
            sys.exit(encoder.returncode)
        (tmp/"video.mp4").replace(output)
    print(output.name)

if __name__=="__main__":
    main()
