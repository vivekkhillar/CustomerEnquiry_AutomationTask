import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

# Load the Enviorment Varriable 
load_dotenv()

project_root = Path(__file__).resolve().parent.parent # Find the Project root
default_yaml_path = project_root/"config"/"settings.yaml" # Find the project yaml root


# Load all the defaults setting by loading the .env.example

def load_settings(path:Path | None =  None) -> dict[str,Any]:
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
    settings["gmail"]["enabled"] = enabled.lower() in ("1", "true", "yes")

    return settings


# Quick check if all the details are getting retrvied or not 

# if __name__ == "__main__":
#     s = load_settings()
#     print(s['llm']['model'])
#     print(s['llm']['provider'])
#     print(s['llm']['base_url'])

    