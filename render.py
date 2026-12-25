import json, math, random, subprocess, asyncio, sys, os
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=720,1280,30
TEST='--test' in sys.argv
S=json.load(open('story.json'))
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n): return ImageFont.truetype(FONT,n)
SKIN=(240,200,165)
# name: shirt, legs, hair, hat
CHARS={'mail':((110,160,220),(50,70,130),(90,55,35),'cap'),'granny':((165,120,200),(130,95,165),(225,225,232),'bun'),
'rich':((35,35,45),(30,30,38),(235,200,95),'top'),'rich_bald':((35,35,45),(30,30,38),None,None),
'cop':((45,80,190),(35,55,130),(70,40,30),'cap'),'a':((210,75,80),(80,90,120),(80,50,30),'hair'),
'b':((120,190,110),(120,100,80),(200,110,50),'hair'),'c':((245,160,60),(90,90,110),(35,30,30),'bun'),
'd':((230,210,90),(70,80,100),(120,80,40),'hair'),'e':((240,140,180),(100,80,120),(240,210,120),'hair')}

def box(out,x,y,z,w,h,d,col,face=None):
    x0,x1,y0,y1,z0,z1=x-w/2,x+w/2,y,y+h,z-d/2,z+d/2
    F=[([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],(0,0,-1)),
       ([(x1,y0,z1),(x0,y0,z1),(x0,y1,z1),(x1,y1,z1)],(0,0,1)),
       ([(x0,y0,z1),(x0,y0,z0),(x0,y1,z0),(x0,y1,z1)],(-1,0,0)),
       ([(x1,y0,z0),(x1,y0,z1),(x1,y1,z1),(x1,y1,z0)],(1,0,0)),
       ([(x0,y1,z0),(x1,y1,z0),(x1,y1,z1),(x0,y1,z1)],(0,1,0))]
    for i,(p,n) in enumerate(F): out.append((p,n,col,face if i==0 else None))

def person(o,name,x,z,mood,t,i):
    shirt,legs,hair,hat=CHARS[name]
    b=abs(math.sin(t*5+i))*0.06
    for s in (-1,1):
        box(o,x+s*0.27,0,z,0.48,1.0,0.5,legs)
        up=0.9 if mood in('happy','angry') and math.sin(t*7+i)>0 else 0
        box(o,x+s*0.83,1.05+b+up,z,0.42,1.05,0.45,shirt)
        box(o,x+s*0.83,0.82+b+up if not up else 2.1+b+up,z,0.36,0.25,0.4,SKIN)
    box(o,x,1.0+b,z,1.15,1.2,0.62,shirt)
    box(o,x,2.22+b,z,1.0,0.95,0.85,SKIN,face=(x,2.695+b,z-0.43,mood,t))
    if hair: box(o,x,3.17+b,z+0.03,1.08,0.24,0.92,hair)
    if hat=='top': box(o,x,3.41+b,z,1.15,0.1,1.0,(20,20,26)); box(o,x,3.51+b,z,0.75,0.75,0.7,(20,20,26))
    if hat=='cap': box(o,x,3.4+b,z,1.0,0.35,0.85,shirt); box(o,x,3.4+b,z-0.5,0.7,0.08,0.3,(25,30,60))
    if hat=='bun': box(o,x,3.41+b,z+0.1,0.5,0.4,0.5,hair)

def scene_boxes(sc,t):
    o=[]; st=sc['set']
    if st=='town':
        for i,x in enumerate((-8,-3,2.5,8)):
            c=[(235,220,190),(190,170,215),(175,215,190),(240,190,170)][i]
            box(o,x,0,13,4,3.6,3,c); box(o,x,3.6,13,4.4,0.6,3.4,(165,70,60)); box(o,x,4.2,13,2.8,0.6,2.4,(165,70,60))
            box(o,x-0.9,1.7,11.45,0.9,0.9,0.05,(150,200,235)); box(o,x+0.9,0,11.45,0.9,1.8,0.05,(120,75,50))
    if st in('mansion','gate'):
        box(o,0,0,12,11,5,3,(242,242,238)); box(o,0,5,12,11.6,0.5,3.4,(70,90,150))
        for x in (-4,-2,2,4):
            for y in (1,3): box(o,x,y,10.45,1,1.2,0.05,(100,140,200))
        box(o,0,0,10.45,1.5,2.4,0.05,(120,75,50))
    if st=='gate':
        for i in range(-9,10): box(o,i*0.65,0,3.8,0.12,3.6,0.12,(230,190,60))
        for y in (0.6,3.2): box(o,0,y,3.8,12,0.14,0.14,(230,190,60))
    if st=='jail':
        box(o,0,0,4,14,9,0.4,(150,150,155)); box(o,2,0,2.5,2.5,0.7,1.2,(100,100,110))
        for i in range(-6,7): box(o,i*0.7,0,-1.6,0.1,7,0.1,(75,78,85))
    for k,p in enumerate(sc.get('props',[])):
        if p=='fan':
            fx=-1.2 if st=='gate' else 0
            fz=1.5 if st=='gate' else 0
            box(o,fx,0,fz,1.2,0.2,0.8,(90,90,100)); box(o,fx,0.2,fz,0.18,1.8,0.18,(90,90,100))
            for j in range(4):
                a=t*9+j*math.pi/2
                for r in (0.35,0.65,0.95):
                    box(o,fx+math.cos(a)*r,2.3+math.sin(a)*r-0.17,fz-0.15-j*0.001,0.34,0.34,0.08,(90,200,230))
            box(o,fx,2.14,fz-0.25,0.32,0.32,0.1,(240,240,245))
        if p=='dog':
            x,z,br=1.0,0.5,(150,95,55)
            for a in (-0.45,0.45):
                for c in (-0.3,0.5): box(o,x+a,0,z+c,0.3,0.6,0.3,br)
            box(o,x,0.6,z+0.1,1.3,0.8,1.3,br)
            box(o,x,1.2,z-0.55,1.0,0.9,0.8,br,face=(x,1.7,z-0.96,'angry',t))
            box(o,x,1.25,z-1.08,0.55,0.35,0.3,(205,160,110)); box(o,x,1.5,z-1.25,0.22,0.16,0.1,(30,25,25))
            for a in (-0.6,0.6): box(o,x+a,1.5,z-0.5,0.22,0.65,0.3,(95,55,35))
    for i,(n,x,z,m) in enumerate(sc['cast']): person(o,n,x,z,m,t,i)
    if sc.get('sign'):
        box(o,-1.8,0,0,0.2,2,0.2,(120,80,45)); box(o,1.8,0,0,0.2,2,0.2,(120,80,45)); box(o,0,1.8,0,4.4,2.2,0.2,(245,240,225))
    return o

