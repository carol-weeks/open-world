#!/usr/bin/env python3
"""Makes the robots' own voices (sounds/bot_*.wav) from the words in bots.py, with Piper and SoX.
Every robot has its own voice: a Piper voice, a speed, a pitch and a robot effect.
Voices: Kristin and LJSpeech (LibriVox recordings, public domain) and Joe (CC0).
Usage: PIPER=piper SOX=sox VOICES_DIR=folder-with-the-onnx-files python3 tools/make_bot_voices.py [folder]
Copyright (C) 2026 Carol and Josh (jhdrummer3).
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, ROOT)
import bots  # noqa: E402

# robot: (voice, length scale, pitch in cents, effect)
METAL = "flanger 1 1 0 35 0.6 sine 40"
HOLLOW = "echo 0.7 0.7 7 0.35"
BUZZ = "tremolo 40 30"
CAST = {
    "dash": ("joe", 1.0, 350, METAL), "penny": ("kristin", 1.0, 250, HOLLOW), "sprout": ("joe", 1.1, 150, BUZZ),
    "lifty": ("joe", 1.2, -400, HOLLOW), "byte": ("ljspeech", 1.0, -250, BUZZ), "rivet": ("joe", 1.1, -200, METAL),
    "dusty": ("kristin", 1.05, 450, BUZZ), "suds": ("ljspeech", 0.95, 500, METAL), "polly": ("ljspeech", 1.1, 0, HOLLOW),
    "heli": ("joe", 1.05, 200, HOLLOW), "hopper": ("kristin", 1.0, 350, METAL), "skye": ("ljspeech", 1.05, 150, HOLLOW),
    "atlas": ("joe", 1.15, -350, METAL), "nova": ("kristin", 1.1, -150, HOLLOW), "valet": ("joe", 1.0, 100, HOLLOW),
    "car": ("joe", 1.0, 0, BUZZ), "drone": ("kristin", 1.0, -300, METAL),
}


def model(name):
    return os.path.join(os.environ["VOICES_DIR"], f"en_US-{name}-medium.onnx")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sounds")
    piper, sox = os.environ.get("PIPER", "piper"), os.environ.get("SOX", "sox")
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "raw.wav")
        for bid, lines in bots.VOICES.items():
            voice, scale, pitch, effect = CAST[bid]
            for what, words in lines.items():
                subprocess.run([piper, "-m", model(voice), "-f", raw, "--length-scale", str(scale)],
                               input=words, text=True, check=True, stderr=subprocess.DEVNULL)
                subprocess.run([sox, raw, "-b", "16", "-r", "44100", "-c", "1", os.path.join(out, f"bot_{bid}_{what}.wav"),
                                "gain", "-6", "pitch", str(pitch), *effect.split(), "gain", "-n", "-2"], check=True)
                print(bid, what, flush=True)


if __name__ == "__main__":
    main()
