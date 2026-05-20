"""
Test Gmail UNREAD fetch.

Run from project root:
  python check_unread_emails.py
"""

import logging

from utils.config_loader import get_env_source, load_settings
from utils.gmail_reader import diagnose_inbox, fetch_emails
from utils.logging_config import setup_logging


# Test Gmail IMAP: diagnose inbox counts and fetch unread vs all emails.
def main() -> None:
    settings = load_settings()
    setup_logging(settings["logging"]["log_dir"], settings["logging"]["level"])
    logging.getLogger().setLevel(logging.INFO)

    gmail = settings.get("gmail", {})

    print("--- Gmail config ---")
    print("Env loaded from:", get_env_source())
    print("Enabled:", gmail.get("enabled"))
    print("Address:", gmail.get("address") or "(missing)")
    print("Has password:", bool(gmail.get("app_password")))
    print("Allowed senders:", gmail.get("allowed_senders") or "(all — no filter)")
    print()

    if not gmail.get("enabled"):
        print("FIX: Set GMAIL_ENABLED=true in .env (copy from .env.example)")
        raise SystemExit(1)
    if not gmail.get("address") or not gmail.get("app_password"):
        print("FIX: Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in .env")
        print("     Create .env:  copy .env.example .env")
        raise SystemExit(1)

    print("--- IMAP inbox diagnosis ---")
    diag = diagnose_inbox(
        address=gmail["address"],
        app_password=gmail["app_password"],
        imap_host=gmail.get("imap_host", "imap.gmail.com"),
        imap_port=gmail.get("imap_port", 993),
        folder=gmail.get("folder", "INBOX"),
        allowed_senders=[],
    )
    if diag.get("error"):
        print("CONNECTION ERROR:", diag["error"])
        print()
        print("Common fixes:")
        print("  - Use Google App Password (not normal Gmail password)")
        print("  - Enable 2-Step Verification, then create App Password")
        print("  - Gmail Settings → Enable IMAP")
        raise SystemExit(1)

    print("Connected:", diag["connected"])
    print("Unread in inbox (UNSEEN):", diag["unseen_count"])
    print("Total in inbox (ALL):", diag["all_count"])
    print()

    allowed = gmail.get("allowed_senders") or []
    if allowed:
        print("NOTE: allowed_senders is set — only these senders are kept:", allowed)
        print("      Set allowed_senders: [] in config/settings.yaml to allow all.")
        print()

    unread = fetch_emails(
        address=gmail["address"],
        app_password=gmail["app_password"],
        imap_host=gmail.get("imap_host", "imap.gmail.com"),
        imap_port=gmail.get("imap_port", 993),
        folder=gmail.get("folder", "INBOX"),
        limit=gmail.get("max_emails", 5),
        unread_only=True,
        allowed_senders=allowed,
    )

    all_mail = fetch_emails(
        address=gmail["address"],
        app_password=gmail["app_password"],
        imap_host=gmail.get("imap_host", "imap.gmail.com"),
        imap_port=gmail.get("imap_port", 993),
        folder=gmail.get("folder", "INBOX"),
        limit=gmail.get("max_emails", 5),
        unread_only=False,
        allowed_senders=allowed,
    )

    print(f"UNREAD emails after filter: {len(unread)}")
    print(f"ALL emails after filter (last {gmail.get('max_emails', 5)}): {len(all_mail)}")
    print()

    if diag["unseen_count"] > 0 and len(unread) == 0:
        print("You HAVE unread mail in Gmail, but none passed your allowed_senders filter.")
        print("Fix: set allowed_senders: [] in config/settings.yaml")
    elif diag["unseen_count"] == 0:
        print("No unread mail in Gmail. Mark an email as unread, then run again.")
    elif unread:
        print("Unread fetch is working:")
        for i, e in enumerate(unread, 1):
            print(f"  {i}. From: {e.sender}")
            print(f"     Subject: {e.subject}")
            print(f"     Body: {e.body[:80]!r}...")


if __name__ == "__main__":
    main()
