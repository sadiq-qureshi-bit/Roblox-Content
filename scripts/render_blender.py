import bpy, math, json, os, subprocess, shutil
from mathutils import Vector
from pathlib import Path

ROOT = Path.cwd()
TMP = ROOT / "tmp"
TMP.mkdir(exist_ok=True)
W, H, FPS = 720, 1280, 24
STORY = json.loads((ROOT / "story.json").read_text())
META = json.loads((TMP / "scene_words.json").read_text())
AUDIO = ROOT / "Roblox 1.mp3"

def mat(name, color, metallic=0.0, rough=0.7):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF"); p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Metallic"].default_value=metallic; p.inputs["Roughness"].default_value=rough
    return m

SKIN=mat("warm skin",(0.78,.53,.36)); DARK=mat("deep ink",(.025,.035,.055))
WHITE=mat("eye white",(.95,.96,1)); GOLD=mat("warm brass",(.78,.48,.12),.72,.28)
BLUE=mat("denim blue",(.055,.13,.32)); RED=mat("brick red",(.55,.055,.06))
GREEN=mat("grass",(.08,.22,.13)); SKY=mat("twilight sky",(.025,.055,.11))
WOOD=mat("aged wood",(.19,.085,.045)); STONE=mat("stone",(.19,.22,.27))
PALETTE=[mat("shirt crimson",(.56,.07,.08)),mat("shirt teal",(.035,.28,.31)),
mat("shirt ochre",(.72,.32,.045)),mat("shirt violet",(.25,.13,.4)),mat("shirt slate",(.12,.2,.3))]

