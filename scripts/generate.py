import asyncio
import json
import subprocess
from pathlib import Path
import edge_tts

ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT/"tmp"
VOICE="en-US-AndrewNeural"

def duration(path):
    result=subprocess.run(
        ["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],
        check=True,capture_output=True,text=True
    )
    return max(.1,float(result.stdout.strip()))

async def synthesize(text,voice,output):
    events=[]
    communicate=edge_tts.Communicate(text,voice,rate="-4%",pitch="-2Hz",boundary="WordBoundary")
    with output.open("wb") as audio:
        async for message in communicate.stream():
            if message["type"]=="audio": audio.write(message["data"])
            elif message["type"]=="WordBoundary":
                events.append({"start":message["offset"]/10_000_000,"text":message["text"]})
    if not output.exists() or output.stat().st_size<1024:
        raise RuntimeError(f"Narration audio was not generated: {text[:50]}")
    return events

def main():
    TMP.mkdir(exist_ok=True)
    story=json.loads((ROOT/"story.json").read_text(encoding="utf-8"))
    voice=story.get("voice",VOICE)
    script_text="\n\n".join(scene["narration"] for scene in story["scenes"])
    source_lines=[f"- {s['name']}: {s['url']}" for s in story.get("sources",[])]
    if source_lines: script_text+="\n\nSOURCES\n"+"\n".join(source_lines)
    (ROOT/"story_script.txt").write_text(script_text,encoding="utf-8")

    prepared=[]
    for index,scene in enumerate(story["scenes"]):
        narration=scene.get("narration","").strip()
        if not narration: raise ValueError(f"Scene {index+1} has no narration")
        audio=TMP/f"voice_{index:02d}.mp3"
        print(f"Creating narration {index+1}/{len(story['scenes'])}",flush=True)
        words=asyncio.run(synthesize(narration,voice,audio))
        prepared.append({"audio":str(audio),"duration":duration(audio),"words":words,"scene":scene})
    from render_2d import render_video
    render_video(story,prepared,TMP)
    print("Created video.mp4",flush=True)

if __name__=="__main__":
    main()
