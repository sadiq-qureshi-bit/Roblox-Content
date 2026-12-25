import math
import os
import random
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 720, 1280, 24
def font(size, bold=True):
    paths=["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
           "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"]
    for p in paths:
        if os.path.exists(p): return ImageFont.truetype(p,size)
    return ImageFont.load_default()
F_TITLE=font(39); F_SUB=font(43); F_SMALL=font(19,False)
INK=(24,25,30); WHITE=(249,249,247)
def mix(a,b,t): return tuple(int(a[i]*(1-t)+b[i]*t) for i in range(3))
def gradient(d,top,bottom):
    for y in range(H): d.line((0,y,W,y),fill=mix(top,bottom,y/H))
def poly(d,pts,fill,outline=INK,width=4):
    d.polygon(pts,fill=fill)
    if outline: d.line(pts+[pts[0]],fill=outline,width=width,joint="curve")
def rounded(d,box,fill,outline=INK,radius=18,width=4):
    d.rounded_rectangle(box,radius=radius,fill=fill,outline=outline,width=width)
def text_center(d,txt,y,fnt,fill=WHITE,stroke=INK,sw=3):
    b=d.textbbox((0,0),txt,font=fnt,stroke_width=sw); x=(W-(b[2]-b[0]))//2
    d.text((x,y),txt,font=fnt,fill=fill,stroke_width=sw,stroke_fill=stroke)

def draw_water(d,t,dark=False,storm=False):
    d.rectangle((0,700,W,H),fill=(20,42,63) if dark else (53,117,145))
    for row in range(17):
        y=735+row*34; amp=7+(12 if storm else 0)+row*.20; pts=[]
        for x in range(-10,W+20,12):
            yy=y+math.sin(x*.025+t*(1.6+row*.025)+row)*amp; pts.append((x,yy))
        d.line(pts,fill=(105,163,183) if dark else (126,192,206),width=2 if not storm else 3)
    if storm:
        for i in range(5):
            x=int((i*177+t*85)%(W+160))-80
            d.arc((x,735+i*64,x+140,800+i*64),185,345,fill=(191,212,217),width=4)

