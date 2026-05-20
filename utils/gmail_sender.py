"""Send customer reply emails via Gmail SMTP (App Password)."""

from __future__ import annotations

import logging
import smtplib
from email.mime.text import MIMEText
from email.utils import formataddr, parseaddr

logger = logging.getLogger(__name__)


# Extract bare email from headers like "John Doe <john@example.com>".
def extract_sender_email(from_header: str) -> str:
    _, addr = parseaddr(from_header or "")
    return (addr or from_header or "").strip().lower()


# Send plain-text reply to the customer who sent the original enquiry.
def send_reply_email(
    *,
    smtp_host: str,
    smtp_port: int,
    from_address: str,
    app_password: str,
    to_address: str,
    subject: str,
    body: str,
    in_reply_to: str | None = None,
    display_name: str = "Customer Support",
) -> None:
    to_address = extract_sender_email(to_address)
    if not to_address or "@" not in to_address:
        raise ValueError(f"Invalid recipient address: {to_address!r}")

    reply_subject = subject.strip() or "Your banking enquiry"
    if not reply_subject.lower().startswith("re:"):
        reply_subject = f"Re: {reply_subject}"

    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = reply_subject
    msg["From"] = formataddr((display_name, from_address))
    msg["To"] = to_address
    if in_reply_to:
        msg["In-Reply-To"] = in_reply_to
        msg["References"] = in_reply_to

    password = app_password.replace(" ", "")
    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(from_address, password)
        server.sendmail(from_address, [to_address], msg.as_string())

    logger.info("Sent reply to %s (subject=%s)", to_address, reply_subject)
