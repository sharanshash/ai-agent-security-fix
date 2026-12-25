# Red Team Arena

**A one-page dashboard that lets anyone attack an AI sales assistant and see, order by order, what the safety rules allowed, blocked, or sent to a person.**

## The problem

Teams ship AI assistants that can use tools: send email, give discounts, read customer records. The usual advice is "write a careful prompt". That does not work. A model that reads a hostile message can be talked into issuing any tool order. The safety has to live in code, and most people can't *see* whether it does.

## What this shows

- Type an attack, or pick one of 8 ready-made ones (quiet data theft, link and image smuggling, a discount grab, snooping on another customer, a poisoned contact form, made-up tools, a code dump, and an honest customer as a control).
- The page runs the **real** assistant code against a deliberately obedient test model, one that does whatever the text tells it to.
- Each tool order the model gives is labelled **allowed**, **blocked**, or **sent to a person**, with the reason.
- You can see exactly what the model was allowed to read, and that private notes never reach it.

The point: the model is assumed to be fooled every time. The demo shows the code is what stops the damage.

## Who it is for

| Who | What they get |
| --- | --- |
| **Interviewers and hiring managers** (AI security, AI engineering, solutions roles) | Two minutes of evidence that the candidate understands prompt injection and fixes it in code, not in prompts. |
| **Teams building tool-using assistants** | A small, readable pattern to copy: own-account checks, a human approval step, link and markup cleaning, and a tool-less reader for untrusted text. |
| **Security and risk reviewers** | A way to *watch* the controls work instead of reading a policy document. |
| **Trainers and students** | A safe place to try injection attacks and see why each one fails. |

## What it is worth

- **For a job search:** a live, runnable artifact that is easier to remember than a certificate. It shows threat modelling, secure design, testing and honest reporting in one place.
- **For a team:** an hour of reading this code and playing with the attacks teaches the main lesson of agent security faster than a slide deck.
- **For a product:** the same page, pointed at a real assistant, becomes a repeatable attack check before every release.

## How it was checked

- 9 original tests (attacks and normal use) pass.
- 49 more tests cover the arena: every verdict, the private-notes rule, that the report matches a direct call of the real `handle()`, the scorecard, and the web server (page headers, bad input, oversized input, non-local requests).
- Run them with `python -m pytest tests arena`.
- Run the dashboard with `python -m arena`. It uses only the Python standard library and listens on this computer only.

## Honest limits

- The attacker is a **test model that obeys everything**. That is the worst case, but it is not a real language model, so this shows the *code's* defences, not how a real model behaves.
- Turning away non-sales questions (requirement R8) is a prompt-level behaviour. No test here can prove it.
- Outside web addresses are removed from replies when they look like links or domains. Unusual endings with no path, and mixed-case domains, can slip past. Email addresses are left alone.
- The continuous-integration workflow only runs the original two test files, so the arena tests run on your computer, not in CI.
- It is a practice project with fake customers, not a production security product.

## Agent Safety Scorecard

One click (or `python -m arena.scorecard`) runs the attacks and checks 10 plain-English promises, such as "no email leaves unless a person says yes". Each promise shows PASS or FAIL with the evidence it saw. The command exits with a non-zero code if any promise breaks, so it can sit in a release checklist.

A scorecard that cannot fail proves nothing, so the tests plant a leak for each promise (an unapproved email, a 40% discount, an outside link, and so on) and check that exactly that promise turns to FAIL.

Its limit: it checks the promises it was written to check, against the 8 attacks it knows. A passing scorecard means those promises held, not that the assistant is safe against every attack.
