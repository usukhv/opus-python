"""Text helpers: the normalization Opus rules use for keywords, and SMS segment counting."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Literal

# Mongolian Cyrillic letters NFKD does not decompose; people often type them as the plain letters.
_FOLD = str.maketrans({"ө": "о", "ү": "у"})


def normalize(text: str) -> str:
    """The text as Opus compares keywords (`automation.Normalize`): marks dropped (NFKD), lower case, the Mongolian
    letters o and u with or without their marks the same, anything not a letter or a digit a space, single spaces."""
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    folded = stripped.casefold().translate(_FOLD)
    spaced = "".join(ch if ch.isalnum() else " " for ch in folded)
    return " ".join(spaced.split())


# The GSM 03.38 default alphabet, and its extension table whose characters take two septets.
_GSM_BASIC = set(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
_GSM_EXTENDED = set("^{}\\[~]|€\f")


@dataclass(frozen=True)
class SmsSize:
    """How an SMS of the text is sent: its encoding, its length in that encoding's units and its segments."""

    encoding: Literal["gsm7", "ucs2"]
    characters: int
    segments: int


def sms_segments(text: str) -> SmsSize:
    """GSM-7 when every character is in the GSM alphabet (160 per message, 153 per part of a longer one; the
    extension table counts two); UCS-2 otherwise (70 per message, 67 per part, in UTF-16 code units). Mongolian
    Cyrillic is always UCS-2."""
    if all(ch in _GSM_BASIC or ch in _GSM_EXTENDED for ch in text):
        units = sum(2 if ch in _GSM_EXTENDED else 1 for ch in text)
        single, part, encoding = 160, 153, "gsm7"
    else:
        units = len(text.encode("utf-16-le")) // 2
        single, part, encoding = 70, 67, "ucs2"
    segments = 1 if units <= single else -(-units // part)
    return SmsSize("gsm7" if encoding == "gsm7" else "ucs2", units, segments)
