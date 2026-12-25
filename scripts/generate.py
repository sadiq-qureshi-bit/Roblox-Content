import json, os, re, subprocess, sys
from faster_whisper import WhisperModel

AUDIO = "Roblox 1.mp3"
os.makedirs("tmp", exist_ok=True)

# Transcribe the narration with word-level timestamps.
model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
segments, info = model.transcribe(AUDIO, word_timestamps=True, vad_filter=True)
words = []
for seg in segments:
    for w in (seg.words or []):
        token = (w.word or "").strip()
        if token:
            words.append({"start": float(w.start), "end": float(w.end), "text": token})

if not words:
    raise SystemExit("No speech could be transcribed from Roblox 1.mp3")

# Build short scene groups, ending at sentence punctuation or after ~7 seconds.
groups, current = [], []
start = words[0]["start"]
for w in words:
    if current and (w["end"] - start >= 7.0 or re.search(r"[.!?][\"']?$", current[-1]["text"])):
        groups.append(current)
        current = []
        start = w["start"]
    current.append(w)
if current:
    groups.append(current)

# Limit the scene count while retaining the complete narration.
while len(groups) > 18:
    idx = min(range(len(groups)-1), key=lambda i: (groups[i][-1]["end"]-groups[i][0]["start"]) + (groups[i+1][-1]["end"]-groups[i+1][0]["start"]))
    groups[idx] += groups.pop(idx+1)

def visual(text, i):
    t = text.lower()
    if any(k in t for k in ["jail", "prison", "cell", "locked up", "arrest"]):
        setting, shot = "jail", "push"
    elif any(k in t for k in ["house", "mansion", "home", "room", "inside"]):
        setting, shot = "mansion", "close"
    elif any(k in t for k in ["gate", "entrance", "outside", "street", "town", "village", "city"]):
        setting, shot = "gate", "wide"
    else:
        setting, shot = ("town" if i % 3 else "mansion"), ("pan" if i % 2 else "push")
    mood = "shock" if any(k in t for k in ["suddenly", "strange", "mystery", "disappeared", "missing", "secret"]) else "sad"
    if any(k in t for k in ["happy", "smiled", "celebrated"]): mood = "happy"
    if any(k in t for k in ["angry", "shouted", "fight"]): mood = "angry"
    cast = [["a", 0, 0, mood]]
    if any(k in t for k in ["police", "officer", "detective"]):
        cast = [["cop", 0, 0, mood], ["a", 2.2, 0.5, "shock"]]
    elif any(k in t for k in ["man", "boy", "he", "his"]):
        cast = [["mail", 0, 0, mood]]
    elif any(k in t for k in ["woman", "girl", "she", "her"]):
        cast = [["granny", 0, 0, mood]]
    return {"text": text, "set": setting, "cast": cast, "shot": shot, "night": any(k in t for k in ["night", "midnight", "dark"])}

scenes, word_meta = [], []
for i, group in enumerate(groups):
    text = " ".join(w["text"] for w in group).strip()
    scenes.append(visual(text, i))
    base = group[0]["start"]
    word_meta.append({
        "start": max(0.0, base - 0.08),
        "end": group[-1]["end"] + 0.15,
        "words": [[max(0.0, w["start"] - base), w["text"]] for w in group]
    })

story = {"title": "Real Mystery Story", "voice": "en-US-AndrewNeural", "scenes": scenes}
with open("story.json", "w", encoding="utf-8") as f:
    json.dump(story, f, ensure_ascii=False, indent=2)
with open("tmp/scene_words.json", "w", encoding="utf-8") as f:
    json.dump(word_meta, f)

# Render with the repository's existing block-character renderer and original narration.
subprocess.run([sys.executable, "render.py", "--audio-segments"], check=True)
