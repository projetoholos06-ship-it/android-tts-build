"""Validate or prepare private reference copies for the existing Android WAV importer.
No network, no model downloads, no modification of originals.
"""
import argparse, hashlib, json, subprocess, wave
from pathlib import Path

STYLES=("natural","professora","serena","contemplativa")

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def inspect(p):
    with wave.open(str(p),"rb") as w:
        rate=w.getframerate()
        return dict(channels=w.getnchannels(),bits=w.getsampwidth()*8,
                    rate=rate,seconds=w.getnframes()/rate,
                    pcm=w.getcomptype()=="NONE")

def compatible(m):
    return m["pcm"] and m["channels"]==1 and m["bits"]==16 and 16000<=m["rate"]<=48000 and 1<=m["seconds"]<=60

def prepare(source,dest):
    source,dest=Path(source).resolve(),Path(dest).resolve()
    if source==dest or dest.exists():
        raise ValueError("Choose a new output folder; originals are immutable")
    originals=[source/(s+".wav") for s in STYLES]
    for p in originals:
        if not p.is_file(): raise FileNotFoundError(p)
    dest.mkdir(parents=True)
    report=[]
    for p in originals:
        before=sha(p)
        try: info=inspect(p)
        except (wave.Error,EOFError): info=None
        target=dest/p.name
        if info and compatible(info):
            target.write_bytes(p.read_bytes())
            action="copied_without_conversion"
        else:
            subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-i",str(p),"-map","0:a:0","-ac","1","-ar","24000","-c:a","pcm_s16le",str(target)],check=True)
            action="converted_copy"
        after=inspect(target)
        if not compatible(after): raise ValueError("Incompatible reference: "+p.name)
        if sha(p)!=before: raise RuntimeError("Original changed")
        report.append(dict(style=p.stem,source_sha256=before,output_sha256=sha(target),action=action,format=after))
    (dest/"validation.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("dest",type=Path)
    a=p.parse_args()
    print(json.dumps(prepare(a.source,a.dest),indent=2))
