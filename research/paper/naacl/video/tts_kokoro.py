"""Narrate each slide as one paragraph with Kokoro-82M and record word start times.

usage: python tts_kokoro.py slides.json out_dir   (slides.json: [{"id": "s00", "text": "..."}])
writes out_dir/<id>.wav and out_dir/<id>.json ([[start_seconds, word], ...])
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro import KPipeline

VOICE, SPEED, SR = "am_michael", 1.38, 24000


def main():
    slides = json.loads(Path(sys.argv[1]).read_text())
    out = Path(sys.argv[2])
    pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    for s in slides:
        audio, words, t0 = [], [], 0.0
        for r in pipe(s["text"], voice=VOICE, speed=SPEED, split_pattern=r"(?<=[.?!])\s+"):
            a = r.audio.numpy()
            for tok in r.tokens or []:
                if tok.start_ts is not None:
                    words.append([t0 + tok.start_ts, tok.text])
            gap = np.zeros(int(0.18 * SR), dtype=a.dtype)
            audio += [a, gap]
            t0 += (len(a) + len(gap)) / SR
        sf.write(out / f"{s['id']}.wav", np.concatenate(audio[:-1]), SR)
        (out / f"{s['id']}.json").write_text(json.dumps(words))


if __name__ == "__main__":
    main()
