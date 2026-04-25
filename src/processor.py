import json
import anthropic
import base64
from dataclasses import dataclass, field
from pathlib import Path

EXTRACTION_PROMPT = """\
Extract information from this financial document and respond with ONLY valid JSON \
(no markdown fences, no explanation):

{
  "type": "statement|receipt|tax|invoice|bank|unknown",
  "issuer": "institution or merchant name",
  "date": "YYYY-MM-DD",
  "period_start": "YYYY-MM-DD or null",
  "period_end": "YYYY-MM-DD or null",
  "currency": "3-letter code e.g. HKD",
  "total": 0.00,
  "language": "English",
  "confidence": "high|low",
  "transactions": [
    {
      "date": "YYYY-MM-DD",
      "merchant": "name",
      "amount": 0.00,
      "currency": "HKD",
      "foreign_amount": null,
      "foreign_currency": null
    }
  ],
  "summary_markdown": "# Title\\nPeriod: ...\\nTotal: ...\\n\\n| Date | Merchant | Amount |\\n|---|---|---|\\n| ... |"
}

Rules:
- Set confidence to low if the document is blurry or key fields cannot be read
- For single receipts with no transaction list, add one transaction entry with the receipt total
- All monetary amounts as plain numbers, no currency symbols
- summary_markdown must be a complete readable markdown summary of the document
"""

SUPPORTED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".webp"}


@dataclass
class Transaction:
    date: str
    merchant: str
    amount: float
    currency: str
    foreign_amount: float | None = None
    foreign_currency: str | None = None


@dataclass
class DocumentResult:
    type: str
    issuer: str
    date: str
    currency: str
    total: float
    language: str
    transactions: list[Transaction] = field(default_factory=list)
    period_start: str | None = None
    period_end: str | None = None
    confidence: str = "high"
    raw_summary: str = ""


def parse_claude_response(text: str) -> DocumentResult:
    try:
        data = json.loads(text.strip())
    except json.JSONDecodeError as e:
        raise ValueError(f"Could not parse Claude response as JSON: {e}\nResponse: {text[:300]}")

    transactions = [
        Transaction(
            date=t["date"],
            merchant=t["merchant"],
            amount=float(t["amount"]),
            currency=t["currency"],
            foreign_amount=t.get("foreign_amount"),
            foreign_currency=t.get("foreign_currency"),
        )
        for t in data.get("transactions", [])
    ]

    return DocumentResult(
        type=data["type"],
        issuer=data["issuer"],
        date=data["date"],
        currency=data["currency"],
        total=float(data["total"]),
        language=data["language"],
        transactions=transactions,
        period_start=data.get("period_start"),
        period_end=data.get("period_end"),
        confidence=data.get("confidence", "high"),
        raw_summary=data.get("summary_markdown", ""),
    )


IMAGE_MEDIA_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


def _to_base64(path: Path) -> str:
    return base64.standard_b64encode(path.read_bytes()).decode("utf-8")


def _build_content(path: Path) -> list[dict]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return [{"type": "document", "source": {
            "type": "base64", "media_type": "application/pdf", "data": _to_base64(path)
        }}]
    media_type = IMAGE_MEDIA_TYPES.get(suffix)
    if media_type:
        return [{"type": "image", "source": {
            "type": "base64", "media_type": media_type, "data": _to_base64(path)
        }}]
    raise ValueError(f"Unsupported file type: {suffix}. Supported: .pdf, .jpg, .jpeg, .png, .webp")


def process_document(file_path: Path | str, api_key: str) -> DocumentResult:
    path = Path(file_path)
    client = anthropic.Anthropic(api_key=api_key)
    content = _build_content(path)
    content.append({"type": "text", "text": EXTRACTION_PROMPT})
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": content}],
    )
    return parse_claude_response(response.content[0].text)
