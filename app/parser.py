from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from difflib import get_close_matches
from typing import Dict, List


PAKISTAN_CITIES = [
    "lahore", "karachi", "islamabad", "rawalpindi", "faisalabad",
    "multan", "gujranwala", "sialkot", "peshawar", "quetta",
    "hyderabad", "bahawalpur", "sargodha", "gujrat", "sukkur",
    "rahim yar khan", "okara", "sahiwal", "sheikhupura"
]

PRODUCT_HINTS = [
    "shirt", "dress", "abaya", "kurti", "suit", "jeans", "shoes",
    "bag", "watch", "perfume", "cream", "serum", "lotion", "charger",
    "case", "cover", "headphones", "dupatta", "jewellery", "ring"
]


@dataclass
class ParsedOrder:
    customer_name: str
    phone: str
    city: str
    address: str
    items: str
    quantity: int
    cod_amount: int
    notes: str
    risk_score: int
    risk_label: str


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw)

    if digits.startswith("0092"):
        digits = "92" + digits[4:]

    if digits.startswith("92") and len(digits) == 12:
        return "+" + digits

    if digits.startswith("03") and len(digits) == 11:
        return "+92" + digits[1:]

    if digits.startswith("3") and len(digits) == 10:
        return "+92" + digits

    return raw.strip()


def find_phone(text: str) -> str:
    patterns = [
        r"(?:\+92|0092|92|0)?3\d{2}[-\s]?\d{7}",
        r"(?:phone|mobile|contact|number|cell)\s*[:\-]?\s*([+0-9\-\s]{10,18})",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            value = match.group(1) if match.lastindex else match.group(0)
            return normalize_phone(value)

    return ""


def find_amount(text: str) -> int:
    patterns = [
        r"(?:cod|total|amount|bill|price|rs|pkr)\s*[:\-]?\s*(?:rs\.?|pkr)?\s*([0-9,]{3,7})",
        r"([0-9,]{3,7})\s*(?:rs|pkr|rupees)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return int(match.group(1).replace(",", ""))

    return 0


def find_quantity(text: str) -> int:
    patterns = [
        r"(?:qty|quantity|pcs|pieces)\s*[:\-]?\s*(\d{1,2})",
        r"(\d{1,2})\s*(?:pcs|pieces)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return max(1, int(match.group(1)))

    return 1


def find_city(text: str) -> str:
    lowered = text.lower()

    for city in PAKISTAN_CITIES:
        if re.search(rf"\b{re.escape(city)}\b", lowered):
            return city.title()

    city_line = re.search(r"(?:city|shehar)\s*[:\-]?\s*([A-Za-z ]{3,25})", text, flags=re.IGNORECASE)
    if city_line:
        return city_line.group(1).strip().title()

    return ""


def find_customer_name(lines: List[str]) -> str:
    explicit = re.search(
        r"(?:name|customer|receiver|recipient)\s*[:\-]?\s*([A-Za-z .]{3,40})",
        "\n".join(lines),
        flags=re.IGNORECASE,
    )

    if explicit:
        return explicit.group(1).strip().title()

    for line in lines:
        clean = line.strip()
        if not clean:
            continue

        if re.search(r"\d", clean):
            continue

        if any(word in clean.lower() for word in ["address", "city", "cod", "total", "order", "item", "qty", "phone"]):
            continue

        words = clean.split()
        if 1 <= len(words) <= 4 and len(clean) <= 40:
            return clean.title()

    return "Unknown Customer"


def find_address(lines: List[str]) -> str:
    joined = "\n".join(lines)

    address_match = re.search(
        r"(?:address|addr|location)\s*[:\-]?\s*(.+)",
        joined,
        flags=re.IGNORECASE,
    )

    if address_match:
        value = address_match.group(1).strip()
        if value:
            return value

    address_keywords = ["street", "road", "block", "phase", "house", "flat", "near", "sector", "town", "colony", "mohalla"]

    candidates = []

    for line in lines:
        lowered = line.lower()
        if any(keyword in lowered for keyword in address_keywords):
            candidates.append(line.strip())

    return ", ".join(candidates)


def find_items(lines: List[str]) -> str:
    explicit_items = []

    for line in lines:
        lowered = line.lower()
        if re.search(r"(?:item|product|order)\s*[:\-]", lowered):
            explicit_items.append(re.sub(r"^[^:\-]+[:\-]\s*", "", line).strip())
        elif any(hint in lowered for hint in PRODUCT_HINTS):
            explicit_items.append(line.strip())

    if explicit_items:
        return "; ".join(dict.fromkeys(explicit_items))

    return "General item"


def risk_assessment(parsed: Dict[str, object]) -> tuple[int, str, str]:
    score = 0
    reasons = []

    if not parsed["phone"]:
        score += 35
        reasons.append("missing phone")

    if not parsed["address"]:
        score += 30
        reasons.append("missing address")

    if not parsed["city"]:
        score += 15
        reasons.append("missing city")

    if int(parsed["cod_amount"]) == 0:
        score += 10
        reasons.append("missing COD amount")

    if int(parsed["cod_amount"]) >= 10000:
        score += 20
        reasons.append("high COD amount")

    if parsed["customer_name"] == "Unknown Customer":
        score += 10
        reasons.append("missing customer name")

    score = min(score, 100)

    if score >= 65:
        label = "High"
    elif score >= 30:
        label = "Medium"
    else:
        label = "Low"

    notes = ", ".join(reasons) if reasons else "clean order"

    return score, label, notes


def parse_order_message(message: str) -> ParsedOrder:
    lines = [line.strip() for line in message.splitlines() if line.strip()]

    parsed: Dict[str, object] = {
        "customer_name": find_customer_name(lines),
        "phone": find_phone(message),
        "city": find_city(message),
        "address": find_address(lines),
        "items": find_items(lines),
        "quantity": find_quantity(message),
        "cod_amount": find_amount(message),
    }

    risk_score, risk_label, risk_notes = risk_assessment(parsed)

    return ParsedOrder(
        customer_name=str(parsed["customer_name"]),
        phone=str(parsed["phone"]),
        city=str(parsed["city"]),
        address=str(parsed["address"]),
        items=str(parsed["items"]),
        quantity=int(parsed["quantity"]),
        cod_amount=int(parsed["cod_amount"]),
        notes=risk_notes,
        risk_score=risk_score,
        risk_label=risk_label,
    )
