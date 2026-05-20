# Mask account number, showing only the last N digits (e.g. XXXX7890).
def  mask_account(account_number: str,visible_digits: int = 4) -> str:
    account_number= account_number.strip()
    if len(account_number) <= visible_digits:
        return "X"*len(account_number)
    return "X"*(len(account_number)-visible_digits) + account_number[-visible_digits:]

# Mask card number, showing only the last N digits for customer-facing replies.
def mask_card(card_number: str ,visible_digits: int = 4) -> str:
    card_number = card_number.replace(" ", "")
    if len(card_number) <= visible_digits:
        return "X" * len(card_number)
    return "X" * (len(card_number) - visible_digits) + card_number[-visible_digits:]