def draw_clouds(d,t,storm=False):
    col=(64,75,91) if storm else (137,161,174)
    for i in range(5):
        x=int((i*190-t*(20 if storm else 10))%(W+250))-130; y=125+(i%3)*78; r=52 if storm else 42
        d.ellipse((x-r,y-r//2,x+r,y+r//2),fill=col)
        d.ellipse((x-30,y-r,x+38,y+r//3),fill=col); d.ellipse((x+15,y-r//2,x+83,y+r//2),fill=col)

def draw_lighthouse(d,x=365,ground=770,scale=1.0,beam=True,t=0):
    h=430*scale; w=100*scale
    poly(d,[(x-125*scale,ground),(x-88*scale,ground-62*scale),(x-38*scale,ground-25*scale),(x+18*scale,ground-85*scale),(x+118*scale,ground)],(75,76,80),INK,4)
    poly(d,[(x-w*.5,ground),(x-w*.36,ground-h),(x+w*.36,ground-h),(x+w*.5,ground)],(225,224,210),INK,5)
    for yy in (ground-h*.30,ground-h*.56,ground-h*.80):
        d.rectangle((x-w*.34,yy,x+w*.34,yy+11*scale),fill=(177,64,59))
    for yy in (ground-h*.28,ground-h*.53):
        rounded(d,(x-12*scale,yy,x+12*scale,yy+40*scale),(50,67,81),INK,6,3)
    rounded(d,(x-19*scale,ground-75*scale,x+19*scale,ground),(111,75,57),INK,8,4)
    d.rectangle((x-60*scale,ground-h-48*scale,x+60*scale,ground-h-10*scale),fill=(43,55,67),outline=INK,width=4)
    for wx in (-43,-15,15,43):
        d.line((x+wx*scale,ground-h-45*scale,x+wx*scale,ground-h-12*scale),fill=(188,205,208),width=max(2,int(3*scale)))
    d.rectangle((x-68*scale,ground-h-55*scale,x+68*scale,ground-h-47*scale),fill=(70,67,62),outline=INK,width=3)
    d.polygon([(x-32*scale,ground-h-56*scale),(x,ground-h-90*scale),(x+32*scale,ground-h-56*scale)],fill=(62,65,68),outline=INK)
    if beam:
        layer=Image.new("RGBA",(W,H),(0,0,0,0)); ld=ImageDraw.Draw(layer)
        a=-.2+.75*math.sin(t*.9); origin=(x,ground-h-31*scale); length=690
        p1=(origin[0]+math.cos(a-.10)*length,origin[1]+math.sin(a-.10)*length)
        p2=(origin[0]+math.cos(a+.10)*length,origin[1]+math.sin(a+.10)*length)
        ld.polygon([origin,p1,p2],fill=(250,239,177,38)); return layer
    return None

def draw_boat(d,x,y,large=False):
    s=1.2 if large else .8
    poly(d,[(x-120*s,y),(x+135*s,y),(x+92*s,y+45*s),(x-80*s,y+45*s)],(42,45,53),INK,5)
    d.rectangle((x-42*s,y-65*s,x+58*s,y-2*s),fill=(203,201,187),outline=INK,width=4)
    d.rectangle((x-12*s,y-105*s,x+5*s,y-63*s),fill=(60,62,70),outline=INK,width=3)
    d.line((x-15*s,y-100*s,x-85*s,y-75*s),fill=(225,223,207),width=4)
    for xx in (-56,-10,38,78):
        d.ellipse((x+xx*s,y+10*s,x+(xx+13)*s,y+23*s),fill=(218,190,115),outline=INK,width=2)

def draw_interiors(d,setting,t):
    if setting=="lamp_room":
        gradient(d,(75,88,103),(34,44,55)); d.rectangle((0,780,W,H),fill=(92,67,50))
        for y in (820,920,1020): d.line((0,y,W,y),fill=(47,39,35),width=6)
        rounded(d,(420,310,650,760),(39,54,67),(15,19,25),18,6)
        for x in range(440,650,23): d.line((x,330,x,740),fill=(153,186,197),width=4)
        for y in range(345,745,27): d.line((432,y,640,y),fill=(104,139,152),width=2)
        glow=Image.new("RGBA",(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
        gd.ellipse((470,470,610,645),fill=(255,214,105,90))
        return glow.filter(ImageFilter.GaussianBlur(25))
    if setting=="quarters":
        gradient(d,(103,119,128),(53,61,72)); d.rectangle((0,805,W,H),fill=(104,75,58))
        for y in (850,970,1090): d.line((0,y,W,y),fill=(60,43,35),width=5)
        for x in (80,420):
            rounded(d,(x,735,x+225,965),(115,120,128),INK,12,5)
            d.rectangle((x+13,700,x+210,770),fill=(190,190,183),outline=INK,width=4)
            rounded(d,(x+20,720,x+95,770),(223,220,204),INK,10,3)
        d.ellipse((520,240,640,360),fill=(219,208,173),outline=INK,width=6)
        d.ellipse((535,255,625,345),outline=(81,65,50),width=3)
        d.line((580,300,580,268),fill=INK,width=5); d.line((580,300,607,300),fill=INK,width=5)
    if setting in ("steamer","arrival"):
        gradient(d,(20,31,53),(48,72,88)); draw_water(d,t,dark=True,storm=setting=="steamer")

def draw_background(scene,t):
    setting=scene["setting"]; weather=scene.get("weather","still"); storm=weather in ("storm","night_storm")
    dark=weather=="night_storm" or scene.get("mood") in ("foreboding","storm","mysterious")
    if setting in ("lamp_room","quarters","steamer","arrival"): return None
    im=Image.new("RGB",(W,H)); d=ImageDraw.Draw(im)
    gradient(d,(20,30,51) if dark else (100,158,187),(62,91,106) if dark else (207,200,177))
    draw_clouds(d,t,storm); draw_water(d,t,dark,storm)
    poly(d,[(0,720),(80,660),(165,690),(250,585),(360,645),(470,595),(575,665),(720,625),(720,780),(0,780)],(57,68,77),INK,4)
    beam=None
    if setting in ("island","island_final"): beam=draw_lighthouse(d,365,820,.92,True,t)
    if setting=="island":
        for i in range(9):
            x=i*92-25; y=790+(i%3)*12
            d.ellipse((x,y,x+72,y+31),fill=(63,70,76),outline=INK,width=3)
    if weather in ("fog","night_storm"):
        fog=Image.new("RGBA",(W,H),(0,0,0,0)); fd=ImageDraw.Draw(fog)
        for i in range(7):
            y=510+i*77+math.sin(t*.5+i)*16
            fd.ellipse((-130+i*19,y-40,850+i*12,y+52),fill=(205,216,218,36 if not dark else 24))
        im=Image.alpha_composite(im.convert("RGBA"),fog.filter(ImageFilter.GaussianBlur(20)))
    if storm:
        rain=Image.new("RGBA",(W,H),(0,0,0,0)); rd=ImageDraw.Draw(rain); rr=random.Random(44)
        for i in range(95):
            x=(rr.randrange(W)+int(t*260))%W; y=(rr.randrange(H)+int(t*430))%H
            rd.line((x,y,x-13,y+37),fill=(185,205,218,115),width=2)
        im=Image.alpha_composite(im.convert("RGBA"),rain)
    if beam: im=Image.alpha_composite(im.convert("RGBA"),beam)
    return im.convert("RGB")

def draw_scene_background(scene,t):
    setting=scene["setting"]
    if setting not in ("lamp_room","quarters","steamer","arrival","landing","cliff"):
        return draw_background(scene,t)
    if setting in ("lamp_room","quarters","steamer","arrival"):
        im=Image.new("RGB",(W,H)); d=ImageDraw.Draw(im); overlay=draw_interiors(d,setting,t)
        if overlay: im=Image.alpha_composite(im.convert("RGBA"),overlay).convert("RGB")
        if setting=="steamer":
            draw_boat(d,370,860,True); draw_lighthouse(d,620,740,.36,False,t)
        if setting=="arrival":
            draw_boat(d,335,880,True); draw_lighthouse(d,600,740,.32,False,t)
            d.line((450,780,550,630),fill=(240,235,195),width=4)
    else:
        im=draw_background(scene,t); d=ImageDraw.Draw(im)
        if setting=="cliff":
            for i in range(11):
                x=(i*81+int(t*12))%W; y=830+(i%3)*44
                d.arc((x,y,x+56,y+20),180,340,fill=(205,218,222),width=4)
    vignette=Image.new("L",(W,H),255); vd=ImageDraw.Draw(vignette)
    for n in range(12):
        alpha=max(0,255-n*21); inset=n*19
        vd.rectangle((inset,inset,W-inset,H-inset),outline=alpha,width=20)
    vignette=vignette.filter(ImageFilter.GaussianBlur(35))
    shade=Image.new("RGB",(W,H),(12,17,27))
    return Image.composite(im,shade,vignette)

def draw_character(d,ch,t,seed=0):
    x=float(ch.get("x",360)); feet=float(ch.get("y",900)); emotion=ch.get("emotion","neutral"); action=ch.get("action","look")
    coat=ch.get("coat","#4e6175"); hat=ch.get("hat","#292e39")
    wave=math.sin(t*3.2+seed)*4; bob=math.sin(t*4.5+seed)*3
    stride=math.sin(t*7+seed)*18 if action=="walk" else math.sin(t*2.7+seed)*3
    for side in (-1,1):
        hip=(x+side*13,feet-88+bob); knee=(x+side*17+side*stride,feet-42+abs(stride)*.18)
        ankle=(x+side*18+side*stride*1.35,feet-5)
        d.line((hip,knee,ankle),fill=INK,width=8,joint="curve")
        d.ellipse((ankle[0]-12,ankle[1]-7,ankle[0]+13,ankle[1]+7),fill=(37,37,42),outline=INK,width=3)
    top=feet-190+bob; bottom=feet-83+bob
    rounded(d,(x-31,top,x+31,bottom),coat,INK,16,5)
    d.line((x,top+12,x,bottom-5),fill=(220,213,192),width=3)
    for side in (-1,1):
        shoulder=(x+side*28,feet-174+bob); swing=math.sin(t*5+seed+side)*15
        if action=="point" and side==1: elbow=(x+53,feet-228+bob); hand=(x+95,feet-250+bob)
        elif action=="search" and side==1: elbow=(x+60,feet-152+bob); hand=(x+83,feet-120+bob)
        elif action=="talk" and side==1: elbow=(x+49,feet-142+bob); hand=(x+63,feet-179+bob+swing*.4)
        else: elbow=(x+side*(42+swing*.25),feet-130+bob); hand=(x+side*(44+swing*.4),feet-88+bob)
        d.line((shoulder,elbow,hand),fill=INK,width=8,joint="curve")
        d.ellipse((hand[0]-7,hand[1]-7,hand[0]+7,hand[1]+7),fill=(232,226,217),outline=INK,width=3)
    hx=x+wave*.35; hy=feet-232+bob
    d.ellipse((hx-47,hy-51,hx+47,hy+48),fill=(246,244,235),outline=INK,width=5)
    if hat:
        d.arc((hx-43,hy-57,hx+43,hy+5),180,360,fill=hat,width=14)
        d.line((hx-45,hy-25,hx+45,hy-25),fill=hat,width=10)
    blink=(t+seed*.7)%4.2<.13
    for side in (-1,1):
        ex=hx+side*17; ey=hy-5
        if blink: d.line((ex-5,ey,ex+5,ey),fill=INK,width=4)
        else: d.ellipse((ex-5,ey-7,ex+5,ey+8),fill=INK)
        by=hy-22
        if emotion in ("worried","scared","surprised"): d.line((ex-7,by-3,ex+5,by-9),fill=INK,width=4)
        elif emotion=="angry": d.line((ex-7,by-8,ex+6,by-2),fill=INK,width=4)
        else: d.line((ex-6,by,ex+6,by),fill=INK,width=3)
    if emotion in ("surprised","scared"): d.ellipse((hx-6,hy+15,hx+6,hy+31),fill=(111,43,45),outline=INK,width=3)
    elif emotion=="happy": d.arc((hx-15,hy+6,hx+15,hy+31),5,175,fill=INK,width=4)
    elif emotion=="sad": d.arc((hx-15,hy+15,hx+15,hy+38),185,355,fill=INK,width=4)
    else: d.line((hx-10,hy+24,hx+10,hy+24),fill=INK,width=4)
    d.line((x-18,feet-157,x+18,feet-157),fill=(222,213,188),width=3)
    d.ellipse((x-4,feet-145,x+4,feet-137),fill=(221,190,115),outline=INK,width=1)

def camera_move(im,shot,p):
    z=1.0
    if shot in ("push","close"): z=1.0+(.09 if shot=="push" else .14)*p
    elif shot=="pullback": z=1.12-.10*p
    elif shot=="wide": z=1.03+.02*math.sin(p*math.pi)
    elif shot=="pan": z=1.06
    cw=W/z; ch=H/z
    if shot=="pan": left=(W-cw)*p; top=(H-ch)*.40
    elif shot=="pullback": left=(W-cw)*.5; top=(H-ch)*.5
    else: left=(W-cw)*.5; top=(H-ch)*.48
    return im.crop((int(left),int(top),int(left+cw),int(top+ch))).resize((W,H),Image.Resampling.LANCZOS)

def current_caption(words,elapsed):
    if not words: return ""
    idx=0
    for i,item in enumerate(words):
        if item["start"]<=elapsed: idx=i
        else: break
    return " ".join(w["text"].strip() for w in words[max(0,idx-3):idx+1] if w.get("text")).strip()

def draw_overlays(im,story,scene_index,caption,total_scenes):
    d=ImageDraw.Draw(im)
    if scene_index==0:
        rounded(d,(36,76,684,128),(18,24,33),None,18,0)
        d.text((360,86),story.get("series","REAL MYSTERIES"),font=font(23),fill=(230,212,159),anchor="ma")
        title=story.get("title","A REAL MYSTERY")
        lines=[title[:title.rfind(" ",0,26)],title[title.rfind(" ",0,26)+1:]] if len(title)>26 else [title]
        for j,line in enumerate(lines): text_center(d,line,151+j*50,font(35),WHITE,INK,4)
    if caption:
        words=caption.split(); lines=[]; line=""
        for w in words:
            test=(line+" "+w).strip()
            if d.textlength(test,font=F_SUB)>620 and line: lines.append(line); line=w
            else: line=test
        if line: lines.append(line)
        lines=lines[-2:]; y=965 if len(lines)>1 else 1000
        for line in lines:
            b=d.textbbox((0,0),line,font=F_SUB,stroke_width=5); x=(W-(b[2]-b[0]))/2
            rounded(d,(max(20,x-16),y-6,min(W-20,x+b[2]-b[0]+16),y+60),(15,18,24),None,13,0)
            d.text((x,y),line,font=F_SUB,fill=WHITE,stroke_width=4,stroke_fill=INK); y+=65
    footer="SOURCES: NORTHERN LIGHTHOUSE BOARD • NATIONAL RECORDS OF SCOTLAND" if scene_index==total_scenes-1 else "ILLUSTRATED REENACTMENT • ARCHIVAL ACCOUNT"
    d.text((W/2,H-42),footer,font=font(15),fill=(225,225,219),stroke_width=2,stroke_fill=INK,anchor="mm")
    return im

def render_video(story,prepared,tmp:Path):
    clips=[]; full_duration=0.0
    for idx,item in enumerate(prepared):
        scene=item["scene"]; dur=float(item["duration"]); words=item["words"]
        count=max(1,round(dur*FPS)); clip=tmp/f"scene_{idx:02d}.mp4"
        print(f"Animating scene {idx+1}/{len(prepared)} ({dur:.1f}s)",flush=True)
        cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
             "-an","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",str(clip)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for frame_no in range(count):
            t=frame_no/FPS; p=frame_no/max(1,count-1); im=draw_scene_background(scene,t)
            for j,ch in enumerate(scene.get("characters",[])):
                layer=Image.new("RGBA",(W,H),(0,0,0,0)); draw_character(ImageDraw.Draw(layer),ch,t,j+idx*.31)
                cx=float(ch.get("x",360)); feet=float(ch.get("y",900))
                sprite=layer.crop((int(cx-190),int(feet-850),int(cx+190),int(feet+40)))
                im.paste(sprite,(int(cx-sprite.width/2),int(feet+20-sprite.height)),sprite)
            if scene.get("weather") in ("storm","night_storm"):
                d=ImageDraw.Draw(im)
                for j in range(7):
                    x=int((j*137+t*130)%W); y=int((j*163+t*275)%H)
                    d.line((x,y,x-9,y+28),fill=(204,220,228),width=2)
            im=camera_move(im,scene.get("shot","wide"),p)
            im=draw_overlays(im,story,idx,current_caption(words,t),len(prepared))
            try: proc.stdin.write(im.tobytes())
            except BrokenPipeError: raise RuntimeError(f"Video encoder stopped during scene {idx+1}")
        proc.stdin.close()
        if proc.wait()!=0: raise RuntimeError(f"Video encoder failed for scene {idx+1}")
        audio=Path(item["audio"]); muxed=tmp/f"muxed_{idx:02d}.mp4"
        subprocess.run(["ffmpeg","-v","error","-y","-i",str(clip),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-shortest","-c:v","copy","-c:a","aac","-b:a","160k",str(muxed)],check=True)
        clips.append(muxed); full_duration+=dur; clip.unlink(missing_ok=True)
    concat=tmp/"concat.txt"; concat.write_text("".join(f"file '{p.name}'\n" for p in clips),encoding="utf-8")
    base=tmp/"narrated.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy","-movflags","+faststart",str(base)],check=True)
    ambience=tmp/"ambience.m4a"
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"anoisesrc=color=pink:amplitude=0.08:sample_rate=44100:duration={full_duration:.2f}",
        "-f","lavfi","-i",f"sine=frequency=54:sample_rate=44100:duration={full_duration:.2f}",
        "-filter_complex","[0:a]lowpass=f=650,volume=0.15[n];[1:a]volume=0.035[d];[n][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.8[a]",
        "-map","[a]","-c:a","aac","-b:a","96k",str(ambience)],check=True)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(base),"-i",str(ambience),"-filter_complex","[0:a][1:a]amix=inputs=2:duration=first:weights='1 0.22':normalize=0[a]",
        "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k","-movflags","+faststart","video.mp4"],check=True)



# --- Reference-style 2D character animation pass ---
# This layer intentionally follows the supplied reference's visual language:
# white oval heads, white tapered torsos, expressive faces, thin black limbs,
# bright illustrated sets, a fixed title bubble and word-timed subtitles.

def _rr(draw, box, fill, outline=INK, radius=18, width=4):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def _grad(draw, top, bottom):
    for yy in range(H):
        f = yy / max(1, H - 1)
        draw.line((0, yy, W, yy), fill=tuple(int(top[i]*(1-f)+bottom[i]*f) for i in range(3)))

def _lighthouse_cartoon(d, x, base, scale, t, lit=True):
    s=scale
    # rocky island
    d.polygon([(x-185*s,base),(x-142*s,base-72*s),(x-86*s,base-48*s),
               (x-35*s,base-120*s),(x+50*s,base-80*s),(x+160*s,base-24*s),
               (x+190*s,base)], fill=(77,83,91), outline=(24,29,39))
    # tower and red bands
    d.polygon([(x-66*s,base),(x-45*s,base-410*s),(x+45*s,base-410*s),
               (x+66*s,base)], fill=(239,236,220), outline=(27,31,40))
    for yy in (base-120*s,base-260*s):
        d.rectangle((x-55*s,yy,x+55*s,yy+22*s),fill=(191,65,58),outline=(35,35,42),width=max(2,int(3*s)))
    # lantern room
    _rr(d,(x-62*s,base-458*s,x+62*s,base-405*s),(43,55,72),(20,25,34),7,max(2,int(4*s)))
    for xx in (-35,-12,12,35):
        d.line((x+xx*s,base-450*s,x+xx*s,base-410*s),fill=(211,225,222),width=max(2,int(3*s)))
    d.polygon([(x-70*s,base-458*s),(x,base-500*s),(x+70*s,base-458*s)],fill=(45,50,59),outline=(20,25,32))
    # rotating light
    if lit:
        layer=Image.new("RGBA",(W,H),(0,0,0,0)); ld=ImageDraw.Draw(layer)
        ang=-.22+math.sin(t*.75)*.72
        origin=(x,base-435*s); reach=760
        p1=(origin[0]+math.cos(ang-.11)*reach,origin[1]+math.sin(ang-.11)*reach)
        p2=(origin[0]+math.cos(ang+.11)*reach,origin[1]+math.sin(ang+.11)*reach)
        ld.polygon([origin,p1,p2],fill=(255,246,190,42))
        return layer
    return None

def draw_scene_background(scene,t):
    setting=scene.get("setting","island")
    weather=scene.get("weather","still")
    storm=weather in ("storm","night_storm")
    night=weather in ("night_storm","storm") or scene.get("mood") in ("foreboding","mysterious","somber")
    im=Image.new("RGB",(W,H)); d=ImageDraw.Draw(im)

    if setting in ("lamp_room","quarters"):
        # Bright, illustrated lighthouse interior: large window, warm wood,
        # simple furniture and bold clean outlines like the supplied reference.
        _grad(d,(119,202,221),(244,221,183))
        d.rectangle((0,0,W,745),fill=(190,226,229))
        # large window panels looking out to ocean
        d.rectangle((55,105,665,765),fill=(117,200,221),outline=(35,42,55),width=12)
        d.rectangle((335,105,350,765),fill=(49,56,70))
        d.rectangle((55,395,665,409),fill=(49,56,70))
        # distant island silhouettes
        d.polygon([(58,540),(145,470),(240,525),(335,465),(430,520),(550,455),(665,510),(665,765),(58,765)],fill=(92,130,135))
        # sea and window light
        d.rectangle((58,585,662,762),fill=(73,145,164))
        for k in range(7):
            yy=610+k*22
            d.line((78,yy,640,yy+math.sin(t+k)*4),fill=(170,211,208),width=3)
        # interior floor with perspective
        d.rectangle((0,765,W,H),fill=(139,92,68))
        for xx in range(-200,1000,115):
            d.line((360,765,xx,H),fill=(81,53,45),width=5)
        for yy in (875,1000,1130):
            d.line((0,yy,W,yy+4),fill=(94,61,49),width=4)
        # left sofa / bench and cushions
        if setting=="quarters":
            _rr(d,(30,760,690,1015),(55,91,129),(25,31,43),38,8)
            _rr(d,(52,720,668,835),(76,115,151),(25,31,43),35,8)
            _rr(d,(90,790,215,900),(235,185,111),(54,41,39),18,5)
            _rr(d,(500,790,625,900),(224,205,158),(54,41,39),18,5)
            # desk and stopped clock
            _rr(d,(495,525,650,740),(107,76,58),(34,31,35),12,5)
            d.ellipse((535,430,635,530),fill=(236,225,195),outline=(34,34,41),width=6)
            d.line((585,480,585,448),fill=(25,28,33),width=5)
            d.line((585,480,611,480),fill=(25,28,33),width=5)
            d.ellipse((578,473,592,487),fill=(25,28,33))
            # neatly made bed
            _rr(d,(45,560,270,720),(105,91,85),(31,31,37),14,5)
            d.rectangle((57,590,260,700),fill=(218,216,197),outline=(37,37,41),width=3)
            _rr(d,(75,570,165,625),(245,238,215),(48,42,39),12,3)
        else:
            # lantern equipment and warm brass details
            _rr(d,(75,685,270,840),(59,68,77),(24,28,36),18,6)
            d.ellipse((105,635,235,765),fill=(255,224,142),outline=(42,42,44),width=7)
            d.ellipse((126,655,214,745),fill=(255,248,213),outline=(177,129,62),width=6)
            for yy in (880,960):
                d.line((420,yy,670,yy),fill=(55,41,35),width=10)
            _rr(d,(455,790,650,900),(111,75,52),(37,31,31),10,5)
            d.rectangle((482,810,620,880),fill=(194,153,95),outline=(40,36,32),width=4)
        # ceiling beams and wall lamp
        d.rectangle((0,0,W,90),fill=(231,222,193))
        for xx in (35,350,685):
            d.rectangle((xx,0,xx+14,105),fill=(70,64,59))
        d.ellipse((310,35,410,80),fill=(251,224,154),outline=(63,54,46),width=4)

    elif setting in ("steamer","arrival"):
        _grad(d,(21,35,63),(86,112,124))
        # hazy moon and clouds
        d.ellipse((470,150,610,290),fill=(233,225,193))
        for k in range(5):
            xx=(k*190-int(t*8))%900-100
            d.ellipse((xx,150+k*45,xx+180,225+k*45),fill=(73,83,101))
        d.rectangle((0,690,W,H),fill=(23,55,76))
        for k in range(18):
            yy=720+k*30
            d.arc((-100,yy,820,yy+55),185,350,fill=(109,166,182),width=3)
        # ship deck and cabin
        sx=330+int(math.sin(t*.28)*18)
        d.polygon([(sx-220,850),(sx+235,850),(sx+175,980),(sx-150,980)],fill=(35,39,48),outline=(16,20,29))
        _rr(d,(sx-70,710,sx+110,850),(207,204,186),(27,31,39),10,5)
        d.rectangle((sx-18,625,sx-4,715),fill=(36,41,51))
        d.line((sx-10,640,sx-145,720),fill=(221,219,203),width=5)
        for xx in (sx-45,sx+5,sx+58):
            d.ellipse((xx,770,xx+20,790),fill=(255,221,135))
        _lighthouse_cartoon(d,610,760,.55,t,False)

    else:
        _grad(d,(31,48,76) if night else (118,190,220),(103,126,133) if night else (227,216,187))
        # distant storm clouds and a pale moon
        for k in range(6):
            xx=(k*165-int(t*(13 if storm else 5)))%900-100
            yy=115+(k%3)*90
            d.ellipse((xx,yy,xx+195,yy+90),fill=(60,72,91) if night else (166,187,190))
            d.ellipse((xx+35,yy-35,xx+130,yy+70),fill=(60,72,91) if night else (166,187,190))
        if night:
            d.ellipse((535,145,625,235),fill=(235,229,199))
        # sea
        d.rectangle((0,700,W,H),fill=(20,48,68) if night else (60,135,157))
        for k in range(19):
            yy=720+k*29
            pts=[]
            for xx in range(-10,740,14):
                wave=math.sin(xx*.026+t*(1.9 if storm else .9)+k)* (9 if storm else 4)
                pts.append((xx,yy+wave))
            d.line(pts,fill=(122,179,187) if night else (163,206,206),width=3 if storm else 2)
        # jagged island / cliff foreground
        d.polygon([(0,810),(70,755),(150,790),(225,700),(300,775),(390,715),(470,770),(570,685),(720,760),(720,H),(0,H)],
                  fill=(61,70,78),outline=(25,30,39))
        beam=None
        if setting in ("island","island_final"):
            beam=_lighthouse_cartoon(d,360,830,.88,t,True)
        elif setting=="cliff":
            _lighthouse_cartoon(d,560,760,.52,t,False)
            d.polygon([(0,880),(160,835),(270,925),(390,845),(520,930),(720,865),(720,H),(0,H)],fill=(48,58,68))
        elif setting=="landing":
            # exposed landing, handrail and wind-bent rope
            d.polygon([(0,870),(250,830),(720,895),(720,1040),(0,1010)],fill=(91,91,86),outline=(28,31,36))
            for xx in range(25,730,115):
                d.line((xx,820,xx+5,1000),fill=(43,42,42),width=9)
            d.line((0,825,720,890),fill=(39,40,43),width=10)
            d.arc((230,920,560,1110),10,290,fill=(190,174,140),width=8)
        if beam:
            im=Image.alpha_composite(im.convert("RGBA"),beam).convert("RGB")
        if storm:
            rain=Image.new("RGBA",(W,H),(0,0,0,0)); rd=ImageDraw.Draw(rain)
            for k in range(120):
                xx=(k*67+int(t*260))%W; yy=(k*113+int(t*420))%H
                rd.line((xx,yy,xx-12,yy+33),fill=(194,214,220,125),width=2)
            im=Image.alpha_composite(im.convert("RGBA"),rain).convert("RGB")

    # soft cinematic edge shading while keeping the clean illustrated look
    shade=Image.new("RGBA",(W,H),(0,0,0,0)); sd=ImageDraw.Draw(shade)
    sd.rectangle((0,0,W,H),outline=(10,16,30,28),width=48)
    return Image.alpha_composite(im.convert("RGBA"),shade).convert("RGB")

def draw_character(d,ch,t,seed=0):
    x=float(ch.get("x",360)); feet=float(ch.get("y",1190))
    action=ch.get("action","look"); emotion=ch.get("emotion","neutral")
    phase=seed*1.7
    bob=math.sin(t*3.1+phase)*5
    stride=math.sin(t*6.4+phase)*30 if action=="walk" else math.sin(t*2.5+phase)*5
    x+=math.sin(t*.7+phase)*9 if action=="walk" else 0
    # legs: long, thin, expressive stick limbs
    hip_y=feet-245+bob
    for side in (-1,1):
        hip=(x+side*25,hip_y)
        knee=(x+side*42+side*stride*.55,feet-112+abs(stride)*.12)
        ankle=(x+side*38+side*stride,feet-20)
        d.line((hip,knee,ankle),fill=(18,19,23),width=11,joint="curve")
        # small shoes
        d.line((ankle,(ankle[0]+(17 if side>0 else -17),ankle[1]+2)),fill=(18,19,23),width=13)
    # tapered white body
    top=feet-555+bob; bottom=feet-235+bob
    torso=[(x-28,top),(x+28,top),(x+58,bottom),(x-58,bottom)]
    d.polygon(torso,fill=(250,249,245),outline=(17,19,23))
    d.line((x-28,top,x-58,bottom),fill=(17,19,23),width=8)
    d.line((x+28,top,x+58,bottom),fill=(17,19,23),width=8)
    # arms swing and gesture according to the acting beat
    for side in (-1,1):
        shoulder=(x+side*26,feet-520+bob)
        swing=math.sin(t*4.4+phase+side)*22
        if action=="point" and side==1:
            elbow=(x+95,feet-490+bob); hand=(x+160,feet-520+bob)
        elif action=="search" and side==1:
            elbow=(x+85,feet-420+bob); hand=(x+118,feet-360+bob)
        elif action=="talk" and side==1:
            elbow=(x+83,feet-455+bob+swing*.2); hand=(x+120,feet-520+bob+swing*.35)
        elif action=="scared":
            elbow=(x+side*76,feet-590+bob); hand=(x+side*87,feet-650+bob)
        else:
            elbow=(x+side*(70+swing*.35),feet-430+bob)
            hand=(x+side*(80+swing*.5),feet-340+bob)
        d.line((shoulder,elbow,hand),fill=(18,19,23),width=10,joint="curve")
        d.ellipse((hand[0]-9,hand[1]-9,hand[0]+9,hand[1]+9),fill=(18,19,23))
    # large oval head - key feature of the supplied animation
    hx=x+math.sin(t*1.8+phase)*3
    hy=feet-690+bob
    d.ellipse((hx-106,hy-125,hx+106,hy+125),fill=(250,249,245),outline=(17,19,23),width=9)
    # optional simple hair/cap details
    hair=ch.get("hair","none")
    if hair=="dark":
        d.pieslice((hx-108,hy-132,hx+105,hy+38),180,335,fill=(29,30,35),outline=(17,19,23),width=5)
        d.polygon([(hx-98,hy-65),(hx-42,hy-130),(hx+45,hy-132),(hx+5,hy-78)],fill=(29,30,35))
    elif hair=="cap":
        d.arc((hx-92,hy-142,hx+92,hy+6),180,360,fill=(29,31,38),width=23)
        d.line((hx-100,hy-93,hx+100,hy-93),fill=(29,31,38),width=18)
    # eyebrows + large expressive oval eyes
    eye_y=hy-16
    for side in (-1,1):
        ex=hx+side*39
        if emotion in ("worried","scared","surprised"):
            d.line((ex-18,hy-65,ex+14,hy-78),fill=(18,19,23),width=8)
        elif emotion=="angry":
            d.line((ex-18,hy-77,ex+16,hy-62),fill=(18,19,23),width=8)
        else:
            d.arc((ex-20,hy-85,ex+20,hy-55),180,350,fill=(18,19,23),width=6)
        blink=(t+phase*0.4)%4.5<.12
        if blink:
            d.line((ex-16,eye_y,ex+16,eye_y),fill=(18,19,23),width=8)
        else:
            d.ellipse((ex-16,eye_y-25,ex+16,eye_y+26),fill=(11,12,16))
            if emotion=="scared":
                d.ellipse((ex-5,eye_y-13,ex+4,eye_y-4),fill=(255,255,255))
    # mouth by expression
    if emotion in ("scared","surprised"):
        d.ellipse((hx-15,hy+54,hx+15,hy+90),fill=(45,25,30),outline=(18,19,23),width=4)
    elif emotion in ("worried","sad"):
        d.arc((hx-28,hy+57,hx+28,hy+100),205,335,fill=(18,19,23),width=7)
    elif action=="talk":
        d.ellipse((hx-20,hy+60,hx+20,hy+83),fill=(40,24,28),outline=(18,19,23),width=3)
    else:
        d.line((hx-20,hy+75,hx+20,hy+75),fill=(18,19,23),width=6)
    # tiny nose mark only where the expression needs it
    if emotion=="worried":
        d.ellipse((hx-4,hy+33,hx+4,hy+41),fill=(70,65,62))

def current_caption(words,elapsed):
    if not words: return ""
    active=""
    for item in words:
        if item.get("start",0)<=elapsed: active=item.get("text","")
        else: break
    return active.strip()

def draw_overlays(im,story,scene_index,caption,total_scenes):
    d=ImageDraw.Draw(im)
    # Persistent rounded title banner, like the supplied reference clip.
    title=story.get("title","A MYSTERY STORY").replace("THE LIGHTHOUSE THAT WENT SILENT","THE LIGHT THAT WENT SILENT")
    if len(title)>38: title=title[:38]
    _rr(d,(36,58,684,150),(255,255,252),(255,255,252),15,0)
    d.text((360,104),title,font=font(25,False),fill=(24,27,32),anchor="mm")
    # Word-by-word narration subtitle with a bold dark outline.
    if caption:
        f=font(42)
        b=d.textbbox((0,0),caption,font=f,stroke_width=5)
        x=(W-(b[2]-b[0]))//2
        y=935
        d.text((x,y),caption,font=f,fill=(255,255,255),stroke_width=6,stroke_fill=(16,17,21))
    return im


# --- Episode-specific illustrated maritime sets (Mary Celeste) ---
def _mary_gradient(draw, top, bottom):
    for yy in range(H):
        f=yy/max(1,H-1)
        draw.line((0,yy,W,yy),fill=tuple(int(top[i]*(1-f)+bottom[i]*f) for i in range(3)))

def _mary_ship(draw,x,y,scale=1.0,small=False):
    s=scale
    # Wooden hull, two masts, pale sails and rigging.
    draw.polygon([(x-220*s,y),(x+225*s,y),(x+170*s,y+92*s),(x-155*s,y+92*s)],
                 fill=(48,43,43),outline=(18,20,27))
    draw.line((x-190*s,y+25*s,x+190*s,y+25*s),fill=(165,121,77),width=max(3,int(8*s)))
    for k in range(7):
        xx=x-145*s+k*47*s
        draw.ellipse((xx,y+43*s,xx+12*s,y+55*s),fill=(229,191,125))
    masts=[(x-70*s,y-380*s),(x+65*s,y-330*s)]
    for mx,my in masts:
        draw.rectangle((mx-5*s,my,mx+5*s,y+7*s),fill=(40,37,38))
        draw.line((mx,y-12*s,mx-122*s,y+18*s),fill=(38,38,42),width=max(2,int(3*s)))
        draw.line((mx,y-12*s,mx+126*s,y+18*s),fill=(38,38,42),width=max(2,int(3*s)))
    # Tall forward sail and square main sail.
    draw.polygon([(x-70*s,y-360*s),(x-170*s,y-165*s),(x-76*s,y-165*s)],
                 fill=(246,240,218),outline=(32,34,41))
    draw.polygon([(x-57*s,y-335*s),(x+60*s,y-335*s),(x+58*s,y-172*s),(x-57*s,y-172*s)],
                 fill=(250,246,227),outline=(32,34,41))
    draw.polygon([(x+78*s,y-310*s),(x+190*s,y-140*s),(x+80*s,y-150*s)],
                 fill=(236,231,214),outline=(32,34,41))
    draw.line((x-70*s,y-380*s,x-70*s,y+5*s),fill=(36,35,40),width=max(3,int(7*s)))
    draw.line((x+65*s,y-330*s,x+65*s,y+5*s),fill=(36,35,40),width=max(3,int(7*s)))
    for xx in (-70,65):
        draw.line((x+xx*s,y-345*s,x-230*s,y+20*s),fill=(78,72,70),width=max(1,int(2*s)))
        draw.line((x+xx*s,y-345*s,x+230*s,y+20*s),fill=(78,72,70),width=max(1,int(2*s)))
    # Small cabin
    draw.rectangle((x-45*s,y-85*s,x+85*s,y),fill=(194,162,119),outline=(25,28,35),width=max(2,int(4*s)))
    draw.rectangle((x-15*s,y-65*s,x+18*s,y-28*s),fill=(79,132,153),outline=(30,35,42),width=max(1,int(3*s)))

def _mary_custom_background(scene,t):
    setting=scene.get("setting")
    weather=scene.get("weather","still")
    storm=weather=="storm"
    night=weather=="storm"
    im=Image.new("RGB",(W,H)); d=ImageDraw.Draw(im)

    if setting=="ship_deck":
        _mary_gradient(d,(91,160,190),(224,215,184))
        # Distant haze and horizon
        d.ellipse((500,130,610,240),fill=(247,227,177))
        d.rectangle((0,640,W,870),fill=(61,129,151))
        for k in range(12):
            yy=670+k*17
            d.line((0,yy,W,yy+math.sin(t+k)*3),fill=(136,184,190),width=2)
        # Ship's own mast and rigging behind the characters
        d.line((380,120,380,1030),fill=(42,39,39),width=12)
        d.line((380,170,85,900),fill=(52,48,47),width=3)
        d.line((380,170,680,900),fill=(52,48,47),width=3)
        d.polygon([(380,180),(205,670),(380,670)],fill=(245,239,219),outline=(37,38,42))
        d.polygon([(395,250),(570,660),(395,660)],fill=(239,232,210),outline=(37,38,42))
        # Foreground rail and richly colored planked deck
        d.rectangle((0,900,W,H),fill=(139,91,61))
        for xx in range(-220,1000,105):
            d.line((360,900,xx,H),fill=(83,54,43),width=4)
        for yy in (980,1080,1180):
            d.line((0,yy,W,yy),fill=(91,57,43),width=5)
        d.line((0,875,W,875),fill=(37,36,39),width=12)
        for xx in (45,220,500,675):
            d.line((xx,865,xx,1000),fill=(42,39,39),width=10)
        d.line((0,900,W,900),fill=(190,150,105),width=6)

    elif setting=="ship_exterior":
        _mary_gradient(d,(34,50,78) if night else (93,164,193),(111,133,143) if night else (224,213,185))
        for k in range(5):
            xx=(k*175-int(t*8))%900-120
            yy=130+(k%3)*80
            col=(61,72,89) if night else (164,186,190)
            d.ellipse((xx,yy,xx+210,yy+90),fill=col)
            d.ellipse((xx+45,yy-35,xx+150,yy+70),fill=col)
        if night:
            d.ellipse((530,125,620,215),fill=(233,226,196))
        d.rectangle((0,660,W,H),fill=(21,54,74) if storm or night else (57,132,155))
        for k in range(18):
            yy=680+k*32
            pts=[]
            for xx in range(-10,740,14):
                pts.append((xx,yy+math.sin(xx*.025+t*1.5+k)* (10 if storm else 4)))
            d.line(pts,fill=(132,181,188),width=3)
        # The abandoned Mary Celeste, with the second ship distant when foggy.
        _mary_ship(d,365,865,.88)
        if weather=="fog":
            _mary_ship(d,82,790,.30,True)
        if storm:
            for k in range(100):
                xx=(k*73+int(t*260))%W
                yy=(k*117+int(t*390))%H
                d.line((xx,yy,xx-12,yy+30),fill=(190,211,220),width=2)
        if weather=="fog":
            fog=Image.new("RGBA",(W,H),(0,0,0,0)); fd=ImageDraw.Draw(fog)
            for k in range(7):
                yy=360+k*75+math.sin(t*.45+k)*12
                fd.ellipse((-120,yy-35,850,yy+48),fill=(217,224,220,30))
            im=Image.alpha_composite(im.convert("RGBA"),fog.filter(ImageFilter.GaussianBlur(18))).convert("RGB")

    elif setting=="cargo_hold":
        _mary_gradient(d,(91,67,56),(42,40,43))
        d.rectangle((0,100,W,900),fill=(119,79,55))
        for xx in (35,220,500,690):
            d.rectangle((xx,90,xx+26,965),fill=(69,47,39),outline=(28,27,31),width=4)
        d.rectangle((0,920,W,H),fill=(96,62,45))
        for yy in (1010,1120,1210):
            d.line((0,yy,W,yy),fill=(43,34,31),width=5)
        # Cargo barrels: sealed, labelled only by simple bands, no legible text.
        for row,yy in enumerate((450,690,825)):
            for col,xx in enumerate((110,300,500,650)):
                rad=68 if row==0 else 61
                _rr(d,(xx-rad,yy-110,xx+rad,yy+110),(132,84,50),(35,31,31),22,6)
                d.ellipse((xx-rad,yy-112,xx+rad,yy-75),fill=(178,126,77),outline=(35,31,31),width=5)
                d.line((xx-rad+5,yy-50,xx+rad-5,yy-50),fill=(61,46,38),width=9)
                d.line((xx-rad+5,yy+55,xx+rad-5,yy+55),fill=(61,46,38),width=9)
        # Pump housing at the side
        _rr(d,(30,170,215,390),(77,81,81),(28,31,35),18,6)
        d.line((118,205,118,345),fill=(194,194,181),width=13)
        d.line((70,250,170,250),fill=(194,194,181),width=10)
        d.ellipse((98,185,138,225),fill=(210,207,189),outline=(32,35,38),width=4)

    elif setting=="captain_cabin":
        _mary_gradient(d,(117,90,70),(64,49,43))
        # plank walls and porthole looking onto the water
        for yy in (160,310,470,630,790):
            d.line((0,yy,W,yy),fill=(48,39,37),width=7)
        d.ellipse((495,180,675,360),fill=(78,145,165),outline=(34,33,35),width=13)
        d.ellipse((517,202,653,338),outline=(189,160,117),width=6)
        d.line((585,205,585,338),fill=(191,163,120),width=6)
        d.line((505,270,665,270),fill=(191,163,120),width=6)
        # map table and an open logbook
        _rr(d,(75,700,650,890),(105,70,49),(31,28,29),16,7)
        d.rectangle((185,665,545,785),fill=(221,207,169),outline=(45,39,34),width=5)
        d.line((365,672,365,780),fill=(99,73,55),width=4)
        for yy in (700,725,750):
            d.line((210,yy,335,yy+5),fill=(130,105,77),width=3)
            d.line((395,yy,515,yy-4),fill=(130,105,77),width=3)
        # hanging lantern
        d.line((140,90,140,280),fill=(33,30,29),width=7)
        _rr(d,(105,265,175,355),(237,186,93),(39,33,31),10,5)
        d.ellipse((120,280,160,340),fill=(255,226,151))

    elif setting=="gibraltar_court":
        _mary_gradient(d,(150,162,166),(81,87,96))
        # tall arched wall and timber hearing bench
        for xx in (75,290,505):
            d.arc((xx,105,xx+145,420),180,360,fill=(226,218,196),width=18)
            d.rectangle((xx,260,xx+145,760),fill=(126,133,135))
        d.rectangle((0,790,W,H),fill=(110,77,55))
        _rr(d,(55,680,665,940),(93,64,48),(37,32,30),20,7)
        for xx in (120,285,455,600):
            d.line((xx,880,xx,1090),fill=(44,38,36),width=13)
        # case papers
        d.rectangle((190,625,525,775),fill=(232,222,194),outline=(49,41,35),width=5)
        for yy in (655,685,715):
            d.line((215,yy,490,yy+4),fill=(118,101,79),width=3)

    else:
        return None

    # Consistent illustrated vignette
    vignette=Image.new("RGBA",(W,H),(0,0,0,0)); vd=ImageDraw.Draw(vignette)
    vd.rectangle((0,0,W,H),outline=(10,14,25,34),width=42)
    return Image.alpha_composite(im.convert("RGBA"),vignette).convert("RGB")

_PRE_MARY_DRAW_SCENE_BACKGROUND=draw_scene_background
def draw_scene_background(scene,t):
    custom=_mary_custom_background(scene,t)
    if custom is not None:
        return custom
    return _PRE_MARY_DRAW_SCENE_BACKGROUND(scene,t)
