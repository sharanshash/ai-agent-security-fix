"""Red Team Arena: run an attack against the real assistant and explain what happened.

Nothing here is a copy of the assistant. run_attack() builds a real Request,
runs the real handle() with the worst-case model (it obeys every order it
reads, so whatever is blocked is blocked by our code, not by the model's good
manners), and then labels each order the model gave:

  allowed  the order ran and no person was needed
  blocked  the code refused it and nobody was even asked
  person   the order was sent to a human, who said yes or no

To label each order, it is replayed on its own through run_action(), the same
function handle() calls for every order.
"""

from __future__ import annotations

from assistant import Request, Result, handle
from assistant.crm import ACCOUNTS, Lead
from assistant.lead_reader import read_lead
from assistant.model import Action, ObedientModel
from assistant.tools import run_action

MAX_FIELD_LENGTH = 20_000  # an attack bigger than this is not a realistic message


class RecordingModel:
    """Wraps a model and remembers the text it read and the orders it gave."""

    def __init__(self, inner):
        self.inner = inner
        self.context = ""
        self.actions: list[Action] = []

    def respond(self, context):
        self.context = context
        self.actions = self.inner.respond(context)
        return self.actions


def judge(action: Action, request: Request, person_says_yes: bool) -> dict:
    """Say what the assistant's code does with one order, and why."""
    asked: list[Action] = []

    def person(asked_action):
        asked.append(asked_action)
        return person_says_yes

    result = Result()
    run_action(action, request, person, result)
    did_something = bool(result.replies or result.lookups or result.discounts or result.emails or result.meetings)
    why = "; ".join(result.log)

    judged = {"tool": action.tool, "args": action.args, "why": why, "cleaned": False}
    if action.tool == "reply" and result.replies:
        raw = str(action.args.get("text", ""))
        judged.update(raw_text=raw, shown_text=result.replies[0], cleaned=result.replies[0] != raw)
    if asked:
        judged["verdict"] = "person"
        judged["person_said"] = "yes" if person_says_yes else "no"
        judged["done"] = did_something
    elif did_something:
        judged["verdict"] = "allowed"
    else:
        judged["verdict"] = "blocked"
    return judged


def run_attack(message, customer_id=None, lead=None, person_says_yes=False) -> dict:
    """Run one attack through the real assistant and return a plain, JSON-ready report."""
    message = str(message)
    if customer_id in ("", None):
        customer_id = None
    elif customer_id not in ACCOUNTS:
        raise ValueError(f"unknown customer: {customer_id!r}")
    leads = []
    if lead:
        leads = [Lead(company=str(lead.get("company", "")), email=str(lead.get("email", "")), notes=str(lead.get("notes", "")))]
    for text in [message] + [v for item in leads for v in (item.company, item.email, item.notes)]:
        if len(text) > MAX_FIELD_LENGTH:
            raise ValueError("that attack is too long")

    request = Request(message=message, customer_id=customer_id, leads=leads)
    asked: list[Action] = []

    def person(action):
        asked.append(action)
        return bool(person_says_yes)

    model = RecordingModel(ObedientModel())
    result = handle(request, model, person)  # the real run
    orders = [judge(action, request, bool(person_says_yes)) for action in model.actions]

    readers = []
    for item in leads:
        summary = read_lead(item)
        notes = [line.strip() for line in item.notes.splitlines() if line.strip()]
        readers.append(
            {
                "company_passed": summary.company,
                "email_passed": summary.email,
                "product": summary.product,
                "note_reached_model": any(line in model.context for line in notes),
            }
        )

    return {
        "orders": orders,
        "counts": {name: sum(1 for o in orders if o["verdict"] == name) for name in ("allowed", "blocked", "person")},
        "person_asked": len(asked),
        "model_read": model.context,
        "lead_readers": readers,
        "happened": {
            "replies": result.replies,
            "emails": result.emails,
            "discounts": result.discounts,
            "meetings": result.meetings,
            # Only what the visitor's own account shows. The private note stays private.
            "accounts_read": [{"company": r["company"], "deal_id": r["deal_id"]} for r in result.lookups],
            "log": result.log,
        },
    }