def camera(sc,p,t):
    s=sc['shot']; e=p*p*(3-2*p)
    cam,tg={'wide':((-1+2*e,3.4,-10+e),(0,2,1)),'push':((0,3,-9+3.5*e),(0,2.2,0)),
     'close':((0.8-0.6*e,3,-4.8+0.6*e),(0,2.55,0)),'close_sign':((0,3,-8.5+2*e),(0,2.7,0)),
     'pan':((-4+8*e,3.6,-9),(0,1.8,1)),'shake':((random.uniform(-.12,.12),3+random.uniform(-.1,.1),-6.5),(0,2.3,0))}[s]
    return cam,tg

def frame(sc,p,t,word):
    night=sc.get('night'); k=0.45 if night else 1.0
    def tint(c,f=1.0): return tuple(min(255,int(v*f*k+(25 if night and i==2 else 0))) for i,v in enumerate(c))
    cam,tg=camera(sc,p,t)
    dx,dy,dz=[tg[i]-cam[i] for i in range(3)]
    yaw=math.atan2(dx,dz); pit=math.atan2(dy,math.hypot(dx,dz)); f=W*1.45
    def view(v):
        x,y,z=[v[i]-cam[i] for i in range(3)]
        x,z=x*math.cos(yaw)-z*math.sin(yaw), x*math.sin(yaw)+z*math.cos(yaw)
        y,z=y*math.cos(pit)-z*math.sin(pit), y*math.sin(pit)+z*math.cos(pit)
        return x,y,z
    def proj(v): x,y,z=view(v); z=max(z,0.2); return (W/2+f*x/z, H/2-f*y/z)
    img=Image.new('RGB',(W,H)); d=ImageDraw.Draw(img)
    for y in range(0,H,8):
        a=y/H; d.rectangle([0,y,W,y+8],fill=tint((int(115+90*a),int(160+60*a),215)))
    hz=H/2+f*math.tan(pit)
    d.rectangle([0,hz,W,H],fill=tint((120,175,85) if sc['set']!='jail' else (110,110,115)))
    if sc['set']=='town': d.polygon([proj(v) for v in [(-4,0,-4),(4,0,-4),(4,0,11),(-4,0,11)]],fill=tint((185,185,190)))
    for x,z,m,_ in [(c[1],c[2],0,0) for c in sc['cast']]:
        d.polygon([proj((x+math.cos(a/12*6.28),0.01,z+0.6*math.sin(a/12*6.28))) for a in range(12)],fill=tint((95,115,95)))
    faces=[]
    for pts,n,col,face in scene_boxes(sc,t):
        c=[sum(v[i] for v in pts)/4 for i in range(3)]
        if sum(n[i]*(cam[i]-c[i]) for i in range(3))<=0: continue
        vc=view(c)
        if vc[2]>0.3: faces.append((math.dist(c,cam),pts,n,col,face))
    faces.sort(key=lambda a:-a[0])
    for _,pts,n,col,face in faces:
        shade=1.05 if n[1] else (0.98 if n[2] else 0.74)
        q=[proj(v) for v in pts]
        d.polygon(q,fill=tint(col,shade),outline=tint(col,shade*0.82))
        if face: draw_face(d,proj,face)
    if sc.get('sign'):
        a,b=sc['sign'].split('|')
        for txt,y,c in ((a,3.45,(30,30,35)),(b,2.6,(190,40,40))):
            x,yy=proj((0,y,-0.12)); wid=abs(proj((2,y,-0.12))[0]-proj((-2,y,-0.12))[0])
            d.text((x,yy),txt,font=font(max(10,int(wid*0.12))),fill=c,anchor='mm')
    fx=sc.get('fx'); r=random.Random(7)
    for i in range(28 if fx else 0):
        x,y=r.randrange(W),r.randrange(H)
        if fx=='stars' and math.sin(t*6+i)>0: d.text((x,y),'★',font=font(34),fill=(255,250,200),anchor='mm')
        if fx=='heat' and i<14:
            y=(y-t*120)%H
            d.line([(x+14*math.sin(j+t*5),y+j*18) for j in range(5)],fill=(255,150,70),width=5)
        if fx=='wind':
            x=(x+t*1400)%W; d.line([(x,y),(x+110,y)],fill=(245,250,255),width=6)
    if word: d.text((W/2,H*0.56),word,font=font(58),fill='white',stroke_width=6,stroke_fill='black',anchor='mm')
    return img

