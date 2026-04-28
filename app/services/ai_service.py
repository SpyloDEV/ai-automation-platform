import re
from typing import Any


class MockAIService:
    def classify_text(self, text: str) -> dict[str, Any]:
        normalized = text.lower()
        if any(term in normalized for term in ["invoice", "total", "due date"]):
            category = "invoice"
            confidence = 0.92
            reason = "Detected invoice number, total amount, and due date"
        elif any(term in normalized for term in ["contract", "agreement", "signature"]):
            category = "contract"
            confidence = 0.88
            reason = "Detected contract language and signature terms"
        elif any(term in normalized for term in ["receipt", "paid", "payment"]):
            category = "receipt"
            confidence = 0.84
            reason = "Detected payment and receipt indicators"
        else:
            category = "general"
            confidence = 0.61
            reason = "No specialized business document pattern matched"
        return {"category": category, "confidence": confidence, "reason": reason}

    def extract_fields(self, text: str) -> dict[str, Any]:
        invoice_match = re.search(r"(?:invoice|inv)[\s:#-]*([A-Z0-9-]+)", text, re.I)
        total_match = re.search(
            r"(?:total|amount)[\s:$€-]*([0-9]+(?:\.[0-9]{2})?)", text, re.I
        )
        email_match = re.search(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", text)
        fields = {
            "invoice_number": invoice_match.group(1) if invoice_match else None,
            "total_amount": float(total_match.group(1)) if total_match else None,
            "contact_email": email_match.group(0) if email_match else None,
        }
        missing = [key for key, value in fields.items() if value is None]
        confidence = round(0.95 - (0.12 * len(missing)), 2)
        return {"fields": fields, "missing_fields": missing, "confidence": confidence}

    def summarize(self, text: str) -> dict[str, Any]:
        summary = text.strip().replace("\n", " ")[:220]
        return {"summary": summary, "confidence": 0.8 if summary else 0.2}