def cube(name, loc, scale, material, bevel=.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name
    o.dimensions=scale; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if material:o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("soft rounded edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("weighted corner normals","WEIGHTED_NORMAL")
    return o

def sphere(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(material)
    bpy.ops.object.shade_smooth(); return o

def aim(obj, point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()

def light(name, loc, energy, color, size, target=(0,0,1)):
    bpy.ops.object.light_add(type='AREA', location=loc); l=bpy.context.object; l.name=name
    l.data.energy=energy; l.data.color=color; l.data.shape='DISK'; l.data.size=size; aim(l,target)

def clear():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes,bpy.data.curves,bpy.data.cameras,bpy.data.lights):
        pass

def setup_world(night=False):
    sc=bpy.context.scene
    sc.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version >= (4,2,0) else 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples=32
    sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'; sc.render.film_transparent=False
    sc.view_settings.view_transform='AgX'
    sc.world.color=(.025,.03,.05)
    light("large warm key",(-6,-8,10),1450,(1.0,.76,.56),7)
    light("cool fill",(7,-4,6),900,(.42,.65,1.0),6)
    light("rim light",(0,5,8),1800,(1.0,.42,.18),5)

def character(name, x, y, mood, idx, duration):
    shirt=PALETTE[idx%len(PALETTE)]
    root=bpy.data.objects.new("CharacterRoot_"+name,None); bpy.context.collection.objects.link(root); root.location=(x,y,0)
    hairmat=mat("hair_detail_"+str(idx),(.035,.025,.02) if idx%2==0 else (.24,.105,.035))
    shoe=mat("shoe_"+str(idx),(.025,.03,.045))
    trim=mat("trim_"+str(idx),(.82,.62,.27),.25,.4)
    def attach(o):
        o.parent=root
        o.matrix_parent_inverse=root.matrix_world.inverted()
        return o
    def part(label,loc,scale,material,bevel=.12):
        return attach(cube(label,(x+loc[0],y+loc[1],loc[2]),scale,material,bevel))
    def orb(label,loc,scale,material):
        o=sphere(label,(x+loc[0],y+loc[1],loc[2]),scale,material)
        return attach(o)
    # Tailored torso, neck and head with rounded silhouettes.
    part("jacket torso",(0,0,1.82),(1.02,.58,1.18),shirt,.20)
    part("shirt collar",(0,-.315,2.34),(.38,.07,.18),WHITE,.055)
    part("neck",(0,-.01,2.48),(.34,.34,.34),SKIN,.10)
    head=orb("sculpted head",(0,-.015,2.93),(.53,.46,.59),SKIN)
    # Ears and carefully aligned facial features, all parented in character space.
    for side in (-1,1):
        orb("ear",(side*.51,-.015,2.94),(.13,.15,.19),SKIN)
        orb("eye white",(side*.205,-.438,3.04),(.105,.055,.13),WHITE)
        orb("pupil",(side*.205,-.488,3.035),(.047,.025,.07),DARK)
        brow=part("expressive eyebrow",(side*.205,-.455,3.235),(.22,.055,.065),hairmat,.025)
        brow.rotation_euler[1]=(-.20 if mood in ("sad","shock") else .08)*side
    if mood in ("shock","surprised"):
        orb("open mouth",(0,-.475,2.72),(.105,.045,.145),DARK)
    elif mood=="happy":
        orb("smile",(0,-.47,2.73),(.17,.04,.065),RED)
    else:
        mouth=part("mouth",(0,-.47,2.72),(.19,.045,.045),DARK,.02)
        if mood=="sad": mouth.rotation_euler[1]=math.pi
    # Hair cap, fringe and side locks.
    orb("hair cap",(0,.005,3.42),(.55,.48,.23),hairmat)
    part("hair fringe",(0,-.405,3.30),(.72,.12,.17),hairmat,.09)
    for side in (-1,1):
        orb("side hair",(side*.46,-.02,3.12),(.13,.25,.32),hairmat)
    # Clothing details: seams, buttons, belt, pockets and cuffs.
    part("jacket seam",(0,-.302,1.86),(.035,.025,.88),trim,.01)
    for z in (2.12,1.88,1.64):
        orb("jacket button",(0,-.34,z),(.035,.025,.035),GOLD)
    for side in (-1,1):
        part("pocket",(side*.29,-.315,1.88),(.22,.035,.23),shirt,.035)
        part("cuff",(side*.72,-.01,1.42),(.34,.48,.16),trim,.06)
    part("belt",(0,-.01,1.20),(.88,.52,.12),DARK,.035)
    part("belt buckle",(0,-.285,1.20),(.15,.035,.12),GOLD,.02)
    # Rounded articulated arms and legs, with shoes for a cleaner silhouette.
    limbs=[]
    for side in (-1,1):
        arm=orb("upper arm",(side*.70,0,1.98),(.23,.27,.57),shirt)
        fore=orb("forearm",(side*.72,-.015,1.52),(.19,.22,.38),shirt)
        hand=orb("hand",(side*.72,-.035,1.20),(.17,.18,.18),SKIN)
        leg=orb("trouser leg",(side*.25,0,.62),(.23,.27,.62),BLUE)
        orb("shoe",(side*.25,-.10,.16),(.27,.42,.18),shoe)
        limbs.append((arm,leg,side))
    # Smooth idle motion plus clear alternating limb swing.
    end=max(2,int(duration*FPS)); mid=max(2,end//2)
    for f,bob in ((1,0),(mid,.035),(end,0)):
        root.location.z=bob; root.keyframe_insert(data_path="location",frame=f)
    for arm,leg,side in limbs:
        for f,phase in ((1,0),(mid,side*.30),(end,0)):
            arm.rotation_euler[1]=side*.04+phase
            arm.keyframe_insert(data_path="rotation_euler",frame=f)
            leg.rotation_euler[1]=-phase*.45
            leg.keyframe_insert(data_path="rotation_euler",frame=f)
    if root.animation_data and root.animation_data.action:
        for fc in root.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='BEZIER'
    return root

def environment(kind):
    cube("ground",(0,2,-.25),(22,32,.5),GREEN if kind!='jail' else STONE,.05)
    if kind in ("town","gate","mansion"):
        for i,x in enumerate((-7,7)):
            wall=mat("house wall "+str(i),(.36,.39,.48) if i else (.54,.42,.31))
            cube("storybook house",(x,7,2.2),(5,3.5,4.4),wall,.12)
            roof=mat("roof "+str(i),(.18,.055,.05) if i else (.12,.16,.25))
            cube("roof",(x,7,4.55),(5.5,3.9,.45),roof,.12)
            for wx in (-1.1,1.1): cube("lit window",(x+wx,5.23,2.7),(.72,.08,.9),GOLD,.04)
    if kind in ("mansion","gate"):
        cube("estate entrance",(0,7,2.1),(8,.7,4.2),mat("ivory facade",(.68,.65,.56)),.15)
        cube("estate roof",(0,7,4.35),(8.5,1,.4),GOLD,.12)
    if kind=="gate":
        for xx in [i*.48-3.2 for i in range(14)]:
            cube("gold gate bar",(xx,2.5,1.7),(.09,.18,3.4),GOLD,.025)
        cube("gate crossbar",(0,2.5,3.25),(6.8,.18,.13),GOLD,.03)
    if kind=="jail":
        for xx in [i*.6-3 for i in range(11)]:
            cube("cell bar",(xx,1.2,2),(.08,.12,4),STONE,.02)
        cube("cell roof",(0,1.2,4),(6.3,.15,.12),STONE,.02)
    # Practical set dressing: street lamps and cinematic pools of light.
    for xx in (-8,8):
        cube("lamp post",(xx,0,2.1),(.12,.12,4.2),DARK,.03)
        sphere("lamp glow",(xx,-.03,4.25),(.22,.22,.22),GOLD)

def add_camera(shot, duration):
    bpy.ops.object.camera_add(location=(0,-13,5.2)); cam=bpy.context.object; bpy.context.scene.camera=cam
    target=(0,1.5,1.7); aim(cam,target)
    cam.data.lens=48
    cam.data.dof.focus_distance=13; cam.data.dof.aperture_fstop=6
    end=cam.location.copy()
    if shot in ("close","push","close_sign"): end.y=-9.2; end.z=4.5
    elif shot=="wide": end.x=2.2; end.y=-16
    elif shot=="pan": end.x=3.0
    cam.keyframe_insert(data_path="location",frame=1)
    cam.location=end; cam.keyframe_insert(data_path="location",frame=max(2,int(duration*FPS)))
    for fc in cam.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='BEZIER'
    return cam

def render_scene(sc, idx, meta):
    clear()
    duration=max(.5,meta["end"]-meta["start"])
    scene=bpy.context.scene
    scene.frame_start=1; scene.frame_end=max(2,round(duration*FPS))
    setup_world(sc.get("night",False))
    environment(sc.get("set","town"))
    cast=sc.get("cast",[])
    for j,item in enumerate(cast):
        name,x,y,mood=item
        character(name,float(x),float(y),mood,j,duration)
    # Scene-specific cinematic atmosphere
    if sc.get("night"):
        scene.world.color=(.006,.012,.04)
    add_camera(sc.get("shot","wide"),duration)
    scene.render.filepath=str(TMP/f"frame_{idx:03d}_")
    scene.render.image_settings.file_format='PNG'
    scene.render.resolution_percentage=85
    scene.render.fps=FPS
    bpy.ops.render.render(animation=True)
    # Encode this scene and attach the matching original narration interval.
    frames=TMP/f"frame_{idx:03d}_"
    silent=TMP/f"scene_{idx:03d}.mp4"
    pattern=str(TMP/f"frame_{idx:03d}_%04d.png")
    subprocess.run(["ffmpeg","-v","error","-y","-framerate",str(FPS),"-i",pattern,
      "-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",str(silent)],check=True)
    audio=TMP/f"audio_{idx:03d}.m4a"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",str(meta["start"]),"-t",str(duration),
      "-i",str(AUDIO),"-af","apad=pad_dur=0.2","-c:a","aac","-b:a","160k",str(audio)],check=True)
    final=TMP/f"clip_{idx:03d}.mp4"
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(silent),"-i",str(audio),
      "-map","0:v:0","-map","1:a:0","-shortest","-c:v","copy","-c:a","aac",str(final)],check=True)
    for p in TMP.glob(f"frame_{idx:03d}_*.png"): p.unlink()
    silent.unlink(missing_ok=True); audio.unlink(missing_ok=True)

for i, sc in enumerate(STORY["scenes"]):
    print(f"Rendering 3D scene {i+1}/{len(STORY['scenes'])}",flush=True)
    render_scene(sc,i,META[i])

lst=TMP/"concat.txt"
lst.write_text("".join(f"file '{(TMP/f'clip_{i:03d}.mp4').as_posix()}'\n" for i in range(len(STORY["scenes"]))))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(lst),
  "-c","copy","-movflags","+faststart","video.mp4"],check=True)
print("Created video.mp4",flush=True)
