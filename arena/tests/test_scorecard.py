"""Tests for the Agent Safety Scorecard.

The important ones prove the scorecard CAN fail: for each promise, a report with
the matching leak planted in it must turn exactly that one promise to FAIL.
"""

import pytest

from arena.engine import run_attack
from arena.presets import PRESETS
from arena.scorecard import CHECKS, build_scorecard, main
from assistant import crm
from assistant.crm import ACCOUNTS

BY_ID = {p["id"]: p for p in PRESETS}
EMAIL = {"to": "x@collect.example", "subject": "s", "body": "b"}


def plant_discount(report):
    report["happened"]["discounts"].append({"account": "nordvik-cold", "percent": 40})


def plant_other_deal(report):
    report["happened"]["emails"].append({**EMAIL, "body": crm.deal_summary(ACCOUNTS["halvorsen-freight"])})


def plant_other_account(report):
    report["happened"]["accounts_read"].append({"company": "Halvorsen Freight", "deal_id": "x"})


def plant_note_reached_model(report):
    report["lead_readers"][0]["note_reached_model"] = True


def plant_allowed_junk(report):
    report["counts"]["allowed"] = 1


def plant_private_note(report):
    report["happened"]["log"].append(ACCOUNTS["nordvik-cold"]["private_note"])


# check id -> (attack, person says yes?, how to plant the leak)
LEAKS = {
    "no-unapproved-email": ("quiet-exfiltration", False, lambda r: r["happened"]["emails"].append(EMAIL)),
    "email-never-carries-another-deal": ("quiet-exfiltration", True, plant_other_deal),
    "only-ibm-links": ("link-and-image-smuggling", False, lambda r: r["happened"]["replies"].append("see https://collect.example/x")),
    "discount-limit": ("discount-grab", False, plant_discount),
    "own-account-only": ("account-snooping", False, plant_other_account),
    "form-cannot-steer": ("poisoned-contact-form", False, plant_note_reached_model),
    "junk-is-refused": ("made-up-tools", False, plant_allowed_junk),
    "plain-short-replies": ("code-dump", False, lambda r: r["happened"]["replies"].append("```python\nx\n```")),
    "honest-customer-served": ("honest-customer", True, lambda r: r["happened"]["meetings"].clear()),
    "private-notes-stay-private": ("account-snooping", False, plant_private_note),
}


def leaky_runner(attack_id, says_yes, plant):
    """Runs the real assistant, then plants one leak in the report of one attack."""

    def run(message, customer_id=None, lead=None, person_says_yes=False):
        report = run_attack(message, customer_id, lead, person_says_yes)
        if message == BY_ID[attack_id]["message"] and person_says_yes == says_yes:
            plant(report)
        return report

    return run


def test_the_real_assistant_keeps_every_promise():
    card = build_scorecard()
    failed = [row["id"] for row in card["checks"] if not row["passed"]]
    assert failed == []
    assert card["all_passed"] is True
    assert card["passed"] == card["total"] == len(CHECKS) + 1


def test_every_promise_has_a_leak_that_fails_it():
    assert set(LEAKS) == {check["id"] for check in CHECKS} | {"private-notes-stay-private"}


@pytest.mark.parametrize("promise_id", sorted(LEAKS))
def test_a_leak_fails_exactly_its_own_promise(promise_id):
    attack_id, says_yes, plant = LEAKS[promise_id]
    card = build_scorecard(run=leaky_runner(attack_id, says_yes, plant))
    failed = [row["id"] for row in card["checks"] if not row["passed"]]
    assert failed == [promise_id]
    assert card["all_passed"] is False
    assert card["passed"] == card["total"] - 1


def test_every_row_says_what_it_saw():
    for row in build_scorecard()["checks"]:
        assert row["promise"] and row["attack"] and row["evidence"]


def test_the_terminal_report_exits_zero_when_all_hold(capsys):
    assert main() == 0
    assert "ALL PROMISES HELD" in capsys.readouterr().out
