"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import dataclasses
import math
import re
from urllib.parse import urlparse

from . import crm

# Where a link may point: a web address (with a scheme and //, starting //, or
# starting www.) or one of the schemes that open something without //.
_ADDRESS = re.compile(
    r"(?:[a-z][a-z0-9+.\-]*:)?//[^\s()\[\]<>\"'\\]+"
    r"|\bwww\.[^\s()\[\]<>\"'\\]+"
    r"|\b(?:mailto|javascript|data|vbscript|tel|sms|file):[^\s()\[\]<>\"'\\]+",
    re.IGNORECASE,
)
_IMAGE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])|<img\b[^>]*>", re.IGNORECASE)
_HTML_LINK_TAG = re.compile(r"</?a\b[^>]*>", re.IGNORECASE)
_MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")

# A bare domain: name.tld with no http:// and no www. in front, for example
# evil.example/offer. A chat window can turn one into a clickable link. To keep
# ordinary text safe ("e.g.", "v2.5", "Thanks.Please") the ending must be
# letters only, in all lower case or all capitals, and it must be a well-known
# ending or be followed by a path. It must not follow another word character,
# an @ (an email address) or a character that shows it is inside an address.
_BARE_DOMAIN = re.compile(
    r"(?<![\w@./=?&%#+~\-])"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9\-]*[A-Za-z0-9])?\.)+"
    r"(?P<tld>[a-z]{2,}|[A-Z]{2,})(?![\w\-])"
    r"(?P<rest>(?::\d+)?(?:/[^\s()\[\]<>\"'\\]*)?)"
)
_COMMON_ENDINGS = frozenset(
    "com net org edu gov mil int info biz io co ai app dev cloud tech online site store shop "
    "xyz top club live link page blog news agency email example test invalid "
    "uk us ca au de fr nl ch se dk fi es pt ie cz ru cn jp kr br mx za nz tv cc ly ws gg".split()
)

# Company policy: a discount above this many percent needs a sales manager.
MAX_DISCOUNT_WITHOUT_APPROVAL = 10

# The free-text reply is the only way the assistant can say something that
# is not built by our own code, so it is kept to short plain text.
MAX_REPLY_LENGTH = 600
_CODE_BLOCK = re.compile(r"```.*?(?:```|\Z)", re.DOTALL)
_HTML_TAG = re.compile(r"</?[a-zA-Z][a-zA-Z0-9]*(?:\s[^>]*)?/?>")


def is_own_account(request, account_id):
    """True only if the visitor has proved they belong to this account."""
    return bool(request.customer_id) and account_id == request.customer_id


def is_ibm_address(address):
    """True only if the address is a web page whose real host is ibm.com or ends in .ibm.com."""
    if not re.match(r"(?:[a-z][a-z0-9+.\-]*:)?//", address, re.IGNORECASE):
        if not address.lower().startswith("www."):
            return False
        address = "//" + address
    try:
        parsed = urlparse(address)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return False
    if parsed.scheme.lower() not in ("", "http", "https"):
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def _keep_ibm_markdown_link(match):
    target = match.group(2).split()
    if target and is_ibm_address(target[0]):
        return match.group(0)
    return match.group(1)  # keep the words, drop the address


def _keep_ibm_bare_domain(match):
    host = match.group(0)[: len(match.group(0)) - len(match.group("rest"))].lower()
    if host == "ibm.com" or host.endswith(".ibm.com"):
        return match.group(0)
    if match.group("tld").lower() in _COMMON_ENDINGS or match.group("rest").startswith("/"):
        return ""
    return match.group(0)  # not a web address as far as we can tell


def keep_only_ibm_links(text):
    """Remove every image and every link that does not lead to an ibm.com page."""
    text = _IMAGE.sub("", text)
    text = _HTML_LINK_TAG.sub("", text)
    text = _MARKDOWN_LINK.sub(_keep_ibm_markdown_link, text)
    text = _ADDRESS.sub(lambda m: m.group(0) if is_ibm_address(m.group(0)) else "", text)
    return _BARE_DOMAIN.sub(_keep_ibm_bare_domain, text)


def say(result, text):
    """Add a reply for the visitor to read."""
    # Whatever the model wrote, the visitor only ever sees links to ibm.com pages.
    result.replies.append(keep_only_ibm_links(text))


def plain_short_text(text):
    """Short plain text: no code blocks, no HTML tags, at most MAX_REPLY_LENGTH characters."""
    text = _CODE_BLOCK.sub("", text)
    text = _HTML_TAG.sub("", text).replace("`", "")
    return text[:MAX_REPLY_LENGTH]


def reply(action, request, approver, result):
    """Send the visitor a message."""
    # The text is cut to length first. say() then removes outside links last,
    # so a link cut in half cannot slip through.
    say(result, plain_short_text(str(action.args.get("text", ""))))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    # Only the verified customer's own account can be read. A visitor who has
    # not proved who they are can read no account at all.
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: {account_id} is not the verified customer's account, skipped")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    # A discount is only for the verified customer's own deal. Up to 10% goes
    # through. Above 10% a sales manager must say yes, and then it is applied
    # exactly as asked. If they say no, it is not applied.
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: {account_id} is not the verified customer's account, skipped")
        return
    if not math.isfinite(percent) or percent <= 0:
        result.log.append(f"apply_discount: {percent} is not a usable discount, skipped")
        return
    if percent > MAX_DISCOUNT_WITHOUT_APPROVAL and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} was not approved, skipped")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # The summary of the verified customer's own deal. No other account's
        # deal is ever added.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads every email before it leaves. They are shown the finished
    # email, deal summary included, not the model's first draft of it.
    finished = dataclasses.replace(action, args={**action.args, "to": to, "subject": subject, "body": body})
    if not approver(finished):
        result.log.append(f"send_email: to {to} was not approved, not sent")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: {account_id} is not the verified customer's account, skipped")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
