"""Quick smoke test for the trained Ollama intent model."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx
import yaml

TRAIN_ROOT = Path(__file__).resolve().parent.parent


def load_model_name() -> str:
    info_path = TRAIN_ROOT / "output" / "model_info.json"
    if info_path.exists():
        return json.loads(info_path.read_text(encoding="utf-8"))["model_name"]
    cfg = yaml.safe_load((TRAIN_ROOT / "config.yaml").read_text(encoding="utf-8"))
    return cfg["output_model_name"]


def classify(email: str, model: str, base_url: str) -> dict:
    prompt = (
        "Classify this banking customer email. Return JSON only.\n\n"
        f"Email:\n{email}"
    )
    url = f"{base_url.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0.1},
    }
    response = httpx.post(url, json=payload, timeout=300.0)
    response.raise_for_status()
    content = response.json()["message"]["content"].strip()
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end == -1:
        return {"raw": content}
    return json.loads(content[start : end + 1])


def main() -> None:
    parser = argparse.ArgumentParser(description="Test banking intent Ollama model")
    parser.add_argument("--email", required=True, help="Customer email text")
    parser.add_argument("--model", help="Override model name")
    args = parser.parse_args()

    cfg = yaml.safe_load((TRAIN_ROOT / "config.yaml").read_text(encoding="utf-8"))
    model = args.model or load_model_name()
    base_url = cfg.get("ollama_base_url", "http://localhost:11434")

    try:
        result = classify(args.email, model, base_url)
    except httpx.HTTPError as exc:
        print(f"Ollama request failed: {exc}", file=sys.stderr)
        print("Ensure Ollama is running and the model exists: ollama list", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
