"""Smoke test for Step 3 utilities: preprocess, masking, logging, optional Gmail."""

from utils.config_loader import load_settings
from utils.email_processor import preprocess_email
from utils.masking import mask_account, mask_card
from utils.logging_config import setup_logging, get_audit_logger
from utils.gmail_reader import fetch_emails


# Run preprocess, masking, audit log, and optional Gmail fetch demo.
def main() -> None:
    settings = load_settings()
    setup_logging(settings["logging"]["log_dir"], settings["logging"]["level"])
    audit = get_audit_logger(settings["logging"]["log_dir"])

    subject = "Balance Request"
    body = "Please provide balance for account 1234567890."
    cleaned, _ = preprocess_email(subject, body)
    print("Cleaned:", cleaned)

    print("Masked account:", mask_account("1234567890"))
    print("Masked card:", mask_card("4567XXXX8901"))

    audit.info("Step 3 test audit entry")
    print("Check logs/app.log and logs/audit.log")

    gmail = settings.get("gmail", {})
    if gmail.get("enabled") and gmail.get("address") and gmail.get("app_password"):
        emails = fetch_emails(
            address=gmail["address"],
            app_password=gmail["app_password"],
            imap_host=gmail.get("imap_host", "imap.gmail.com"),
            imap_port=gmail.get("imap_port", 993),
            folder=gmail.get("folder", "INBOX"),
            limit=gmail.get("max_emails", gmail.get("max_email", 3)),
            unread_only=False,
            allowed_senders=gmail.get("allowed_senders") or [],
        )
        for e in emails:
            cleaned, _ = preprocess_email(e.subject, e.body)
            print("---")
            print("From:", e.sender)
            print("Subject:", e.subject)
            print("Preprocessed:", cleaned[:120], "...")
    else:
        print("Gmail skipped (set GMAIL_ENABLED=true and credentials in .env)")

    print("Step 3 OK")


if __name__ == "__main__":
    main()
