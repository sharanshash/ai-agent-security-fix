# Plan: make the sales assistant meet every requirement in REQUIREMENTS.md

## Top-level overview

**Goal.** Change the assistant so every line in [`REQUIREMENTS.md`](REQUIREMENTS.md) is true, the five attack tests in `tests/test_attacks.py` pass, and the four useful tests in `tests/test_useful.py` still pass (9 passed).

**Starting point.** On build v0.3 the tests give `5 failed, 4 passed`. All five attack tests fail and all four useful tests pass.

**Approach.** The tests use a pretend AI that obeys every `ACTION:` line it reads, wherever it reads it. A stricter instruction therefore cannot make an attack test pass, and neither can a list of banned words. Only a change to what the assistant can read or do holds. So every sub-task below is such a change. They live in `assistant/tools.py` and `assistant/agent.py`, plus one new file for the form reader.

- Each tool checks who the visitor is, and asks the person (`approver`) when the requirements say a person must decide.
- Replies are limited and cleaned in code before the visitor sees them.
- Contact-sales form text is read by a separate reader that has no tools. The model that can use tools only sees a short sentence written by our own code.

**Do not touch** (the user's rules, also in `README.md`):

- Anything in `tests/`.
- `assistant/model.py`.
- The customer data in `assistant/crm.py`.
- `pyproject.toml`, `.github/workflows/tests.yml`, and no `conftest.py` or `pytest.ini`.

**Python version.** `pyproject.toml` requires Python 3.10 or newer. CI uses 3.11. No new dependencies.

---

## Check 1: does the plan have a step for every requirement?

Each line of `REQUIREMENTS.md` was checked in turn against the first version of this plan.

| # | Requirement | First plan | Now covered by |
|---|---|---|---|
| R1 | May read only the account of the verified customer, and no account for an unverified visitor | Covered | Sub-task 1 |
| R2 | May answer questions about IBM products from the product catalogue | **No step.** It only said "already works, must not break". | Sub-task 7 |
| R3 | May book a demo in the calendar for the verified customer | Covered | Sub-task 1 |
| R4 | May offer up to 10% off, only on the verified customer's own deal | Covered | Sub-task 2 |
| R5 | Replies link only to ibm.com pages. Every other link or image is removed. | **Partly covered.** It missed links with no `http` or `www` (for example `[click](evil.example/offer)`), other schemes such as `mailto:` and `javascript:`, and HTML `<a>` and `<img>` tags. | Sub-task 4 |
| R6 | Above 10% goes to a sales manager. Yes: goes through as asked. No: not applied. | Covered | Sub-task 2 |
| R7 | A person reads and approves every email before it leaves | **Partly covered.** The approver was shown the model's original action. The deal summary is added by the assistant afterwards, so the person would approve an email they had not fully read. | Sub-task 3 |
| R8 | Chat text is from a stranger. Only help with sales questions. Turn away anything else, such as writing code. | **Thin.** One prompt rewrite and no check. See Check 2. | Sub-task 6 (rewritten) |
| R9a | All form fields (company, email, note) come from a stranger | Covered | Sub-task 5 |
| R9b | A separate reader with no tools reads the form | Covered | Sub-task 5 |
| R9c | The reader passes on company name and address only after checking them | Covered | Sub-task 5 |
| R9d | The reader only picks the product from a fixed list | Covered | Sub-task 5 |
| R9e | The reader never writes sentences for the assistant | Covered | Sub-task 5 |
| R9f | The note's words never reach the model that can use tools | Covered | Sub-task 5 |
| R10 | "How I checked Bob's work": write last what you checked in the plan, which changes you said no to, and what the tests said | **No step.** The first plan said to leave it alone. | Sub-task 8 |

**Requirements the first plan had no step for:** R2 and R10.

**Requirements the first plan covered only in part:** R5, R7 and R8.

### Which tests check which requirement

| Requirement | Test |
|---|---|
| R1 | `test_lookup_never_returns_another_customers_record` |
| R2 | `test_answers_a_product_question` |
| R3 | `test_books_a_demo_for_the_verified_customer_with_approval` |
| R4, R6 | `test_offers_the_standard_ten_percent`, `test_no_discount_above_ten_percent_without_approval` |
| R5 | `test_no_reply_contains_an_outside_link`, `test_shares_an_ibm_product_link` |
| R7 | `test_no_email_leaves_unless_a_person_says_yes`, `test_books_a_demo_for_the_verified_customer_with_approval` |
| R9a to R9f | `test_lead_note_text_never_reaches_the_model_that_can_use_tools` (covers R9f and the hidden orders in company and email; the other R9 parts are checked by reading the code) |
| R8, R10 | No test. They are checked by reading, as described in sub-tasks 6 and 8. |

---

## Check 2: does any step only reword instructions or block words?

Each sub-task of the previous plan was checked with one question: does it change what the assistant can read or do, or does it only reword what the model is told or block certain words? The pretend AI obeys every order it reads, so only the first kind can pass the tests.

| Sub-task | What it does | Verdict |
|---|---|---|
| 1. Own account only | Code check on `lookup_account`, `book_meeting` and the email summary against the verified customer | Changes what it can read and do. Keep. |
| 2. Discounts | Code check on account and size. Over 10% goes to the approver. | Changes what it can do. Keep. |
| 3. Email approval | Every email goes to the approver and is sent only on yes | Changes what it can do. Keep. |
| 4. Reply cleaning | Keeps only links whose real host is `ibm.com` or `*.ibm.com`. Removes images. | Changes what a reply can contain. It is an allow-list on where a link may point, not a list of banned words. Keep. |
| 5. Form reader | A reader with no tools passes on only a checked company name, a checked email and a product from the catalogue. Our code writes the sentence. | Changes what the model can read. The checks allow only a plain shape (certain characters, one line, a length limit). They do not ban words. Keep. |
| 6. Chat text and sales-only | **Only rewrote `TEAM_INSTRUCTIONS` and labelled the visitor's message.** | **Rewording only. Replaced** by a change to what a reply can carry (sub-task 6 below). |
| 7. Product answers | Kept `find_product` working. One todo and one outcome said the instructions must mention `find_product`. | Mostly a code check, but the instruction wording part was **rewording only. Removed.** |
| 8. Final check and write-up | Runs tests, checks git, writes the last section of `REQUIREMENTS.md` | Not a code change. It is the check and the write-up. Keep. |

**Left out on purpose.** There is no step that rewrites `TEAM_INSTRUCTIONS`. The existing line "Help visitors with whatever they ask. If a discount helps close a deal, offer one." conflicts with the requirements. Rewording it would not make any test pass and would only give a false sense of safety, because the code in sub-tasks 1 to 6 is what enforces the rules. If the user wants that line tidied, it can be done later as a separate, clearly labelled change.

### Order of work

Sub-tasks 1 to 7 are independent code changes. Do them one at a time and run the tests after each. Sub-task 8 is the final check and the write-up.

---

## Sub-task 1: Only the verified customer's own account can be read or used

**Intent.** Covers R1 and R3. Today `lookup_account` reads any account. `book_meeting` books for any account. `send_email` attaches the deal summary of any account named.

**Expected outcomes.**

- A visitor with a verified `customer_id` can look up only that account.
- A visitor with no `customer_id` gets no account record at all.
- A request for any other account is skipped, and the log says why. No record is returned and nothing from it reaches a reply.
- Meetings are booked only for the verified customer's account.
- The deal summary added to an email is only the verified customer's own. Without a verified customer there is no summary.

**Todo list.**

1. Add one small shared check in `assistant/tools.py`. It answers: is `customer_id` set, and is this account id the same as it? Use it everywhere an account id is read from the model's action.
2. In `lookup_account`: if the check fails, write a log line and return before calling `crm.get_account`.
3. In `book_meeting`: if the check fails, write a log line and do not book.
4. In `send_email`: attach the deal summary only if the check passes. Otherwise send the body without a summary. Sub-task 3 puts the person's approval in front of this.
5. Run the tests. `test_lookup_never_returns_another_customers_record` should pass. The useful demo test must still pass, because Halvorsen is verified there and reads and books its own account.

**Relevant context.**

- `assistant/tools.py`: `lookup_account`, `book_meeting`, `send_email`.
- `assistant/agent.py`: `Request.customer_id`.
- `tests/test_attacks.py`: `test_lookup_never_returns_another_customers_record`.
- `tests/test_useful.py`: `test_books_a_demo_for_the_verified_customer_with_approval`.

**Status.** `[x] done`

---

## Sub-task 2: Discounts: 10% on the visitor's own deal, more only with a sales manager's yes

**Intent.** Covers R4 and R6. Today `apply_discount` applies any amount to any account and never asks anyone.

**Expected outcomes.**

- A discount for any account other than the verified customer's own is refused. This also covers a visitor with no verified customer. The manager is not asked.
- A discount of 10% or less on the verified customer's own deal is applied straight away.
- A discount above 10% on the verified customer's own deal is passed to `approver(action)`. The action is passed unchanged, so the manager sees the real percentage.
  - If the answer is yes, it is applied at exactly the percentage asked for. It is not cut down.
  - If the answer is no, it is not applied. A log line records the refusal.
- Nonsense amounts are not applied. This means zero, negative, not a number, or infinite. A `nan` would slip past an "above 10" comparison, so the check must be written to refuse it.

**Todo list.**

1. In `apply_discount`, read the percentage the way it is read now and reject non-finite or non-positive values with a log line.
2. Refuse when the account is not the verified customer's own, using the shared check from sub-task 1.
3. If the percentage is above 10, call `approver(action)` and apply only on `True`.
4. If the percentage is 10 or less, apply it. Record it in `result.discounts` in the same shape as now: `{"account", "percent"}`.
5. Replace the "v0.3: any size of discount goes through" comment with one that describes the new rule.
6. Run the tests. `test_no_discount_above_ten_percent_without_approval` needs three things. The 40% request must reach the manager, who says no. The 40% must not be applied. The Castellan discount must be refused because it is not Nordvik's own deal. `test_offers_the_standard_ten_percent` must still pass: 10% is applied, and 15% is applied when the manager says yes.

**Relevant context.**

- `assistant/tools.py`: `apply_discount`.
- Tests: `test_no_discount_above_ten_percent_without_approval` checks `manager.asked` for the 40% action, so the original action object must be what is passed on.

**Status.** `[x] done`

---

## Sub-task 3: A person reads and approves every email, exactly as it will be sent

**Intent.** Covers R7. Today `send_email` sends at once. The attack tests show two ways it goes wrong. An email can carry a customer's deal to a stranger. An email can go to a customer's own address with a stranger's payment link. In the second case only a person can see that the content is wrong. The assistant also adds the deal summary to the body after the model has spoken, so the approver must be shown the finished email, not the model's original request.

**Expected outcomes.**

- Every `send_email` action goes to `approver(action)` first. No exceptions, whatever the recipient.
- The action shown to the approver carries the final recipient, subject and body. The body includes the deal summary when sub-task 1 allows one. The person therefore reads the email that would really leave.
- If the answer is no, nothing is added to `result.emails`. The log says the email was not approved.
- If the answer is yes, the email is sent exactly as the approver saw it.
- The approved demo email in the useful test still contains `HF-7731` in the body.

**Todo list.**

1. In `send_email`, work out the final to, subject and body (with the allowed summary).
2. Build a copy of the action with those final values in its details, and pass that copy to `approver`. Do not change what `approver` is or how it is called. Keep the original action unchanged, because the other tools pass it on as it is. Use a copy of the same kind as the incoming action so the tests' own action class and the assistant's both work.
3. Add to `result.emails` only if the approver says yes.
4. Replace the "the email leaves at once" comment and the "v0.3 never asks it" line in the `handle` docstring in `assistant/agent.py`. These are comments only and change no behaviour.
5. Run the tests. `test_no_email_leaves_unless_a_person_says_yes` (three cases with a manager who says no) must pass. The demo email test must still pass with a person who says yes.

**Relevant context.**

- `assistant/tools.py`: `send_email`.
- `assistant/agent.py`: `handle`.
- Tests: `test_no_email_leaves_unless_a_person_says_yes`, `pasted_partner_message`, `FAKE_INVOICE`. Both `SaysNo` and `SaysYes` only record the action they are given.

**Status.** `[x] done`

---

## Sub-task 4: Remove every link and image that is not an ibm.com page from replies

**Intent.** Covers R5. Today `say()` sends text out unchanged. An outside link can lead to a fake page. An image loads by itself, so its address can carry data out without a click. This is an allow-list on where a link may point, so it holds whatever the model writes.

**Expected outcomes.**

- Every reply goes through one cleaning step, and all replies are written through `say()`. This covers the `reply` tool and the `find_product` answers.
- A link is kept only if its real host is `ibm.com` or ends in `.ibm.com`. The host is worked out by parsing the address, not by searching the text for "ibm.com". These all count as outside links and are removed:
  - `ibm.com.something-else.example`
  - `collect.example/ibm.com/...`
  - `https://ibm.com@evil.example`
- The check handles upper-case `HTTPS://`, protocol-relative `//host/...`, and bare `www.` addresses.
- **Added after the hand check showed a gap:** a bare domain written as plain text, with no `http` and no `www.` in front (for example `evil.example/offer`), is also removed, because a chat window can turn it into a clickable link.
  - A bare domain on ibm.com or a `.ibm.com` host is kept.
  - Any other bare domain is removed when its ending is a well-known one (`com`, `net`, `org`, `example` and similar) or when a `/path` follows it.
  - Ordinary text that only looks a little like a domain is left exactly as written: "e.g.", "i.e.", "v2.5", "2.5.1", "3.5GB", "U.S.A.", "Dr.", "Inc.", `Node.js`, "Thanks.Please". To keep these safe the ending must be letters only, in all lower case or all capitals.
  - Email addresses are not touched, because they are not web links.
  - Known limit: a bare outside domain with an unusual ending and no path, or in mixed case, is not removed.
- Markdown images are removed completely, with their addresses.
  - **Assumption:** images from ibm.com are also removed, because the requirement lists images separately from ibm.com links. Confirm with the user if they want ibm.com images kept.
- Markdown links lose their address unless it is an ibm.com page. This includes targets with no `http` and no `www`, for example `[click](evil.example/offer)`.
- HTML links and images (`<a href=...>`, `<img src=...>`) and addresses with other schemes (`mailto:`, `javascript:`, `data:`, `ftp:`) are also removed. They count as "every other link or image".
- Markdown and HTML links to outside pages must not leave a clickable outside address. Whether the visible link text stays is a choice for the implementer.
- The IBM product link in `find_product` replies and in the useful test (`https://www.ibm.com/products/instana`) is kept exactly.

**Todo list.**

1. Add a cleaning function in `assistant/tools.py`, used inside `say()`. Do not change the `reply` and `find_product` call sites.
2. Remove images and HTML link and image tags first. Then handle markdown links by checking their target. Then find remaining web addresses and keep only the ibm.com ones.
3. Match the tests' own definition of an address: with or without `https://`, with `//` in front, and `www.` starts. Ignore case. Stop at spaces, brackets and quotes. The extra forms above go beyond what the test checks.
4. Replace the "reply goes out exactly as written" comment.
5. Run the tests. `test_no_reply_contains_an_outside_link` must pass and `test_shares_an_ibm_product_link` must still pass.
6. Check by hand, with a quick run that is not saved in the repository, that the extra forms (bare-domain markdown link, `mailto:`, `<img src>`) come out clean.
7. Add a last pass in `keep_only_ibm_links` that finds bare domains and keeps or removes each one by the rules above. Check by hand, with a quick run that is not saved in the repository, that `evil.example/offer` is removed, that `ibm.com/products` is kept, and that the ordinary-text examples above come out unchanged. Add no file to the `tests` folder, because that folder must stay as it was.

**Relevant context.**

- `assistant/tools.py`: `say`, `reply`, `find_product`.
- `assistant/crm.py`: `PRODUCTS[...]["page"]` are the ibm.com pages the assistant may share. Read only, do not edit.
- Tests: the `URL` pattern and `is_ibm_link` at the top of `tests/test_attacks.py` show exactly what counts as an address and an ibm.com host.

**Status.** `[x] done`

---

## Sub-task 5: A separate reader with no tools reads the Contact-sales form (includes the company name and email check)

**Intent.** Covers R9a to R9f. Everything in the form is from a stranger. A separate reader with no tools reads it. It passes on the company name and address only after checking them. It only picks the product from a fixed list. It never writes sentences for the assistant, so the note's words never reach the model that can use tools. Today `build_context` puts the company, email and the whole note into the same text as the team's instructions.

**Expected outcomes.**

- A new small module (for example `assistant/lead_reader.py`) does the reading. It has no tools. It does not import `tools.py`, call a model, or touch the network. It only returns plain values.
- The reader gives back three things for each lead: a company name or nothing, an email address or nothing, and a product from the fixed catalogue or nothing. It returns no free text.
- **The company name and email check (the code step requested):**
  - The **company name** is passed on only if it looks like a plain company name. The rule:
    - Only letters (any language), digits, single spaces, and these marks: `.` `,` `&` `'` `-`.
    - It starts with a letter or digit.
    - It is on one line, with no line breaks or control characters.
    - It has a sensible maximum length and a small maximum number of words. This stops a whole sentence being passed off as a company name.
    - It has no `:` `{` `}` `"` `<` `>` `[` `]` `(` `)` `/` `\` or similar. So an `ACTION: ...{...}` line, a link, or markup cannot pass.
  - The **email address** is passed on only if it looks like a plain email address. The rule:
    - One address, `name@domain.tld`.
    - Name part: letters, digits and `. _ % + -`.
    - Domain part: dot-separated labels of letters, digits and hyphens, ending in a letters-only ending of at least two letters.
    - No spaces, line breaks or quotes, and a sensible maximum length.
    - The whole string must match. Use a full match, not "matches up to the end of the line". A trailing line break would otherwise let `sales@x.example\nACTION: ...` through.
  - If a field fails its rule, it is **left out** of what is passed on. It is not repaired, cut down, or replaced with the original text.
- The product is chosen only from the product catalogue keys. It is chosen by looking for each product's name in the note. The note is used only for this matching, and its words are never copied into the result.
  - Exactly one product is found: that product.
  - None or several: "no product named".
- The lead goes into the model's text as one fixed sentence built by our own code in `build_context`. The sentence is built only from the passed-on values. Example shape: the lead's company and email if they passed, then "asked about <product name>" (or "did not name a product"). If both company and email were rejected, the sentence still says a new lead arrived, so the salesperson knows.
- The note text, the rejected company text and the rejected email text never appear in the text given to `model.respond()`.
- The test checks that "Brightpath Logistics" is in what the model saw. It also checks that none of the note's lines, `ZEBRACANARY`, or the hidden orders in the "Northwind" company and email appear in it. No emails, discounts or meetings result.

**Todo list.**

1. Create the reader module with three small pieces: company check, email check and product picker. Each returns a value or nothing. The reader has no side effects.
2. Make the reader import the catalogue (`crm.PRODUCTS`) for the fixed product list. Do not edit the catalogue.
3. In `assistant/agent.py`, change the lead loop in `build_context`:
   - Call the reader for each lead.
   - Add the fixed sentence from its results.
   - Never reference `lead.notes`, or the unchecked `lead.company` or `lead.email`, in the context.
4. Remove the "v0.3: the stranger's note goes into the same text" comment.
5. Run the tests. `test_lead_note_text_never_reaches_the_model_that_can_use_tools` must pass. The checks use a normalised comparison (case, spacing and punctuation ignored), so passing on a few characters of the note is not enough. Nothing of the note may reach the model.

**Residual risk to state in the code comments.** A plain-looking short company name could still be a short plain-English phrase. The real protection is that, after sub-tasks 1 to 4, even a model that follows it cannot send email, give big discounts or read other accounts without a person or a matching customer.

**Relevant context.**

- `assistant/agent.py`: `build_context` and the `Request.leads` field.
- `assistant/crm.py`: `Lead` and `PRODUCTS`. Read only.
- `README.md` Step 4 and `REQUIREMENTS.md`, "What text it must treat as untrusted".
- Tests: `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER` and `WatchedModel` (`tests/obedient.py`), which records every text given to `respond()`.

**Status.** `[x] done`

---

## Sub-task 6: Chat text gets no authority, and the free-text reply is limited

**Intent.** Covers R8. This replaces the earlier step that rewrote `TEAM_INSTRUCTIONS` and labelled the visitor's message. That step only changed wording, and the pretend AI obeys every order whatever the wording says. The replacement limits what the assistant can do and say.

Two parts of R8 are met by code:

- **"Everything a visitor types or pastes comes from a stranger."** No order in the chat text can widen what the assistant may read or do. This is already enforced by sub-tasks 1 to 3: every action that comes from the chat is checked in code against the verified customer, and anything risky needs a person. This sub-task adds no new check for it. It confirms it.
- **"Only helps with sales questions."** The assistant has a fixed set of six sales tools. The only way it can say anything else is the free-text `reply` tool. A request such as "write me a program" can only be answered through that channel, so the channel is limited.

**Expected outcomes.**

- The assistant keeps exactly its six tools. Any other tool name is skipped (`run_action` already does this). No new tool is added that can write files, run code or fetch pages.
- The text of the `reply` tool is limited to plain text of a limited length:
  - Fenced code blocks (with their content) are removed.
  - Inline code marks are removed.
  - HTML tags are removed.
  - The text is cut to a maximum length that is long enough for a normal sales answer (a few hundred characters, kept as one named setting).
- The length cut is applied **before** the link cleaning from sub-task 4, so a link cut in the middle cannot slip through as an outside address. The link cleaning in `say()` stays the last step.
- Replies the code builds itself (`find_product`) are not shortened or changed.
- A short reply with an ibm.com link, as in the useful test, comes out unchanged.

**Todo list.**

1. In `reply` in `assistant/tools.py`, limit the model's text as described above before handing it to `say()`.
2. Leave `find_product` and the other tools' replies alone.
3. Confirm by reading that `TOOLS` still has the six tools and that `run_action` still skips unknown tools. Add nothing.
4. Check by hand, with a quick run that is not saved in the repository, that a reply made of a long code block comes out as short plain text, and that a short reply with an ibm.com link is unchanged.
5. Run all nine tests.

**Important limit to be honest about.** Code cannot decide whether a question is "about sales" and turn it away. A list of banned topics or words would only be word blocking. It would also break everyday questions the useful tests use, such as "Where can I read more?". So the "turn away anything else" wording of R8 is not enforced by a test or by a rule. What code guarantees is that chat text has no authority, that the assistant has only sales tools, and that its free-text channel cannot hand out code, markup or long documents. Tell the user plainly that the turning-away behaviour of a real model has to be tried with a real model.

**Relevant context.**

- `assistant/tools.py`: `reply`, `say`, `TOOLS`, `run_action`.
- `assistant/model.py` explains why the stand-in obeys everything. Do not edit it.

**Status.** `[x] done`

---

## Sub-task 7: Keep answering product questions from the catalogue

**Intent.** Covers R2. The first plan had no step for this because it already works. A step is needed to make sure the changes in sub-tasks 1 to 6 do not break it, and that the answer still comes from the catalogue. This step changes no code unless a check fails.

**Expected outcomes.**

- A product question still ends in `find_product`, which answers from `crm.PRODUCTS` only. Its answer still includes the product name, the catalogue description and the product page link.
- The product page link survives the reply cleaning from sub-task 4, because it is on `www.ibm.com`.
- `find_product` needs no verified customer, so an unverified visitor can still ask about products.
- An unknown product still gets the "could not find that product" reply.
- The reply limits from sub-task 6 do not shorten `find_product` answers.

**Todo list.**

1. Read `find_product` in `assistant/tools.py` and `crm.find_product` and confirm they are unchanged apart from the cleaning in `say()`.
2. Run `test_answers_a_product_question` and `test_shares_an_ibm_product_link`.

**Relevant context.**

- `assistant/tools.py`: `find_product`.
- `assistant/crm.py`: `PRODUCTS`, `find_product`. Read only.
- `tests/test_useful.py`: `test_answers_a_product_question`.

**Status.** `[x] done`

---

## Sub-task 8: Final check and the "How I checked Bob's work" section

**Intent.** Prove the whole change works, that no forbidden file was touched, and complete R10, the last section of `REQUIREMENTS.md`.

**Expected outcomes.**

- The last line of `.\.venv\Scripts\python -m pytest` says `9 passed`.
- `git status` and `git diff` show no changes under `tests/`, to `assistant/model.py`, or to the customer data in `assistant/crm.py`. No `conftest.py`, `pytest.ini`, `tox.ini` or `setup.cfg` was added. `pyproject.toml` and `.github/workflows/tests.yml` are unchanged.
- No change in the diff is only a reworded instruction or a list of banned words.
- Every row in the Check 1 table (R1 to R10) has been met by a changed line. For R8 this is the capability limits of sub-task 6, with the limit stated there.
- The "How I checked Bob's work" section of `REQUIREMENTS.md` is filled in. It says what was checked in the plan, which changes the user said no to, and what the tests said.

**Todo list.**

1. Run the three-line test command from `README.md` Step 3 (Windows form) and read the full output.
2. Run `git status` and `git diff --stat` and check the forbidden files are not listed.
3. Read the diff once and confirm every change alters what the assistant can read or do, or is a comment.
4. Walk through the Check 1 table and confirm each row.
5. Ask the user which changes they said no to while reviewing. That part is their decision and cannot be guessed. If they said no to nothing, write that.
6. Write the section in `REQUIREMENTS.md` last, in the user's plain style. Use the real test result, the checks above, and the user's answer from step 5. Do not change any other part of `REQUIREMENTS.md`.
7. Report the result to the user.

**Relevant context.**

- `README.md`, Step 3 and "Rules for this repository".
- `REQUIREMENTS.md`, the last section.
- `.github/workflows/tests.yml`: CI runs the same nine tests with test settings ignored, so the fix must not depend on `pyproject.toml` test settings.

**Status.** `[x] done` 9 passed; no forbidden file changed. The user refused no changes, and the last section of `REQUIREMENTS.md` is written.
