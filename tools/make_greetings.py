#!/usr/bin/env python3
# Primary owners: Carol Weeks and Joshua Hildebrand
"""2.21.0: make the tab greetings for every version of Open World from tools/greetings.json.

    python3 tools/make_greetings.py [PATH-TO-open-world-android]

writes greetings_data.py (the computer version) and, when the Android folder is given,
www/greetings_data.js. Do not edit those two by hand: change greetings.json and run this again.

Recorded voices (optional): with ELEVENLABS_API_KEY set, each greeting is also spoken by an
ElevenLabs voice and saved uncompressed as sounds/greetings/TAB_N.wav (N is 1, 2 or 3; 16-bit,
one channel, like the game's other sound effects), in both versions.
Greetings already recorded are kept, so it only asks ElevenLabs for new or changed ones.
ELEVENLABS_VOICE_ID picks the voice (a cheerful one by default). Without a recording the game
speaks the greeting with its own voice or the screen reader, so the key is never required.
"""
import hashlib
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
SOURCE = os.path.join(HERE, "greetings.json")
DEFAULT_VOICE = "21m00Tcm4TlvDq8ikWAM"   # "Rachel", a warm, bright voice from the ElevenLabs library
MODEL = "eleven_multilingual_v2"
# Uncompressed PCM, the best rate the account allows (44100 needs a paid ElevenLabs plan).
RATES = (44100, 24000)


def load():
    with open(SOURCE) as f:
        data = json.load(f)
    for tab, lines in data.items():
        assert isinstance(lines, list) and lines and all(isinstance(t, str) and t for t in lines), tab
    return data


def clip_name(tab, i):
    return f"{tab}_{i + 1}.wav"


def text_hash(text, voice):
    return hashlib.sha256(f"{voice}\n{MODEL}\n{text}".encode()).hexdigest()[:16]


def speak(key, voice, text):
    """One greeting from ElevenLabs as raw 16-bit mono PCM: (rate, bytes)."""
    body = json.dumps({"text": text, "model_id": MODEL,
                       "voice_settings": {"stability": 0.4, "similarity_boost": 0.75,
                                          "style": 0.45, "use_speaker_boost": True}}).encode()
    last = None
    for rate in RATES:
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_{rate}",
            data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return rate, r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (400, 403, 422):
                raise
    raise last


def record(data, sound_dirs):
    """Ask ElevenLabs for every greeting not yet recorded (or whose words changed)."""
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        print("ELEVENLABS_API_KEY is not set: no voices recorded; the game speaks the greetings itself.")
        return {}
    voice = os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or DEFAULT_VOICE
    main = sound_dirs[0]
    os.makedirs(main, exist_ok=True)
    index_path = os.path.join(main, "index.json")
    try:
        with open(index_path) as f:
            index = json.load(f)
    except (OSError, ValueError):
        index = {}
    total = sum(len(v) for v in data.values())
    done = 0
    for tab, lines in data.items():
        for i, text in enumerate(lines):
            name = clip_name(tab, i)
            want = text_hash(text, voice)
            path = os.path.join(main, name)
            if index.get(name) != want or not os.path.exists(path):
                rate, pcm = speak(key, voice, text)
                with wave.open(path + ".new", "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(rate)
                    w.writeframes(pcm)
                os.replace(path + ".new", path)
                index[name] = want
            done += 1
            if done * 10 // total != (done - 1) * 10 // total:
                print(f"Recorded {done} of {total} greetings ({done * 100 // total} percent)", flush=True)
    names = {clip_name(t, i) for t, lines in data.items() for i in range(len(lines))}
    for old in set(os.listdir(main)) - names - {"index.json"}:
        os.remove(os.path.join(main, old))
    index = {k: v for k, v in index.items() if k in names}
    with open(index_path, "w") as f:
        json.dump(index, f, indent=1, sort_keys=True)
        f.write("\n")
    for other in sound_dirs[1:]:
        if os.path.isdir(other):
            shutil.rmtree(other)
        shutil.copytree(main, other)
    return index


def recorded(sound_dir, data):
    """The greetings that have a recording: {tab: [True/False for each line]}."""
    return {tab: [os.path.exists(os.path.join(sound_dir, clip_name(tab, i))) for i in range(len(lines))]
            for tab, lines in data.items()}


def main():
    data = load()
    android = sys.argv[1] if len(sys.argv) > 1 else ""
    dirs = [os.path.join(TOP, "sounds", "greetings")]
    if android:
        dirs.append(os.path.join(android, "www", "sounds", "greetings"))
    record(data, dirs)
    have = recorded(dirs[0], data)
    head = "Made from tools/greetings.json by tools/make_greetings.py. Do not edit by hand."
    with open(os.path.join(TOP, "greetings_data.py"), "w") as f:
        f.write(f'"""Open World 2.21.0 tab greetings. {head}"""\n')
        f.write("GREETINGS = " + json.dumps(data, indent=1, ensure_ascii=False) + "\n")
        f.write("RECORDED = " + json.dumps(have).replace("true", "True").replace("false", "False") + "\n")
    if android:
        with open(os.path.join(android, "www", "greetings_data.js"), "w") as f:
            f.write(f"// Open World 2.21.0 tab greetings. {head}\n")
            f.write("const OW_GREETINGS = " + json.dumps(data, indent=1, ensure_ascii=False) + ";\n")
            f.write("const OW_GREETINGS_RECORDED = " + json.dumps(have) + ";\n")
    n = sum(sum(v) for v in have.values())
    print(f"Wrote the greetings: {sum(len(v) for v in data.values())} in {len(data)} tabs, {n} recorded.")


if __name__ == "__main__":
    main()
