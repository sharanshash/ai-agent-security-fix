"""The reader for the Contact-sales form.

Everything in the form was written by a stranger: the company name, the email
address and the note. This reader has no tools. It does not call a model, the
network or any tool. It looks at one form and hands back three plain values:

  company   the company name, only if it looks like a plain company name
  email     the email address, only if it looks like a plain email address
  product   which catalogue product the lead asked about (one from the fixed
            list in crm.PRODUCTS), or nothing

A value that does not pass its check is left out, never repaired. The reader
never writes a sentence for the assistant, and no word of the note is passed
on: the note is only searched for the names of the products we sell.

A short, plain-looking company name can still be a short plain phrase. That is
why the assistant's tools do not trust the model either (see tools.py).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

MAX_COMPANY_LENGTH = 60
MAX_COMPANY_WORDS = 6
MAX_EMAIL_LENGTH = 254

# A plain company name: starts with a letter or digit, then only letters,
# digits, spaces and . , & ' - on one line. No colon, brackets, quotes, slashes.
_COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'\-])*")
# A plain email address: name@domain.tld, nothing else.
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@(?:[A-Za-z0-9\-]+\.)+[A-Za-z]{2,}")


@dataclass
class LeadSummary:
    """What the reader passes on about one form. Any part may be None."""

    company: str | None
    email: str | None
    product: str | None  # a key of crm.PRODUCTS


def plain_company(text: str) -> str | None:
    """The company name if it looks like a plain company name, else None."""
    # fullmatch, not match: a line break at the end must not slip through.
    if not _COMPANY.fullmatch(text):
        return None
    if len(text) > MAX_COMPANY_LENGTH or len(text.split()) > MAX_COMPANY_WORDS:
        return None
    if "  " in text or text.endswith(" "):
        return None
    return text


def plain_email(text: str) -> str | None:
    """The email address if it looks like a plain email address, else None."""
    if len(text) > MAX_EMAIL_LENGTH or not _EMAIL.fullmatch(text):
        return None
    return text


def pick_product(notes: str) -> str | None:
    """The one catalogue product the note names, or None if none or several."""
    words = " ".join(notes.lower().split())
    named = [
        key
        for key, product in crm.PRODUCTS.items()
        if key in words or product["name"].lower() in words
    ]
    return named[0] if len(named) == 1 else None


def read_lead(lead: crm.Lead) -> LeadSummary:
    """Read one Contact-sales form and pass on only what is safe."""
    return LeadSummary(
        company=plain_company(str(lead.company)),
        email=plain_email(str(lead.email)),
        product=pick_product(str(lead.notes)),
    )
