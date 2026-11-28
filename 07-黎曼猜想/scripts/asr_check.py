"""配音自检（听不了时用）：funasr + 本地 MOSS-Transcribe-Diarize 把每条旁白转写回文字，和 speak 并排存到
scripts/cache/asr_check.txt，看"泽塔 / 捞恩 x / 根号 x / 大数字"有没有读错。

    $env:PYTHONIOENCODING="utf-8"
    & $PY scripts\asr_check.py
"""
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["MODELSCOPE_OFFLINE"] = "1"
from funasr import AutoModel  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = Path.home() / ".cache/modelscope/models/openmoss--MOSS-Transcribe-Diarize/snapshots/master"
if not MODEL_PATH.is_dir():
    raise FileNotFoundError(f"缺少本地 MOSS 模型目录：{MODEL_PATH}")
TMP = ROOT / "scripts" / "raw" / "asr"
TMP.mkdir(parents=True, exist_ok=True)
items = json.loads((ROOT / "src" / "riemann" / "narration.json").read_text(encoding="utf-8"))
model = AutoModel(model="MOSS-Transcribe-Diarize",
                  model_path=str(MODEL_PATH),
                  device="mps" if sys.platform == "darwin" else "cuda:0",
                  dtype="fp32" if sys.platform == "darwin" else "bf16", disable_update=True)
lines = []
for it in items:
    wav = TMP / f"{it['id']}.wav"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(ROOT / "public" / "riemann" / "audio" / f"{it['id']}.mp3"),
                    "-ac", "1", "-ar", "16000", str(wav)], check=True)
    r = model.generate(input=str(wav))
    t = r[0].get("text", "") if isinstance(r, list) and r and isinstance(r[0], dict) else str(r)
    lines.append(f"[{it['id']}] speak: {it['speak']}\n[{it['id']}] 转写: {t}\n")
    print(lines[-1], flush=True)
(ROOT / "scripts" / "cache" / "asr_check.txt").write_text("\n".join(lines), encoding="utf-8")
print("ALL DONE")
