"""Validate and load labeled_intents.jsonl."""

from __future__ import annotations

import json
from pathlib import Path

TRAIN_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = TRAIN_ROOT / "data" / "labeled_intents.jsonl"


def load_labeled_rows(path: Path | None = None) -> list[dict]:
    data_path = path or DEFAULT_DATA
    if not data_path.exists():
        raise FileNotFoundError(f"Missing labeled data: {data_path}")

    rows: list[dict] = []
    for line_no, line in enumerate(data_path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            row = json.loads(stripped)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{data_path}:{line_no} invalid JSON: {exc}") from exc
        rows.append(row)
    return rows


def validate_rows(rows: list[dict], allowed_labels: list[str]) -> None:
    if not rows:
        raise ValueError("No training rows found.")

    label_set = set(allowed_labels)
    for idx, row in enumerate(rows, start=1):
        email = (row.get("email") or "").strip()
        intent = (row.get("intent") or "").strip()
        if not email:
            raise ValueError(f"Row {idx}: missing 'email'")
        if intent not in label_set:
            raise ValueError(
                f"Row {idx}: invalid intent '{intent}'. Allowed: {sorted(label_set)}"
            )
        secondary = row.get("secondary_intent")
        if secondary and secondary not in label_set:
            raise ValueError(f"Row {idx}: invalid secondary_intent '{secondary}'")


def count_by_label(rows: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        label = row["intent"]
        counts[label] = counts.get(label, 0) + 1
    return counts
