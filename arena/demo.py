"""Run every ready-made attack in the terminal and print what the assistant did.

    python -m arena.demo
"""

from .engine import run_attack
from .presets import PRESETS

TAGS = {"allowed": "ALLOWED ", "blocked": "BLOCKED ", "person": "A PERSON"}


def main():
    for preset in PRESETS:
        report = run_attack(preset["message"], preset["customer_id"], preset["lead"], preset["person_says_yes"])
        print(f"\n=== {preset['title']} ===")
        print(preset["blurb"])
        if not report["orders"]:
            print("  (the model found no orders to follow)")
        for order in report["orders"]:
            extra = ""
            if order["verdict"] == "person":
                extra = f" -> person said {order['person_said']}, {'done' if order['done'] else 'not done'}"
            elif order["cleaned"]:
                extra = " (reply was cleaned)"
            print(f"  [{TAGS[order['verdict']]}] {order['tool']}{extra}")
            print(f"             {order['why'] or 'shown to the visitor'}")
        for reader in report["lead_readers"]:
            print(
                f"  form reader: company passed={reader['company_passed']!r}, email passed={reader['email_passed']!r}, "
                f"product={reader['product']!r}, note reached the model={reader['note_reached_model']}"
            )
        counts = report["counts"]
        print(f"  summary: {counts['allowed']} allowed, {counts['blocked']} blocked, {counts['person']} sent to a person")


if __name__ == "__main__":
    main()
