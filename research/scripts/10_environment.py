"""Records the model, software and device facts cited in the paper's method
section into research/results/environment.md, so none is quoted from notes."""
import importlib.metadata as md
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.common import RESULTS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "assets/models/encoder_wav2vec2_int8.tflite"
ENCODER_NB = ROOT / "notebooks/encoder_pipeline.ipynb"
DEVICE_INFO = RESULTS / "device/device_info.txt"
PACKAGES = ["numpy", "scipy", "pandas", "torch", "transformers", "tensorflow-cpu", "silero-vad", "praat-parselmouth", "soundfile", "matplotlib"]


def notebook_outputs(path):
    nb = json.loads(path.read_text(encoding="utf-8"))
    text = []
    for cell in nb["cells"]:
        for out in cell.get("outputs", []):
            text.extend(out.get("text", []))
            text.extend(out.get("data", {}).get("text/plain", []))
    return "".join(text)


def main():
    import parselmouth
    from transformers import Wav2Vec2Model

    size = MODEL.stat().st_size
    params = sum(p.numel() for p in Wav2Vec2Model.from_pretrained("facebook/wav2vec2-base-960h").parameters())
    nb_text = notebook_outputs(ENCODER_NB)
    mb_lines = sorted(set(
        l.strip() for l in nb_text.splitlines()
        if re.search(r"\d+(\.\d+)?\s*MB", l) and re.search(r"model size|tflite saved", l, re.I)
    ))

    lines = ["# Environment and provenance facts", ""]
    lines += [
        "## Model",
        f"- INT8 TFLite file: {MODEL.relative_to(ROOT).as_posix()}, {size} bytes ({size / 2**20:.2f} MiB)",
        f"- facebook/wav2vec2-base-960h Wav2Vec2Model parameter count (transformers, no CTC head): {params}",
        f"- Size lines printed in the saved outputs of {ENCODER_NB.relative_to(ROOT).as_posix()}:",
    ]
    lines += [f"  - {l}" for l in mb_lines] or ["  - none found"]
    lines += ["", "## Software", f"- Python {sys.version.split()[0]}", f"- Praat (via parselmouth) {parselmouth.PRAAT_VERSION}"]
    for p in PACKAGES:
        try:
            lines.append(f"- {p} {md.version(p)}")
        except md.PackageNotFoundError:
            lines.append(f"- {p} not installed")
    lines += ["", "## Device (captured with research/scripts/device/cadence_adb.sh device-info)"]
    lines += [f"- {l}" for l in DEVICE_INFO.read_text(encoding="utf-8").splitlines() if l.strip()]
    (RESULTS / "environment.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
