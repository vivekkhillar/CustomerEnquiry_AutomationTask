import re

# Clean email text: strip HTML, normalize whitespace, return (cleaned, lowercase).
def preprocess_email(subject: str, body: str) -> tuple[str,str]:
    
    combined = f"{subject}\n{body}".strip()
    combined = re.sub(r"<[^>]+>", " ", combined)           # strip HTML
    combined = re.sub(r"\s+", " ", combined)                 # collapse whitespace
    combined = re.sub(r"[^\w\s@.,:/\-₹$%&()]", " ", combined)
    cleaned = combined.strip()
    
    return cleaned, cleaned.lower()
