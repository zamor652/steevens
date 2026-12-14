#!/usr/bin/env bash
# Build everything the render matrix needs for one daily 30 s explainer.
# Run from the blocky-studio folder (the workflow does), with ELEVENLABS_API_KEY set.
set -euo pipefail
cd "$(dirname "$0")/.."          # blocky-studio
ROOT=".."
P="projects/daily"

DATE=$(TZ=America/Toronto date +%F)
mapfile -t SCRIPTS < <(ls "$ROOT"/daily/scripts/*.txt | sort)
N=${#SCRIPTS[@]}
if [ -n "${SCRIPT_INDEX:-}" ]; then
  IDX=$(( SCRIPT_INDEX % N ))
else
  IDX=$(( 10#$(TZ=America/Toronto date +%j) % N ))
fi
SRC="${SCRIPTS[$IDX]}"
TITLE=$(head -n 1 "$SRC" | sed 's/^TITLE:[[:space:]]*//')
echo "daily $DATE -> $SRC (index $IDX/$N): $TITLE"

rm -rf "$P"
mkdir -p "$P/audio"
cp projects/shadows-short/cast.json "$P/cast.json"
tail -n +2 "$SRC" | sed '/^[[:space:]]*$/d' > "$P/script.txt"
printf '%s\n' "$TITLE" > "$P/title.txt"

python - "$TITLE" "$DATE" "$ROOT/daily/meta.json" <<'PY'
import json, sys
title, date, out = sys.argv[1:4]
hashtags = ["#Shorts", "#DidYouKnow", "#LearnOnTikTok", "#Science", "#Explained"]
desc = title + ". A 30-second explainer, made fresh every day.\n\n" + " ".join(hashtags)
meta = {
    "title": title + " #Shorts",
    "description": desc,
    "tags": ["shorts", "explainer", "did you know", "science", "facts", "daily"],
    "hashtags": hashtags,
    "date": date,
}
json.dump(meta, open(out, "w", encoding="utf-8"), indent=1)
print("wrote", out)
PY

echo "voice over..."
python scripts/tts_elevenlabs.py "$P/script.txt" "$P/audio/raw.wav"
python scripts/align.py "$P/audio/raw.wav" "$P/script.txt" "$P/words_raw.json"
python scripts/tighten_pauses.py "$P/audio/raw.wav" "$P/words_raw.json" "$P/audio/tight.wav" --target 0.34
python scripts/align.py "$P/audio/tight.wav" "$P/script.txt" "$P/words.json"

SPEECH=$(python -c "import json;print(json.load(open('$P/words.json'))['speech_end'])")
TOO_LONG=$(python -c "print(1 if $SPEECH > 29.3 else 0)")
if [ "$TOO_LONG" = "1" ]; then
  echo "speech ${SPEECH}s is too long, speeding up to fit 30 s"
  python - "$P/audio/tight.wav" "$P/audio/final.wav" "$SPEECH" <<'PY'
import subprocess, sys, imageio_ffmpeg
src, dst, speech = sys.argv[1], sys.argv[2], float(sys.argv[3])
tempo = max(1.0, min(2.0, speech / 29.0))
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-i", src,
                "-filter:a", "atempo=%.3f" % tempo, dst], check=True)
print("atempo %.3f" % tempo)
PY
  python scripts/align.py "$P/audio/final.wav" "$P/script.txt" "$P/words.json"
else
  cp "$P/audio/tight.wav" "$P/audio/final.wav"
fi
rm -f "$P/audio/raw.wav" "$P/audio/tight.wav" "$P/words_raw.json"

mkdir -p public/audio
cp "$P/audio/final.wav" public/audio/daily.wav

echo "story..."
cp scripts/make_story_auto.py "$P/make_story_auto.py"
python "$P/make_story_auto.py"
npx tsx scripts/build-video.ts "$P"
python scripts/noao_props.py "$P"

echo "mix..."
python scripts/mix_audio.py "$P/audio/final.wav" "$P/words.json" public/audio/daily.wav \
  --sounds "$P/sounds.json" --sfx-dir sfx

python - "$P" <<'PY'
import json, sys
p = sys.argv[1]
w = json.load(open(p + "/words.json", encoding="utf-8"))
d = json.load(open(p + "/final.json", encoding="utf-8"))
print("ready: %d words, speech %.2fs, %d shots, %d frames" % (
    len(w["words"]), w["speech_end"], len(d["shots"]["shots"]),
    sum(s["frames"] for s in d["shots"]["shots"])))
PY
