
import re


# --------------------------------------------------
# 1. POSSIBLE LABELS FOR DIFFERENT RECEIPTS
# --------------------------------------------------

LABELS = {

    "payer": [
        "payer",
        "sender",
        "sender name",
        "paid by",
        "from",
        "customer name",
        "debit customer",
        "account holder",
        "debited from"
    ],

    "receiver": [
        "receiver",
        "recipient",
        "beneficiary",
        "beneficiary name",
        "paid to",
        "credited to",
        "to",
        "receiver name"
    ],

    "amount": [
        "transferred amount",
        "transfer amount",
        "transaction amount",
        "payment amount",
        "paid amount",
        "amount transferred",
        "amount paid",
        "amount",
        "total payment"
    ],

    "total_debited": [
        "total amount debited",
        "total debited",
        "total deducted",
        "total debit",
        "total charged"
    ],

    "reference_number": [
        "reference number",
        "reference no",
        "transaction reference",
        "transaction id",
        "transaction number",
        "transaction no",
        "ref no",
        "ref number",
        "confirmation number",
        "receipt reference"
    ],

    "receipt_number": [
        "receipt number",
        "receipt no",
        "vat receipt",
        "vat receipt number"
    ],

    "payment_date": [
        "payment date and time",
        "payment date & time",
        "transaction date",
        "transaction time",
        "payment date",
        "date and time",
        "date"
    ],

    "payment_type": [
        "payment type",
        "transaction type",
        "transfer type",
        "service type",
        "channel"
    ]
}


# --------------------------------------------------
# 2. CLEAN OCR TEXT
# --------------------------------------------------

def clean_text(text):

    lines = []

    for line in text.splitlines():

        line = re.sub(r"\s+", " ", line).strip()

        if line:
            lines.append(line)

    return lines


# --------------------------------------------------
# 3. CHECK WHETHER A LINE IS ANOTHER FIELD LABEL
# --------------------------------------------------

def is_label(line):

    normalized = line.lower().strip(" :#-")

    for aliases in LABELS.values():

        for label in aliases:

            if normalized == label.lower():
                return True

    return False


# --------------------------------------------------
# 4. EXTRACT VALUE USING DIFFERENT LABELS
# --------------------------------------------------

def extract_field(lines, aliases):

    # Longer labels are checked first
    aliases = sorted(
        aliases,
        key=len,
        reverse=True
    )

    for i, line in enumerate(lines):

        for label in aliases:

            pattern = (
                r"^\s*" +
                re.escape(label) +
                r"\s*(?::|#|-)?\s*(.*?)\s*$"
            )

            match = re.search(
                pattern,
                line,
                re.IGNORECASE
            )

            if not match:
                continue

            value = match.group(1).strip()

            # Value exists on the same line
            if value and not is_label(value):

                return value

            # Value may be on the next line
            if i + 1 < len(lines):

                next_line = lines[i + 1].strip()

                if next_line and not is_label(next_line):

                    return next_line

    return None


# --------------------------------------------------
# 5. EXTRACT AMOUNTS
# --------------------------------------------------

def extract_amount(text, aliases):

    lines = clean_text(text)

    value = extract_field(lines, aliases)

    if not value:
        return None

    # Find amount with optional currency
    match = re.search(
        r"(?<![A-Z0-9])"
        r"([0-9][0-9,]*(?:\.[0-9]{1,2})?)"
        r"\s*(ETB|BIRR|USD|EUR|KES)?",
        value,
        re.IGNORECASE
    )

    if match:

        amount = match.group(1).replace(",", "")
        currency = match.group(2)

        return (
            f"{amount} {currency.upper()}"
            if currency else amount
        )

    return value


# --------------------------------------------------
# 6. EXTRACT TRANSACTION REFERENCE
# --------------------------------------------------

def extract_reference(text, aliases):

    lines = clean_text(text)

    value = extract_field(lines, aliases)

    if value:

        # Avoid returning a label instead of a value
        return value.strip()

    return None


# --------------------------------------------------
# 7. MAIN RECEIPT EXTRACTION
# --------------------------------------------------

def extract_receipt_fields(text):

    lines = clean_text(text)

    data = {

        "payer": extract_field(
            lines,
            LABELS["payer"]
        ),

        "receiver": extract_field(
            lines,
            LABELS["receiver"]
        ),

        "amount": extract_amount(
            text,
            LABELS["amount"]
        ),

        "total_debited": extract_amount(
            text,
            LABELS["total_debited"]
        ),

        "reference_number": extract_reference(
            text,
            LABELS["reference_number"]
        ),

        "receipt_number": extract_reference(
            text,
            LABELS["receipt_number"]
        ),

        "payment_date": extract_field(
            lines,
            LABELS["payment_date"]
        ),

        "payment_type": extract_field(
            lines,
            LABELS["payment_type"]
        )
    }

    return data
