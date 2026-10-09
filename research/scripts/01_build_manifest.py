import csv, json, random, re, shutil, subprocess, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUCKET = "gs://a2-cs-2025"
PROJECT = "--project=portfolio-492410"
SEED = 20261009
NB = ROOT / "notebooks/preprocessing_pipeline_random_samples.ipynb"
MP4_DIR = ROOT / "data/mp4"
OUT = ROOT / "research/corpus/manifest.csv"
GCLOUD = shutil.which("gcloud")
NAME_RE = re.compile(r"^(\d+)_(\d\d)-(\d\d)-(\d{4})_(Theory|Practical)_")
LINE_RE = re.compile(r"^(sample_\d+)_.*?: start=([\d.]+)min, duration=([\d.]+)min, source=(.+\.mp4)$")


def originals():
    nb = json.load(open(NB, encoding="utf8"))
    rows = []
    for c in nb["cells"]:
        for o in c.get("outputs", []):
            for line in "".join(o.get("text", [])).splitlines():
                m = LINE_RE.match(line.strip())
                if m:
                    rows.append((m[1], m[4], round(float(m[2]) * 60, 2), round(float(m[3]) * 60, 2)))
    assert len(rows) == 10, len(rows)
    return rows


def list_mp4s():
    out = subprocess.run([GCLOUD, "storage", "ls", "-l", f"{BUCKET}/**", PROJECT],
                         capture_output=True, text=True, check=True, encoding="utf8").stdout
    objs = {}
    for line in out.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3 and parts[2].endswith(".mp4"):
            objs[parts[2].removeprefix(BUCKET + "/")] = int(parts[0])
    return objs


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


def fetch(name, size):
    dst = MP4_DIR / name
    if not (dst.exists() and dst.stat().st_size == size):
        MP4_DIR.mkdir(parents=True, exist_ok=True)
        download(name, dst)
    return dst


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out)


def main():
    objs = list_mp4s()
    assert len(objs) == 89, len(objs)
    rng = random.Random(SEED)
    rows, used = [], set()
    for sid, name, start, dur in originals():
        assert name in objs, name
        sdur = probe(fetch(name, objs[name]))
        assert start + dur <= sdur, name
        rows.append(("original", sid, name, sdur, start, dur))
        used.add(name)
    for typ in ("Theory", "Practical"):
        pool = sorted(n for n in objs if f"_{typ}_" in n and n not in used)
        have = sum(1 for r in rows if f"_{typ}_" in r[2])
        while have < 15:
            name = rng.choice(pool)
            pool.remove(name)
            sdur = probe(fetch(name, objs[name]))
            if sdur < 16 * 60:
                continue
            dur = round(rng.uniform(600, 900), 2)
            start = round(rng.uniform(0, sdur - dur - 0.01), 2)
            rows.append(("new", "", name, sdur, start, dur))
            have += 1
    rows.sort(key=lambda r: (r[0] == "new", r[1], int(NAME_RE.match(r[2])[1])))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["window_id", "origin", "original_sample_id", "source_object", "lesson_index", "lesson_date",
                    "lesson_type", "source_duration_s", "start_s", "duration_s", "seed"])
        for i, (origin, sid, name, sdur, start, dur) in enumerate(rows, 1):
            m = NAME_RE.match(name)
            w.writerow([f"w{i:02d}", origin, sid, name, int(m[1]), f"{m[4]}-{m[3]}-{m[2]}", m[5],
                        round(sdur, 3), start, dur, SEED])


main()
