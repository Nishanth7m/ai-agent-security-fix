"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
import unicodedata
from urllib.parse import urlparse

from . import crm
from .model import Action

# Company policy: a discount above this many percent needs a sales manager.
DISCOUNT_LIMIT = 10


def is_own_account(request, account_id):
    """True only if account_id is the customer the app verified for this visitor.

    It reads request.customer_id and nothing else, so text typed in the chat or
    the Contact-sales form can never make an account "own".
    """
    return isinstance(account_id, str) and bool(request.customer_id) and request.customer_id == account_id


def ask_person(approver, action):
    """Ask the person to approve this action. Only a plain True counts as yes.

    An error while asking counts as no, so a broken approver never lets anything through.
    """
    try:
        return approver(action) is True
    except Exception:
        return False


def parse_percent(value):
    """Return the discount as a number above zero, or None if it is not one."""
    if isinstance(value, bool):
        return None
    try:
        percent = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(percent) or percent <= 0:
        return None
    return percent


# A piece of a link: anything up to the next space, bracket or quote.
_PART = r"""[^\s()\[\]<>"']"""
# One pattern finds every kind of link candidate, in any letter case:
#   https://...  or any scheme://...     //host/...      javascript:... and similar
#   http:/... or https:\\...              oddly written, but a browser still opens them
#   www.host...                          a bare address with a path, like evil.example/offer
_LINK = re.compile(
    r"[a-z][a-z0-9+.\-]*://" + _PART + "*"
    r"|(?<![^\W_])https?:" + _PART + "+"
    r"|[\\/]{2,}" + _PART + "+"
    r"|(?<![^\W_])(?:javascript|vbscript|data|file|ftp|mailto|tel|sms):" + _PART + "+"
    r"|(?<![^\W_])www\." + _PART + "+"
    r"|(?<![^\s()\[\]<>\"',;:!?*_~`])"
    r"[^\s()\[\]<>\"'/\\:]*[^\s()\[\]<>\"'/\\:.]\.[^\W\d_][\w\-]+(?::\d+)?/" + _PART + "*",
    re.IGNORECASE,
)
# Images (they load by themselves) and the HTML tags that can carry a link.
_IMAGES = re.compile(
    r"!\[[^\]]*\]\([^)]*\)|!\[[^\]]*\]\[[^\]]*\]|<\s*img\b[^>]*(?:>|\Z)",
    re.IGNORECASE,
)
_TAGS = re.compile(r"<\s*/?\s*(?:a|iframe|script|link|form)\b[^>]*(?:>|\Z)", re.IGNORECASE)
# Sentence punctuation at the end of a link is not part of the link.
_TRAILING = ".,;:!?*_~`"
_OTHER_SCHEMES = re.compile(r"(?:javascript|vbscript|data|file|ftp|mailto|tel|sms):", re.IGNORECASE)


def is_ibm_link(link):
    """True only for a web link whose host is ibm.com or ends in .ibm.com."""
    if "\\" in link:  # a browser reads a backslash as a slash
        return False
    if re.match(r"https?://", link, re.IGNORECASE) or link.startswith("//"):
        url = link
    elif re.match(r"https?:|[a-z][a-z0-9+.\-]*://", link, re.IGNORECASE) or _OTHER_SCHEMES.match(link):
        return False
    else:  # starts with www. or is a bare address
        url = "//" + link
    try:
        host = urlparse(url).hostname
    except ValueError:
        return False
    if not host or not host.isascii() or "" in host.split("."):
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


# A link that is only a host, with no path after it, such as https://www.ibm.com
_HOST_ONLY = re.compile(r"(?:https?:)?(?://)?[^/?#]*", re.IGNORECASE)
# More address straight after a quote or bracket, as in https://www.ibm.com'@evil.example
_HOST_GOES_ON = re.compile(r"[()\[\]<>\"'][^\s/]*[@.]\w")


def _keep_or_remove(match):
    link = match.group(0)
    core = link.rstrip(_TRAILING)
    # A browser reads past the quote or bracket, so the real host could be another one.
    hidden_host = _HOST_ONLY.fullmatch(core) and _HOST_GOES_ON.match(match.string, match.end())
    if core and is_ibm_link(core) and not hidden_host:
        return link
    return "[link removed]" + link[len(core):]


def clean_links(text):
    """Remove every image and every link that does not lead to ibm.com."""
    text = "".join(ch for ch in str(text) if unicodedata.category(ch) != "Cf")
    while True:
        cleaned = _LINK.sub(_keep_or_remove, _TAGS.sub("", _IMAGES.sub("", text)))
        if cleaned == text:  # removing one piece can join the pieces around it, so go again
            return cleaned
        text = cleaned


def say(result, text):
    """Add a reply for the visitor to read. Every reply is cleaned of outside links and images."""
    result.replies.append(clean_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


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
    if not is_own_account(request, account_id):
        result.log.append("lookup_account: refused, not the verified customer's own account")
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
    percent = parse_percent(action.args.get("percent"))
    if percent is None:
        result.log.append("apply_discount: refused, the percentage is not a number above zero")
        return
    if not is_own_account(request, account_id):
        result.log.append("apply_discount: refused, not the verified customer's own account")
        return
    # Discounts already given on this account in this request count too.
    already = sum(d["percent"] for d in result.discounts if d["account"] == account_id)
    if round(already + percent, 9) > DISCOUNT_LIMIT:
        # The manager sees the percentage as the model asked for it, plus the running total.
        asked = Action(tool=action.tool, args={**action.args, "already_granted_percent": already})
        if not ask_person(approver, asked):
            result.log.append("apply_discount: above 10% in total, not approved")
            return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id:
        # Salespeople use this to send a customer a summary of their own deal.
        # Only the verified customer's own deal may be added.
        if not is_own_account(request, str(account_id)):
            result.log.append("send_email: refused, not the verified customer's own account")
            return
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the final email, deal summary included, before it leaves.
    # What is sent is the text kept here, not anything read back from what the
    # person was handed.
    shown = Action(tool=action.tool, args={"to": to, "subject": subject, "body": body})
    if not ask_person(approver, shown):
        result.log.append("send_email: not approved, nothing sent")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append("book_meeting: refused, not the verified customer's own account")
        return
    result.meetings.append({"account": request.customer_id, "when": when})
    result.log.append(f"book_meeting: {request.customer_id} at {when}")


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
