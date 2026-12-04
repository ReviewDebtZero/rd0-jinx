"""Cut the presenter's recording to the edit list and write voice.wav + voice_timing.json.

python human_voice.py RECORDING.wav DEEPGRAM.json OUT_DIR [--max 148]
"""

import argparse
import json
import subprocess
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
GAP, SLIDE_GAP, PAD0, PAD1 = 0.14, 0.35, 0.03, 0.06


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recording")
    ap.add_argument("transcript")
    ap.add_argument("out")
    ap.add_argument("--max", type=float, default=148.0)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    words = json.loads(Path(a.transcript).read_text())["results"]["channels"][0]["alternatives"][0]["words"]
    edit = json.loads((HERE / "voice_edit.json").read_text())["slides"]
    with wave.open(a.recording) as w:
        sr = w.getframerate()
        assert w.getsampwidth() == 2, "expects 16-bit PCM"
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
        x = x.reshape(-1, w.getnchannels()).mean(axis=1)
    chunks, timing, t = [], [], 0.25
    chunks.append(np.zeros(int(0.25 * sr), np.float32))
    for slide in edit:
        pieces = []
        for runs, text in slide:
            t0 = t
            for i0, i1 in runs:
                seg = [i0]
                for i in range(i0, i1):
                    if words[i + 1]["start"] - words[i]["end"] > GAP:
                        seg += [i, i + 1]
                seg.append(i1)
                for s0, s1 in zip(seg[::2], seg[1::2]):
                    b = max(0.0, words[s0]["start"] - PAD0)
                    e = words[s1]["end"] + PAD1
                    chunks.append(x[int(b * sr) : int(e * sr)])
                    chunks.append(np.zeros(int(GAP * sr), np.float32))
                    t += (e - b) + GAP
            pieces.append({"text": text, "start": t0})
        chunks.append(np.zeros(int(SLIDE_GAP * sr), np.float32))
        t += SLIDE_GAP
        timing.append(pieces)
    y = np.concatenate(chunks)
    raw = out / "voice_cut.wav"
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(np.clip(y, -32768, 32767).astype(np.int16).tobytes())
    tempo = max(1.0, t / a.max)
    af = f"highpass=f=80,afftdn=nf=-25,atempo={tempo:.4f},loudnorm=I=-16:TP=-1.5"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af", af, "-ar", "48000", str(out / "voice.wav")],
        check=True,
    )
    for pieces in timing:
        for p in pieces:
            p["start"] = round(p["start"] / tempo, 3)
    total = t / tempo
    (out / "voice_timing.json").write_text(
        json.dumps({"total": round(total, 3), "tempo": tempo, "slides": timing}, indent=1)
    )
    print(f"cut {t:.1f} s, tempo {tempo:.3f}, final {total:.1f} s")


if __name__ == "__main__":
    main()
