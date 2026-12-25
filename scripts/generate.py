import asyncio
import json
import os
import subprocess
from pathlib import Path
import edge_tts

ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT/"tmp"
VOICE_CANDIDATES=["en-US-AndrewNeural","en-US-GuyNeural","en-US-ChristopherNeural"]

def duration(path):
    result=subprocess.run(
        ["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",str(path)],
        check=True,capture_output=True,text=True
    )
    return max(.1,float(result.stdout.strip()))

async def synthesize(text,voices,output):
    last_error=None
    for voice in voices:
        for attempt in range(4):
            events=[]
            try:
                communicate=edge_tts.Communicate(text,voice,rate="-4%",pitch="-2Hz",boundary="WordBoundary")
                with output.open("wb") as audio:
                    async for message in communicate.stream():
                        if message["type"]=="audio": audio.write(message["data"])
                        elif message["type"]=="WordBoundary":
                            events.append({"start":message["offset"]/10_000_000,"text":message["text"]})
                if output.exists() and output.stat().st_size>1024:
                    return events
                raise RuntimeError("TTS returned an empty audio file")
            except Exception as exc:
                last_error=exc
                output.unlink(missing_ok=True)
                wait=2*(attempt+1)
                print(f"TTS attempt {attempt+1}/4 failed for {voice}: {exc}; retrying in {wait}s",flush=True)
                await asyncio.sleep(wait)
    raise RuntimeError(f"All narration voices failed. Last error: {last_error}")

def main():
    TMP.mkdir(exist_ok=True)
    story=json.loads((ROOT/"story.json").read_text(encoding="utf-8"))
    voices=[story.get("voice",VOICE_CANDIDATES[0])]+[v for v in VOICE_CANDIDATES if v!=story.get("voice",VOICE_CANDIDATES[0])]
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
        words=asyncio.run(synthesize(narration,voices,audio))
        prepared.append({"audio":str(audio),"duration":duration(audio),"words":words,"scene":scene})
    from render_2d import render_video
    render_video(story,prepared,TMP)
    from audio_design import create_original_soundtrack
    score=TMP/"original_soundtrack.wav"
    create_original_soundtrack(story,prepared,score)
    mixed=ROOT/"video_with_original_audio.mp4"
    subprocess.run([
        "ffmpeg","-v","error","-y","-i",str(ROOT/"video.mp4"),"-i",str(score),
        "-filter_complex","[0:a]volume=1.0[voice];[1:a]volume=1.0[score];[voice][score]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[a]",
        "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(mixed)
    ],check=True)
    os.replace(mixed,ROOT/"video.mp4")
    print("Created video.mp4 with original narration, score and scene Foley",flush=True)

if __name__=="__main__":
    main()
