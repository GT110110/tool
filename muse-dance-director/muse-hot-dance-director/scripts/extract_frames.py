#!/usr/bin/env python3
"""Extract check frames from a generated clip: opening, middle, ending,
plus any user-specified time points (±1s around each).
Usage: python3 extract_frames.py clip.mp4 [out_dir] [times...]  e.g. 3 7.5"""
import subprocess, sys
from pathlib import Path

def duration(p):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
                        "-of","csv=p=0",str(p)],capture_output=True,text=True)
    return float(r.stdout.strip())

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    clip = Path(sys.argv[1]); out = Path(sys.argv[2]) if len(sys.argv)>2 else Path("check_frames")
    points = [float(x) for x in sys.argv[3:]]
    out.mkdir(parents=True, exist_ok=True); dur = duration(clip)
    times = {0.5, dur/2, max(dur-0.5,0)}
    for b in points:
        for d in (-1,0,1):
            if 0 <= b+d < dur: times.add(b+d)
    for t in sorted(times):
        f = out / f"frame_{t:05.1f}s.jpg"
        subprocess.run(["ffmpeg","-y","-v","error","-ss",str(t),"-i",str(clip),
                        "-frames:v","1",str(f)],check=True)
        print(f)
    print(f"duration={dur:.2f}s  frames={len(times)}  -> check character/outfit/scene drift")

if __name__ == "__main__": main()
