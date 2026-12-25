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
                sprite=layer.crop((int(cx-112),int(feet-300),int(cx+112),int(feet+20)))
                factor=1.32
                sprite=sprite.resize((int(sprite.width*factor),int(sprite.height*factor)),Image.Resampling.LANCZOS)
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
