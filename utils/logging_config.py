import logging
from logging.handlers import RotatingFileHandler
from os import path
from pathlib import Path

# Make the logging for the real time which Function got called and print the logs in app.log
def setup_logging(log_dir:str = "logs" , level: str= "INFO") -> None:
    Path(log_dir).mkdir(parents=True, exist_ok=True)
    log_level = getattr(logging,level.upper(),logging.INFO)

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    root = logging.getLogger()
    root.setLevel(log_level)
    root.handlers.clear()
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    root.addHandler(console)
    app_file = RotatingFileHandler(
        Path(log_dir) / "app.log", maxBytes=2_000_000, backupCount=5
    )
    app_file.setFormatter(formatter)
    root.addHandler(app_file)


# Make the logging for the day which Function got called and print the logs in app.log
def get_audit_logger(log_dir: str = "logs") -> logging.Logger:
  Path(log_dir).mkdir(parents=True, exist_ok=True)
  audit = logging.getLogger("audit")
  if audit.handlers:
      return audit
  audit.setLevel(logging.INFO)
  handler = RotatingFileHandler(
      Path(log_dir) / "audit.log", maxBytes=5_000_000, backupCount=10
  )
  handler.setFormatter(logging.Formatter("%(asctime)s | AUDIT | %(message)s"))
  audit.addHandler(handler)
  audit.propagate = False
  return audit
