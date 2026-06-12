"""
Train (create) a custom Ollama intent classifier from labeled JSONL.

This folder does NOT change main.py or llm_service.py.
After training, use output/model_info.json to plug the model in later.

Usage (from project root):
  python train_model/scripts/train.py
  python train_model/scripts/train.py --dry-run
  python train_model/scripts/test_model.py --email "Show balance for account 1234567890"
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

TRAIN_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TRAIN_ROOT / "scripts"))

from build_modelfile import build_modelfile, export_chat_jsonl, write_modelfile  # noqa: E402
from ollama_runner import run_ollama_create  # noqa: E402
from prepare_data import count_by_label, load_labeled_rows, validate_rows  # noqa: E402


def load_config() -> dict:
    cfg_path = TRAIN_ROOT / "config.yaml"
    return yaml.safe_load(cfg_path.read_text(encoding="utf-8"))


def write_model_info(
    output_dir: Path,
    *,
    model_name: str,
    base_model: str,
    row_count: int,
    label_counts: dict[str, int],
    modelfile_path: Path,
) -> Path:
    info = {
        "model_name": model_name,
        "base_model": base_model,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "training_rows": row_count,
        "label_counts": label_counts,
        "modelfile_path": str(modelfile_path.relative_to(TRAIN_ROOT)),
        "usage": {
            "ollama_run": f"ollama run {model_name}",
            "test_script": f'python train_model/scripts/test_model.py --email "YOUR EMAIL TEXT"',
            "integrate_later": "Set llm.model in config/settings.yaml to this model_name when ready.",
        },
    }
    info_path = output_dir / "model_info.json"
    info_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Ollama banking intent classifier")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build Modelfile and exports only; do not run ollama create",
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=TRAIN_ROOT / "data" / "labeled_intents.jsonl",
        help="Path to labeled JSONL",
    )
    args = parser.parse_args()

    cfg = load_config()
    output_dir = TRAIN_ROOT / cfg.get("output_dir", "output")
    output_dir.mkdir(parents=True, exist_ok=True)

    rows = load_labeled_rows(args.data)
    allowed = cfg["labels"]
    validate_rows(rows, allowed)
    counts = count_by_label(rows)

    print(f"Loaded {len(rows)} labeled emails")
    for label, count in sorted(counts.items()):
        print(f"  {label}: {count}")

    modelfile_content = build_modelfile(
        rows,
        base_model=cfg["base_model"],
        temperature=float(cfg.get("temperature", 0.1)),
        max_examples=int(cfg.get("max_training_examples", 50)),
    )
    modelfile_path = output_dir / "Modelfile"
    write_modelfile(modelfile_content, modelfile_path)
    print(f"Wrote {modelfile_path}")

    chat_path = output_dir / "training_chat.jsonl"
    export_chat_jsonl(rows, chat_path)
    print(f"Wrote {chat_path} (for future LoRA fine-tuning if needed)")

    model_name = cfg["output_model_name"]
    if args.dry_run:
        print("--dry-run: skipped ollama create")
        return

    via = run_ollama_create(
        model_name,
        modelfile_path,
        docker_container=cfg.get("ollama_docker_container", "banking_ollama"),
    )
    print(f"Created via: {via}")
    info_path = write_model_info(
        output_dir,
        model_name=model_name,
        base_model=cfg["base_model"],
        row_count=len(rows),
        label_counts=counts,
        modelfile_path=modelfile_path,
    )
    print(f"\nModel saved in Ollama as: {model_name}")
    print(f"Registry: {info_path}")
    print(f"\nTest:\n  python train_model/scripts/test_model.py --email \"Please share balance for account 1234567890\"")


if __name__ == "__main__":
    main()
