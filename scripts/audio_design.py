import math
import wave
from pathlib import Path

import numpy as np

SR = 22050

def _add_bell(track, start, freq=660.0, amp=0.075, decay=2.8):
    i0=max(0,int(start*SR))
    if i0>=len(track):
        return
    length=min(len(track)-i0,int(2.8*SR))
    x=np.arange(length,dtype=np.float32)/SR
    env=np.exp(-decay*x)
    tone=(np.sin(2*np.pi*freq*x)+0.35*np.sin(2*np.pi*freq*2.01*x)+0.18*np.sin(2*np.pi*freq*2.72*x))
    track[i0:i0+length]+=amp*env*tone

def _add_creak(track, start, duration=1.4, amp=0.07):
    i0=max(0,int(start*SR))
    if i0>=len(track):
        return
    length=min(len(track)-i0,int(duration*SR))
    x=np.arange(length,dtype=np.float32)/SR
    env=np.sin(np.minimum(1,x/0.12)*np.pi/2)*np.exp(-1.7*x)
    freq=74+13*np.sin(2*np.pi*0.7*x)
    phase=2*np.pi*np.cumsum(freq)/SR
    creak=np.sin(phase)+0.25*np.sin(phase*2.03)
    track[i0:i0+length]+=amp*env*creak

def _add_wave_crash(track, rng, start, duration=3.0, amp=0.09):
    i0=max(0,int(start*SR))
    if i0>=len(track):
        return
    length=min(len(track)-i0,int(duration*SR))
    x=np.arange(length,dtype=np.float32)/SR
    noise=rng.normal(0,1,length).astype(np.float32)
    # Smooth the white noise into a soft, watery rush.
    block=max(1,int(SR/180))
    coarse=rng.normal(0,1,(length+block-1)//block).astype(np.float32)
    smooth=np.interp(np.arange(length,dtype=np.float32),np.arange(len(coarse),dtype=np.float32)*block,coarse)
    env=np.sin(np.minimum(1,x/duration)*np.pi)**1.4
    track[i0:i0+length]+=amp*env*(0.72*smooth+0.12*noise)

def create_original_soundtrack(story, prepared, output_path):
    duration=sum(float(item["duration"]) for item in prepared)+0.15
    n=max(1,int(duration*SR))
    t=np.arange(n,dtype=np.float32)/SR
    rng=np.random.default_rng(8721872)
    mix=np.zeros(n,dtype=np.float32)

    # Rolling sea and wind beds, with a slow swell so the track breathes.
    coarse_n=int(duration*55)+3
    coarse_t=np.arange(coarse_n,dtype=np.float32)/55.0
    wind_noise=rng.normal(0,1,coarse_n).astype(np.float32)
    wind=np.interp(t,coarse_t,wind_noise).astype(np.float32)
    sea_n=int(duration*28)+3
    sea_t=np.arange(sea_n,dtype=np.float32)/28.0
    sea_noise=rng.normal(0,1,sea_n).astype(np.float32)
    sea=np.interp(t,sea_t,sea_noise).astype(np.float32)
    swell=0.55+0.45*(0.5+0.5*np.sin(2*np.pi*0.075*t+0.7))
    gust=0.65+0.35*(0.5+0.5*np.sin(2*np.pi*0.045*t))
    mix += 0.013*wind*gust + 0.018*sea*swell
    mix += 0.020*np.sin(2*np.pi*42.0*t+0.25*np.sin(2*np.pi*0.08*t))
    mix += 0.010*np.sin(2*np.pi*55.0*t)

    # Original minor-key drone: slow, restrained and underneath narration.
    fade=np.minimum(1.0,np.minimum(t/3.0,np.maximum(0.0,(duration-t)/4.0)))
    pulse=0.78+0.22*np.sin(2*np.pi*0.11*t)
    for freq,vol in ((73.42,0.020),(110.0,0.014),(146.83,0.009),(220.0,0.005)):
        mix += vol*np.sin(2*np.pi*freq*t+0.3*np.sin(2*np.pi*0.07*t))*fade*pulse
    # Sparse original piano-like notes, each synthesized from decaying harmonics.
    note_times=[2.2,8.5,15.0,22.0,29.5,37.0,44.5,52.0,60.0,68.0]
    note_freqs=[293.66,349.23,440.0,392.0,329.63,293.66,261.63,349.23,392.0,293.66]
    for when,freq in zip(note_times,note_freqs):
        _add_bell(mix,when,freq,amp=0.025,decay=1.8)

    # Scene-by-scene Foley cues, aligned to the actual narration clip lengths.
    cursor=0.0
    for item in prepared:
        scene=item["scene"]
        setting=scene.get("setting","")
        weather=scene.get("weather","")
        if setting in ("ship_exterior","ship_deck"):
            _add_creak(mix,cursor+1.3,1.7,0.035)
            if weather in ("storm","wind"):
                _add_wave_crash(mix,rng,cursor+2.3,3.4,0.085 if weather=="storm" else 0.045)
        if setting=="ship_exterior" and weather=="fog":
            _add_bell(mix,cursor+3.0,523.25,0.038,2.4)
        if setting=="cargo_hold":
            _add_creak(mix,cursor+1.0,2.1,0.055)
            _add_bell(mix,cursor+4.3,784.0,0.025,3.4)
        if setting=="captain_cabin":
            _add_creak(mix,cursor+2.0,1.0,0.025)
            _add_bell(mix,cursor+5.0,440.0,0.018,3.0)
        if setting=="gibraltar_court":
            _add_bell(mix,cursor+2.5,392.0,0.025,2.6)
            _add_creak(mix,cursor+5.5,1.2,0.018)
        cursor += float(item["duration"])

    # Fade the final tail and keep the mix safely below clipping.
    tail=max(0,n-int(2.5*SR))
    if tail<n:
        mix[tail:]*=np.linspace(1.0,0.0,n-tail,dtype=np.float32)
    peak=float(np.max(np.abs(mix)))
    if peak>0.72:
        mix*=0.72/peak
    stereo=np.stack((mix,mix*0.96),axis=1)
    pcm=np.clip(stereo*32767.0,-32768,32767).astype("<i2")
    output_path=Path(output_path)
    output_path.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(output_path),"wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(SR)
        out.writeframes(pcm.tobytes())
    print(f"Created original soundtrack and scene Foley: {output_path} ({duration:.1f}s)",flush=True)
