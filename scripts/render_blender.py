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
    def part(label,loc,scale,material,bevel=.12):
        o=cube(label,(x+loc[0],y+loc[1],loc[2]),scale,material,bevel); o.parent=root; o.matrix_parent_inverse=root.matrix_world.inverted(); return o
    # Blocky but polished toy-like Roblox proportions.
    part("torso",(0,0,1.85),(1.05,.55,1.18),shirt,.16)
    limbs=[]
    for side in (-1,1):
        leg=part("leg",(side*.27,0,.62),(.38,.48,1.05),BLUE,.1)
        arm=part("sleeve",(side*.72,0,2.0),(.36,.48,.92),shirt,.14)
        limbs.append((arm,leg,side))
        arm.rotation_euler[1]=side*.08
        part("hand",(side*.73,-.015,1.48),(.29,.34,.3),SKIN,.12)
        # expressive eyes, brows and cheeks on the front face
        sphere("eye",(x+side*.19,y-.293,2.78),(.075,.035,.09),WHITE).parent=root
        sphere("pupil",(x+side*.19,y-.326,2.77),(.035,.02,.05),DARK).parent=root
        brow=cube("eyebrow",(x+side*.19,y-.31,2.98),(.22,.045,.055),DARK,.025); brow.parent=root
    head=part("head",(0,-.015,2.72),(.92,.72,.92),SKIN,.18)
    # Mouth as a simple emotion-specific 3D mark
    if mood in ("shock","surprised"):
        sphere("open mouth",(x,y-.39,2.48),(.105,.035,.15),DARK).parent=root
    elif mood=="happy":
        sphere("smile",(x,y-.385,2.48),(.16,.035,.055),RED).parent=root
    else:
        mouth=cube("mouth",(x,y-.385,2.48),(.2,.035,.045),DARK,.02); mouth.parent=root
    # Hair cap and side locks
    hair=mat("hair_"+str(idx),(.055,.035,.025) if idx%2==0 else (.22,.1,.035))
    part("hair",(0,.005,3.2),(.98,.74,.2),hair,.12)
    # Character motion: breathing bob + alternating arm and leg swing.
    end=max(2,int(duration*FPS)); mid=max(2,end//2)
    for f,bob in ((1,0),(mid,.055),(end,0)):
        root.location.z=bob; root.keyframe_insert(data_path="location",frame=f)
    for arm,leg,side in limbs:
        for f,phase in ((1,0),(mid,side*.24),(end,0)):
            arm.rotation_euler[1]=side*.08+phase
            arm.keyframe_insert(data_path="rotation_euler",frame=f)
            leg.rotation_euler[1]=-phase*.55
            leg.keyframe_insert(data_path="rotation_euler",frame=f)
    if root.animation_data and root.animation_data.action:
        for fc in root.animation_data.action.fcurves:
            for k in fc.keyframe_points:k.interpolation='SINE'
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
