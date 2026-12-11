"""测量预加载确认音到扬声器的声学首声，仅用于 SP-07。"""

from math import ceil
from pathlib import Path
from statistics import median
import json
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
import wave
import numpy as np
import sounddevice as sd

rate=48000
block=240
with TemporaryDirectory(prefix="sp07-loopback-",dir="reports") as folder:
    aiff=Path(folder)/"check.aiff"
    wav=Path(folder)/"check.wav"
    subprocess.run(["/usr/bin/say","-v","Tingting","-o",str(aiff),"已完成。音量已经设置好了。"],check=True)
    subprocess.run(["/usr/bin/afconvert","-f","WAVE","-d","LEI16@48000","-c","1",str(aiff),str(wav)],check=True)
    with wave.open(str(wav),"rb") as f:
        raw=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(np.float32)/32768
    voice=raw[np.flatnonzero(np.abs(raw)>0.01)[0]:]
template=np.diff(voice[:int(.22*rate)].astype(np.float64))
t_energy=float(template@template)
frames=[]
enabled=False
offset=0
sent=None
play_requested=False
xruns=[]
def listen(data,frames_count,timing,status):
    if enabled:
        frames.append((perf_counter()+timing.inputBufferAdcTime-timing.currentTime,data[:,0].copy()))
        if status:
            xruns.append(str(status))
def render(data,frames_count,timing,status):
    global offset,sent
    data.fill(0)
    if play_requested and offset<len(voice):
        if offset==0:
            sent=perf_counter()+timing.outputBufferDacTime-timing.currentTime
        chunk=voice[offset:offset+frames_count]
        data[:len(chunk),0]=chunk
        offset+=len(chunk)
        if status:
            xruns.append(str(status))
def match(start):
    first=frames[0][0]
    record=np.diff(np.concatenate([data for _,data in frames]).astype(np.float64))
    n=len(record)
    m=len(template)
    fft=1<<((n+m-1).bit_length())
    cross=np.fft.irfft(np.fft.rfft(record,fft)*np.fft.rfft(template[::-1],fft),fft)[m-1:n]
    levels=np.convolve(record**2,np.ones(m),mode="valid")
    score=np.abs(cross)/np.sqrt(np.maximum(1e-14,levels*t_energy))
    left=max(0,int((start-first)*rate))
    right=min(len(score),left+int(.16*rate))
    i=left+int(np.argmax(score[left:right]))
    return (first+i/rate-start)*1000,float(score[i])

rows=[]
with (
    sd.InputStream(samplerate=rate,blocksize=block,channels=1,dtype="float32",latency="low",callback=listen),
    sd.OutputStream(samplerate=rate,blocksize=block,channels=1,dtype="float32",latency="low",callback=render),
):
    sleep(.4)
    for i in range(32):
        frames.clear()
        sent=None
        offset=0
        enabled=True
        sleep(.03)
        start=perf_counter()
        play_requested=i>=2
        sleep(.46)
        play_requested=False
        enabled=False
        ms,score=match(start)
        rows.append(dict(index=i+1,phase="control" if i<2 else "warmup" if i<12 else "steady",
                         score=round(score,4),audible_ms=round(ms,3),dac_ms=round(1000*(sent-start),3) if sent else None))
        print(rows[-1],flush=True)
        sleep(.20)
control_max=max(r["score"] for r in rows if r["phase"]=="control")
ss=[r for r in rows if r["phase"]=="steady"]
passing=[r for r in ss if r["score"]>=max(.15,2*control_max)
         and r["audible_ms"] >= r["dac_ms"]-8]
v=sorted(r["audible_ms"] for r in passing)
info={"rows":rows,"p50":median(v) if v else None,"p95":v[ceil(.95*len(v))-1] if v else None,
      "max":max(v) if v else None,"n":len(v),"in_100ms":sum(x<=100 for x in v),"xruns":len(xruns)}
Path("reports/sp07-confirmation-correlation.json").write_text(json.dumps(info,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print({k:v for k,v in info.items() if k!="rows"},flush=True)
