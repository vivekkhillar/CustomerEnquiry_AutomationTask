import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

project_root = Path(__file__).resolve().parent.parent
default_yaml_path = project_root / "config" / "settings.yaml"


# Load .env from project root, or fall back to .env.example for local development.
def _load_env_files() -> str:
    env_file = project_root / ".env"
    if env_file.exists():
        load_dotenv(env_file)
        return str(env_file)
    example = project_root / ".env.example"
    if example.exists():
        load_dotenv(example)
        return str(example)
    load_dotenv()
    return "(none — using system environment only)"


_loaded_env_from = _load_env_files()


# Return which env file was loaded (.env path or fallback message).
def get_env_source() -> str:
    return _loaded_env_from


# Merge settings.yaml with environment variables (LLM, DB, Gmail, APIs).
def load_settings(path: Path | None = None) -> dict[str, Any]:
    settings_path = path or default_yaml_path
    with open (settings_path, encoding = "utf-8") as f:
        settings = yaml.safe_load(f)
    
    settings["llm"]["provider"] = os.getenv("LLM_PROVIDER" , settings["llm"]["provider"])
    settings["llm"]["model"] = os.getenv("LLM_MODEL" , settings["llm"]["model"])
    settings["llm"]["base_url"] = os.getenv("OLLAMA_BASE_URL" , settings["llm"]["base_url"])
    settings["apis"]["base_url"] = os.getenv("BANKING_API_BASE_URL" , settings["apis"]["base_url"])
    settings["logging"]["level"] = os.getenv("LOG_LEVEL" , settings["logging"]["level"])
 
    if "gmail" not in settings:
        settings["gmail"] = {}
    settings["gmail"]["address"] = os.getenv("GMAIL_ADDRESS", settings["gmail"].get("address", ""))
    settings["gmail"]["app_password"] = os.getenv(
        "GMAIL_APP_PASSWORD", settings["gmail"].get("app_password", "")
    )
    enabled = os.getenv("GMAIL_ENABLED", str(settings["gmail"].get("enabled", False)))
    settings["gmail"]["enabled"] = str(enabled).lower() in ("1", "true", "yes")

    if "database" not in settings:
        settings["database"] = {}
    db = settings["database"]
    settings["database"]["url"] = os.getenv(
        "DATABASE_URL",
        f"postgresql://{db.get('user', 'banking_user')}:{db.get('password', 'banking_pass')}"
        f"@{db.get('host', 'localhost')}:{db.get('port', 5432)}/{db.get('name', 'banking_db')}",
    )

    # Keep imap/folder/allowed_senders from settings.yaml
    for key in ("imap_host", "imap_port", "folder", "max_emails", "allowed_senders"):
        if key in settings.get("gmail", {}):
            settings["gmail"][key] = settings["gmail"][key]
    
    

    return settings


# Quick check if all the details are getting retrvied or not 

# if __name__ == "__main__":
#     s = load_settings()
#     print(s['llm']['model'])
#     print(s['llm']['provider'])
#     print(s['llm']['base_url'])

    