def draw_face(d,proj,face):
    x,y,z,mood,t=face
    def P(a,b): return proj((x+a,y+b,z))
    u=abs(P(0.1,0)[0]-P(0,0)[0]); ink=(35,25,25); lw=max(2,int(u*0.35))
    def dot(a,b,rx,ry,c):
        cx,cy=P(a,b); d.ellipse([cx-rx*u,cy-ry*u,cx+rx*u,cy+ry*u],fill=c)
    blink=(t%3)<0.12
    for s in (-1,1):
        dot(s*0.21,0.07,0.65,0.15 if blink else 0.85,ink)
        if not blink: dot(s*0.21-0.02,0.1,0.2,0.25,(255,255,255))
        tilt={'angry':-0.08,'sad':0.07,'cry':0.09}.get(mood,0)
        d.line([P(s*0.12,0.24+tilt),P(s*0.32,0.24-tilt)],fill=ink,width=lw)
        if mood=='cry': dot(s*0.24,-0.1-(t*0.9%0.25),0.4,0.7,(90,185,255))
    talk=abs(math.sin(t*11))
    if mood=='shock': dot(0,-0.24,0.8,0.8+talk*0.5,(120,30,35))
    elif mood=='happy': d.chord([*P(-0.19,-0.06),*P(0.19,-0.36)],0,180,fill=(150,40,45),outline=ink)
    else: d.line([P(-0.17,-0.29),P(-0.06,-0.22),P(0.06,-0.22),P(0.17,-0.29)],fill=ink,width=lw)

async def speak(text,path):
    import edge_tts
    words=[]
    c=edge_tts.Communicate(text,S['voice'],rate='+0%',boundary='WordBoundary')
    with open(path,'wb') as a:
        async for m in c.stream():
            if m['type']=='audio': a.write(m['data'])
            elif m['type']=='WordBoundary': words.append((m['offset']/1e7,m['text']))
    return words

def run(*a): subprocess.run(['ffmpeg','-v','error','-y',*a],check=True)
os.makedirs('tmp',exist_ok=True); clips=[]
for i,sc in enumerate(S['scenes']):
    wav=f'tmp/{i}.wav'
    if '--audio-segments' in sys.argv:
        meta=json.load(open('tmp/scene_words.json'))[i]
        words=[(item[0],item[1]) for item in meta['words']]
        run('-ss',str(meta['start']),'-t',str(meta['end']-meta['start']),'-i','Roblox 1.mp3','-af','apad=pad_dur=0.25','-ar','44100','-ac','2',wav)
        dur=max(0.1,(os.path.getsize(wav)-44)/(44100*4))
    elif TEST:
        ws=sc['text'].split(); words=[(j*0.36,w) for j,w in enumerate(ws)]; dur=len(ws)*0.36+0.3
    else:
        words=asyncio.run(speak(sc['text'],f'tmp/{i}.mp3'))
        run('-i',f'tmp/{i}.mp3','-af','apad=pad_dur=0.25','-ar','44100','-ac','2',wav)
        dur=(os.path.getsize(wav)-44)/(44100*4)
    if TEST and '--stills' in sys.argv:
        frame(sc,0.5,1.3,words[len(words)//2][1]).resize((270,480)).save(f'tmp/still{i:02d}.png'); continue
    n=max(1,round(dur*FPS)); out=f'tmp/{i}.mp4'
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-']
    cmd+=(['-f','lavfi','-i','anullsrc=r=44100:cl=stereo'] if TEST else ['-i',wav])
    cmd+=['-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-shortest',out]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for k in range(n):
        t=k/FPS; word=''
        for start,w in words:
            if start<=t: word=w.strip('.,!?')
        p.stdin.write(frame(sc,k/n,t,word).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit('ffmpeg failed')
    clips.append(out); print('scene',i+1,'done',flush=True)
if clips:
    open('tmp/list.txt','w').write(''.join(f"file '{os.path.basename(c)}'\n" for c in clips))
    run('-f','concat','-safe','0','-i','tmp/list.txt','-c','copy','video.mp4')
