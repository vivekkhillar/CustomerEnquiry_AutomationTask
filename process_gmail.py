"""
End-to-end: read UNREAD Gmail → LangGraph pipeline → reply to same sender via SMTP.

Usage:
  # .env: GMAIL_ENABLED=true, GMAIL_ADDRESS, GMAIL_APP_PASSWORD
  docker compose up -d postgres

  python process_gmail.py --dry-run          # fetch + process, print reply (no send)
  python process_gmail.py --send             # fetch + process + SMTP reply to sender
  python process_gmail.py --send --mark-read # also mark processed mail as read in Gmail
"""

from __future__ import annotations

import argparse
import logging
import sys

from models.schemas import EmailInput
from utils.config_loader import load_settings
from utils.gmail_reader import fetch_emails
from utils.gmail_sender import extract_sender_email, send_reply_email
from utils.logging_config import setup_logging
from workflows.orchestrator import AgentOrchestrator

logger = logging.getLogger(__name__)


def mark_as_read(
    address: str,
    app_password: str,
    message_id: str | None,
    imap_host: str,
    imap_port: int,
    folder: str,
) -> None:
    """Mark one message as \\Seen by Message-ID (best effort)."""
    if not message_id:
        return
    import imaplib

    password = app_password.replace(" ", "")
    with imaplib.IMAP4_SSL(imap_host, imap_port) as imap:
        imap.login(address, password)
        imap.select(folder)
        _, data = imap.search(None, f'(HEADER Message-ID "{message_id}")')
        ids = data[0].split() if data and data[0] else []
        for num in ids:
            imap.store(num, "+FLAGS", "\\Seen")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Process unread Gmail enquiries and reply to sender"
    )
    parser.add_argument(
        "--send",
        action="store_true",
        help="Send response_email to original sender via SMTP",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Process only; print reply without sending (default if --send omitted)",
    )
    parser.add_argument(
        "--mark-read",
        action="store_true",
        help="Mark email as read in Gmail after successful processing",
    )
    parser.add_argument(
        "--live-api",
        action="store_true",
        help="Use running uvicorn for banking APIs",
    )
    args = parser.parse_args()

    settings = load_settings()
    setup_logging(settings["logging"]["log_dir"], settings["logging"]["level"])
    gmail = settings.get("gmail", {})

    if not gmail.get("enabled"):
        print("Set GMAIL_ENABLED=true in .env")
        sys.exit(1)
    if not gmail.get("address") or not gmail.get("app_password"):
        print("Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in .env")
        sys.exit(1)

    allowed = gmail.get("allowed_senders") or []
    print("--- Gmail inbox pipeline ---")
    print(f"Account:         {gmail['address']}")
    print(f"Unread only:     yes")
    print(f"Allowed senders: {allowed or '(all)'}")
    print(f"Send replies:    {args.send}")
    print()

    emails = fetch_emails(
        address=gmail["address"],
        app_password=gmail["app_password"],
        imap_host=gmail.get("imap_host", "imap.gmail.com"),
        imap_port=gmail.get("imap_port", 993),
        folder=gmail.get("folder", "INBOX"),
        limit=gmail.get("max_emails", 5),
        unread_only=True,
        allowed_senders=allowed,
    )

    if not emails:
        print("No unread emails matched your filters.")
        print("Tips:")
        print("  - Mark a test email as UNREAD in Gmail")
        print("  - Ensure sender is in allowed_senders in config/settings.yaml")
        print("  - Or set allowed_senders: [] to allow any sender")
        sys.exit(0)

    orchestrator = AgentOrchestrator(settings, use_live_api=args.live_api)

    for i, email in enumerate(emails, 1):
        recipient = extract_sender_email(email.sender)
        print("=" * 70)
        print(f"Email {i}/{len(emails)}")
        print(f"  From (raw):  {email.sender}")
        print(f"  Reply-To:    {recipient}")
        print(f"  Subject:     {email.subject}")
        print("=" * 70)

        result = orchestrator.process_email(email)
        print("\n--- Generated response ---\n")
        print(result.response_email)
        print()

        if args.send:
            send_reply_email(
                smtp_host=gmail.get("smtp_host", "smtp.gmail.com"),
                smtp_port=int(gmail.get("smtp_port", 587)),
                from_address=gmail["address"],
                app_password=gmail["app_password"],
                to_address=recipient,
                subject=email.subject,
                body=result.response_email,
                in_reply_to=email.message_id,
            )
            print(f"Sent reply to: {recipient}")
        else:
            print(f"[dry-run] Would send reply to: {recipient}")

        if args.mark_read and args.send:
            mark_as_read(
                gmail["address"],
                gmail["app_password"],
                email.message_id,
                gmail.get("imap_host", "imap.gmail.com"),
                gmail.get("imap_port", 993),
                gmail.get("folder", "INBOX"),
            )
            print("Marked as read in Gmail.")

        print()

    print("Done.")


if __name__ == "__main__":
    main()
