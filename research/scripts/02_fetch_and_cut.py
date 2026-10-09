import csv, urllib.parse, urllib.request, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUCKET = "gs://a2-cs-2025"
PROJECT = "--project=portfolio-492410"
MANIFEST = ROOT / "research/corpus/manifest.csv"
LABELS = ROOT / "research/corpus/label_segments.csv"
MP4_DIR = ROOT / "data/mp4"
WAV_DIR = ROOT / "data/wav"
LABEL_DIR = ROOT / "data/labels_audio"
GCLOUD = shutil.which("gcloud")
LABEL_SAMPLES = ("sample_004", "sample_001", "sample_007")
LABEL_START, LABEL_LEN = 240, 120


def sizes():
    out = subprocess.run([GCLOUD, "storage", "ls", "-l", f"{BUCKET}/**", PROJECT],
                         capture_output=True, text=True, check=True, encoding="utf8").stdout
    return {p[2].removeprefix(BUCKET + "/"): int(p[0]) for p in (l.split(None, 2) for l in out.splitlines())
            if len(p) == 3 and p[2].endswith(".mp4")}


def download(name, dst):
    if "[" not in name:
        subprocess.run([GCLOUD, "storage", "cp", f"{BUCKET}/{name}", str(dst), PROJECT], check=True)
        return
    # gcloud treats [] in object names as wildcards and fails on the local path, so use the JSON API
    token = subprocess.run([GCLOUD, "auth", "print-access-token", PROJECT], capture_output=True, text=True,
                           check=True).stdout.strip()
    url = f"https://storage.googleapis.com/download/storage/v1/b/{BUCKET[5:]}/o/{urllib.parse.quote(name, safe='')}?alt=media"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req) as resp, open(dst, "wb") as f:
        shutil.copyfileobj(resp, f, 1 << 20)


def cut(src, start, dur, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start}", "-i", str(src), "-t", f"{dur}",
                    "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(dst)], check=True)
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                          "stream=sample_rate,channels:format=duration", "-of", "default=nw=1", str(dst)],
                         capture_output=True, text=True, check=True).stdout
    info = dict(l.split("=") for l in out.split())
    assert info["sample_rate"] == "16000" and info["channels"] == "1", (dst, info)
    assert abs(float(info["duration"]) - float(dur)) <= 0.1, (dst, info, dur)


def main():
    rows = list(csv.DictReader(open(MANIFEST, encoding="utf8")))
    remote = sizes()
    MP4_DIR.mkdir(parents=True, exist_ok=True)
    for r in rows:
        name = r["source_object"]
        dst = MP4_DIR / name
        if not (dst.exists() and dst.stat().st_size == remote[name]):
            download(name, dst)
        cut(dst, r["start_s"], r["duration_s"], WAV_DIR / f"{r['window_id']}.wav")
    by_sample = {r["original_sample_id"]: r for r in rows if r["origin"] == "original"}
    with open(LABELS, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["window_id", "original_sample_id", "lesson_type", "wav", "offset_in_window_s", "length_s"])
        for sid in LABEL_SAMPLES:
            r = by_sample[sid]
            out = LABEL_DIR / f"{r['window_id']}_{LABEL_START}-{LABEL_START + LABEL_LEN}.wav"
            cut(MP4_DIR / r["source_object"], float(r["start_s"]) + LABEL_START, LABEL_LEN, out)
            w.writerow([r["window_id"], sid, r["lesson_type"], out.relative_to(ROOT).as_posix(), LABEL_START, LABEL_LEN])


main()
