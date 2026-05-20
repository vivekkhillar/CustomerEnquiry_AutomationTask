from __future__ import annotations

import email
import imaplib
import logging
from email.header import decode_header
from typing import Optional

from models.schemas import EmailInput

logger = logging.getLogger(__name__)

# Decode MIME email header bytes into a readable Unicode string.
def _decode_header(value: str | None) -> str:
  if not value:
      return ""
  parts = decode_header(value)
  chunks = []
  for part, encoding in parts:
      if isinstance(part, bytes):
          chunks.append(part.decode(encoding or "utf-8", errors="replace"))
      else:
          chunks.append(part)
  return "".join(chunks)


# Extract plain-text body from a multipart or single-part email message.
def _extract_plain_body(msg: email.message.Message) -> str:
  if msg.is_multipart():
      for part in msg.walk():
          if part.get_content_type() == "text/plain":
              payload = part.get_payload(decode=True)
              if payload:
                  charset = part.get_content_charset() or "utf-8"
                  return payload.decode(charset, errors="replace")
      return ""
  payload = msg.get_payload(decode=True)
  if not payload:
      return ""
  charset = msg.get_content_charset() or "utf-8"
  return payload.decode(charset, errors="replace")


# Return True if sender matches allowed_senders list (empty list = allow all).
def _sender_allowed(sender: str, allowed: list[str]) -> bool:
  if not allowed:
      return True
  sender_lower = sender.lower()
  return any(a.lower() in sender_lower for a in allowed)

# Connect to Gmail IMAP and report UNSEEN/ALL message counts (diagnostics).
def diagnose_inbox(
    address: str,
    app_password: str,
    imap_host: str = "imap.gmail.com",
    imap_port: int = 993,
    folder: str = "INBOX",
    allowed_senders: Optional[list[str]] = None,
) -> dict:
    allowed_senders = allowed_senders or []
    password = app_password.replace(" ", "")
    result = {
        "connected": False,
        "unseen_count": 0,
        "all_count": 0,
        "allowed_senders": allowed_senders,
        "error": None,
    }
    try:
        with imaplib.IMAP4_SSL(imap_host, imap_port) as imap:
            imap.login(address, password)
            imap.select(folder)
            result["connected"] = True
            for criterion, key in (("UNSEEN", "unseen_count"), ("ALL", "all_count")):
                _, data = imap.search(None, criterion)
                ids = data[0].split() if data and data[0] else []
                result[key] = len([i for i in ids if i])
    except Exception as exc:
        result["error"] = str(exc)
    return result


# Fetch emails from Gmail via IMAP; filter by unread flag and allowed senders.
def fetch_emails(  address: str,
  app_password: str,
  imap_host: str = "imap.gmail.com",
  imap_port: int = 993,
  folder: str = "INBOX",
  limit: int = 5,
  unread_only: bool = True,
  allowed_senders: Optional[list[str]] = None,
) -> list[EmailInput]:

    allowed_senders = allowed_senders or []
    password = app_password.replace(" ", "")
    emails: list[EmailInput] = []
    skipped_senders = 0
    with imaplib.IMAP4_SSL(imap_host, imap_port) as imap:
        imap.login(address, password)
        imap.select(folder)
        criterion = "UNSEEN" if unread_only else "ALL"
        _, data = imap.search(None, criterion)
        ids = [i for i in (data[0].split() if data and data[0] else []) if i]
        if not ids:
            logger.info("No emails found for criterion=%s", criterion)
            return []
        logger.info("IMAP %s: %d message id(s), taking last %d", criterion, len(ids), limit)
        for num in ids[-limit:]:
            _, msg_data = imap.fetch(num, "(RFC822)")
            if not msg_data or not msg_data[0]:
                continue
            raw = msg_data[0][1]
            if not raw:
                continue
            msg = email.message_from_bytes(raw)
            sender = msg.get("From", "")
            if not _sender_allowed(sender, allowed_senders):
                skipped_senders += 1
                logger.info("Skipped (sender filter): %s", sender)
                continue
            subject = _decode_header(msg.get("Subject"))
            body = _extract_plain_body(msg)
            emails.append(
                EmailInput(
                    subject=subject,
                    body=body,
                    sender=sender,
                    message_id=msg.get("Message-ID"),
                )
            )
    if skipped_senders:
        logger.info(
            "Skipped %d email(s) due to allowed_senders filter", skipped_senders
        )
    logger.info("Fetched %d email(s) from Gmail", len(emails))
    return emails
