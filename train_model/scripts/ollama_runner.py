"""Run ollama create via local CLI or Docker container."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def _run(cmd: list[str], *, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
    )


def ollama_cli_available() -> bool:
    return shutil.which("ollama") is not None


def docker_available() -> bool:
    return shutil.which("docker") is not None


def run_ollama_create(
    model_name: str,
    modelfile_path: Path,
    *,
    docker_container: str | None = "banking_ollama",
) -> str:
    """
    Create Ollama model from Modelfile.
    Returns description of how it was run (local CLI or docker).
    """
    modelfile_path = modelfile_path.resolve()
    if not modelfile_path.exists():
        raise FileNotFoundError(modelfile_path)

    if ollama_cli_available():
        cmd = ["ollama", "create", model_name, "-f", str(modelfile_path)]
        print("Running:", " ".join(cmd))
        result = _run(cmd)
        if result.returncode != 0:
            _raise_create_error(result, hint="Try: ollama serve")
        if result.stdout.strip():
            print(result.stdout.strip())
        return "local ollama CLI"

    if docker_available() and docker_container:
        remote_path = f"/tmp/{modelfile_path.name}"
        cp_cmd = ["docker", "cp", str(modelfile_path), f"{docker_container}:{remote_path}"]
        print("Running:", " ".join(cp_cmd))
        cp_result = _run(cp_cmd)
        if cp_result.returncode != 0:
            raise RuntimeError(
                f"docker cp failed:\n{cp_result.stderr or cp_result.stdout}\n"
                f"Is container '{docker_container}' running? docker compose up -d ollama"
            )

        create_cmd = [
            "docker",
            "exec",
            docker_container,
            "ollama",
            "create",
            model_name,
            "-f",
            remote_path,
        ]
        print("Running:", " ".join(create_cmd))
        result = _run(create_cmd)
        if result.returncode != 0:
            _raise_create_error(
                result,
                hint=f"Ensure llama3 exists: docker exec {docker_container} ollama pull llama3",
            )
        if result.stdout.strip():
            print(result.stdout.strip())
        return f"docker exec {docker_container}"

    raise RuntimeError(
        "Neither 'ollama' CLI nor Docker found.\n"
        "Install Ollama OR run: docker compose up -d ollama"
    )


def _raise_create_error(result: subprocess.CompletedProcess[str], *, hint: str) -> None:
    out = (result.stdout or "").strip()
    err = (result.stderr or "").strip()
    # Strip ANSI escape codes from docker/ollama TTY output for readable errors
    import re

    err = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", err)
    out = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", out)
    msg = err or out or f"exit code {result.returncode}"
    raise RuntimeError(f"ollama create failed: {msg}\nHint: {hint}")
