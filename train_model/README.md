# Train Ollama intent classifier (balance vs transaction history)

Self-contained folder to **train (create) a custom Ollama model** from labeled emails.  
**No changes** to `main.py`, `llm_service.py`, or agents until you integrate the saved model in a later step.

---

## What this does

1. Reads labeled emails from `data/labeled_intents.jsonl`
2. Validates labels (`balance_enquiry`, `card_usage`, etc.)
3. Builds `output/Modelfile` with system prompt + training examples
4. Runs `ollama create banking-intent-classifier -f output/Modelfile`
5. Saves metadata in `output/model_info.json`

The saved model lives **inside Ollama** (same as `llama3`). Your app will use it later by setting `llm.model: banking-intent-classifier` in `config/settings.yaml`.

---

## Labels (intent types)

| Label | Customer asks for |
|-------|-------------------|
| `balance_enquiry` | Account balance |
| `card_usage` | Credit card **transaction history** |
| `statement_request` | Bank statement |
| `unknown` | Other |
| `refund_request` | Other 
---

## Prerequisites

1. **Ollama running** (Docker or native):

```powershell
docker compose up -d ollama
docker exec banking_ollama ollama pull llama3
```

Or native: `ollama serve` and `ollama pull llama3`

2. **Base model** must exist (`llama3` — see `config.yaml`)

3. From project root with venv:

```powershell
pip install -r train_model/requirements.txt
```

---

## Step 1 — Add / edit labeled data

Edit `data/labeled_intents.jsonl` — one JSON object per line:

```json
{"email": "Please provide balance for account 1234567890.", "intent": "balance_enquiry"}
{"email": "Show last 5 credit card transactions for card 987654321.", "intent": "card_usage"}
```

See `data/README.md` for format rules. Aim for **10+ examples per intent**.

---

## Step 2 — Train (create Ollama model)

From project root:

```powershell
python train_model/scripts/train.py
```

Dry run (build files only, no `ollama create`):

```powershell
python train_model/scripts/train.py --dry-run
```

Custom data file:

```powershell
python train_model/scripts/train.py --data train_model/data/labeled_intents.jsonl
```

### Outputs

| File | Purpose |
|------|---------|
| `output/Modelfile` | Ollama model definition + embedded examples |
| `output/training_chat.jsonl` | Chat format for future LoRA fine-tuning |
| `output/model_info.json` | Model name, counts, how to use |

**Windows without Ollama CLI:** `train.py` automatically uses Docker:

```powershell
docker cp ... banking_ollama:/tmp/Modelfile
docker exec banking_ollama ollama create banking-intent-classifier -f /tmp/Modelfile
```

Set container name in `config.yaml` → `ollama_docker_container: banking_ollama`

---

## Step 3 — Test the saved model

```powershell
python train_model/scripts/test_model.py --email "Please share balance for account 1234567890"
python train_model/scripts/test_model.py --email "Show last 5 transactions on card 987654321"
```

Or directly with Ollama:

```powershell
ollama run banking-intent-classifier
```

List models:

```powershell
ollama list
```

---

## How training works (Ollama)

Ollama does **not** retrain llama3 weights inside this script. Instead it creates a **new named model** from:

- Base model: `FROM llama3`
- Fixed system prompt for intent classification
- Your labeled `MESSAGE user` / `MESSAGE assistant` pairs

This is the standard Ollama approach for **custom behavior from labeled data** without a GPU fine-tuning pipeline.

### Optional: true weight fine-tuning (advanced, later)

For full LoRA fine-tuning:

1. Use `output/training_chat.jsonl` with tools like Unsloth, Axolotl, or llama.cpp
2. Export GGUF or LoRA adapter
3. Create Ollama model with `ADAPTER` in Modelfile or import GGUF

That path is **not** required for the interview demo; the Modelfile approach above is enough to **save and reuse** a dedicated intent model.

---

## Folder layout

```
train_model/
├── README.md                 ← this file
├── config.yaml               ← base model, output name, labels
├── requirements.txt
├── data/
│   ├── labeled_intents.jsonl ← YOUR labeled emails
│   └── README.md
├── scripts/
│   ├── prepare_data.py       ← validate JSONL
│   ├── build_modelfile.py    ← build Modelfile + chat export
│   ├── train.py              ← main entry
│   └── test_model.py         ← smoke test
└── output/
    ├── Modelfile             ← generated
    ├── training_chat.jsonl   ← generated
    └── model_info.json       ← generated after train
```

---

## Next step (integrate into pipeline — later)

When ready, point the main app at the trained model (one line in config):

```yaml
# config/settings.yaml
llm:
  model: banking-intent-classifier
```

Integration into `IntentClassificationAgent` / `llm_service.py` can be a separate change.

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `ollama create failed` | Run `ollama serve` or `docker compose up -d ollama` |
| `model llama3 not found` | `ollama pull llama3` |
| Invalid intent in JSONL | Use only labels listed in `config.yaml` |
| Test script connection error | Check `ollama_base_url` in `config.yaml` |
