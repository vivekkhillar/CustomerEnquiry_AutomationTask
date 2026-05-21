"""Gmail inbox pipeline: fetch unread → orchestrator → optional SMTP reply."""

from __future__ import annotations

import imaplib
import sys
from typing import Any

from utils.gmail_reader import fetch_emails
from utils.gmail_sender import extract_sender_email, send_reply_email
from workflows.orchestrator import AgentOrchestrator


# Mark one message as read in Gmail by Message-ID (best effort).
def mark_gmail_as_read(
    address: str,
    app_password: str,
    message_id: str | None,
    imap_host: str,
    imap_port: int,
    folder: str,
) -> None:
    if not message_id:
        return
    password = app_password.replace(" ", "")
    with imaplib.IMAP4_SSL(imap_host, imap_port) as imap:
        imap.login(address, password)
        imap.select(folder)
        _, data = imap.search(None, f'(HEADER Message-ID "{message_id}")')
        ids = data[0].split() if data and data[0] else []
        for num in ids:
            imap.store(num, "+FLAGS", "\\Seen")


# Read UNREAD Gmail, run LangGraph per message, optionally reply to sender.
def run_gmail_inbox(
    orchestrator: AgentOrchestrator,
    settings: dict[str, Any],
    *,
    send_reply: bool = False,
    mark_read: bool = False,
) -> None:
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
    print(f"Send replies:    {send_reply}")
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
        return

    for i, email in enumerate(emails, 1):
        recipient = extract_sender_email(email.sender)
        print("=" * 70)
        print(f"Email {i}/{len(emails)}")
        print(f"  From (raw):  {email.sender}")
        print(f"  Reply-To:    {recipient}")
        print(f"  Subject:     {email.subject}")
        print("=" * 70)

        result = orchestrator.process_email(email)
        print("\n--- Response Email ---\n")
        print(result.response_email)
        print()

        if send_reply:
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
            if mark_read:
                mark_gmail_as_read(
                    gmail["address"],
                    gmail["app_password"],
                    email.message_id,
                    gmail.get("imap_host", "imap.gmail.com"),
                    gmail.get("imap_port", 993),
                    gmail.get("folder", "INBOX"),
                )
                print("Marked as read in Gmail.")
        else:
            print(f"[dry-run] Would send reply to: {recipient}")

        print("\n--- Audit trail (last 5) ---")
        for line in result.audit_trail[-5:]:
            print(f"  {line}")
        print()

    print("Gmail processing done.")
