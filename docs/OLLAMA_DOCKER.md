# Run Ollama (LLaMA) via Docker

Use this if you **cannot** install Ollama natively on Windows.  
Your Python app still runs on the host; only Ollama runs in Docker.

**Project status:** Full pipeline (Steps 6–10) — Ollama optional; rule fallback + `check_scenarios.py` work without GPU.  
**Build log:** [../PROGRESS.md](../PROGRESS.md) · **Index:** [README.md](README.md)  
**Last updated:** May 2026

---

## Architecture

```text
[Your PC — Python]
  check_llm.py  →  http://localhost:11434  →  [Docker: banking_ollama]
                                              model: llama3
```

Same URL as native Ollama — port `11434` is published from the container.

---

## Quick setup (3 commands)

From project root:

```powershell
# 1) Start Ollama container
docker compose up -d ollama

# 2) Pull model (one time, large download)
docker exec banking_ollama ollama pull llama3

# 3) Test LLM
python check_llm.py
```

Or run the helper script:

```powershell
.\scripts\setup_ollama_docker.ps1
```

---

## Expected `check_llm.py` output

```text
Ollama server: RUNNING
LLM mode:      LangChain + Ollama
Intents (LLM): ...
```

---

## Start everything (Postgres + Ollama)

```powershell
docker compose up -d postgres ollama
docker exec banking_ollama ollama pull llama3
python check_database.py
python check_llm.py
```

---

## Smaller / faster model (optional)

If `llama3` is too large or slow on CPU:

```powershell
docker exec banking_ollama ollama pull llama3.2:1b
```

Update `.env` and `config/settings.yaml`:

```env
LLM_MODEL=llama3.2:1b
```

---

## Troubleshooting

| Issue | Fix |
|--------|-----|
| `Ollama server: NOT RUNNING` | `docker compose up -d ollama` |
| `model not found` | `docker exec banking_ollama ollama pull llama3` |
| Port 11434 in use | Stop native Ollama app or change port in compose |
| Very slow responses | Normal on CPU-only Docker; use `llama3.2:1b` |
| Out of disk space | `docker system prune` or use smaller model |

### Check Ollama in Docker

```powershell
docker compose ps
docker exec banking_ollama ollama list
curl http://localhost:11434/api/tags
```

### View logs

```powershell
docker logs banking_ollama -f
```

---

## `.env` (no change needed if using default port)

```env
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=llama3
```

---

## Stop services

```powershell
docker compose stop ollama postgres
```
