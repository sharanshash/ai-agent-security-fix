# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

I reviewed Bob's plan against the requirements and asked him to improve the parts that were incomplete, especially the free-text reply security. I checked the changes he made to customer data access, discounts, email approval, reply links, and the contact-sales form. I did not reject any proposed changes, but I asked Bob to remove an extra test file. Before the fixes, 5 tests failed and 4 passed; after the fixes, all 9 tests passed.
- **What I checked in Bob's plan.** I had Bob check the plan against each line of these requirements. That found that the first plan had no step for answering product questions and none for this section. It also found three steps that were only partly covered. The email approver would not have seen the deal summary the assistant adds. Some link forms in replies were missed. The chat rule was only a rewording of the instructions. I asked Bob to replace any step that only reworded the instructions or blocked words with a change to what the assistant can read or do. Bob replaced the chat step with limits on the free-text reply. I then read the final plan before any code was changed.
- **Changes I said no to.** None. I did not refuse any change Bob proposed.
- **Changes Bob made.**
  - The assistant now reads, books demos for, and attaches deal summaries from only the verified customer's own account, and from no account for a visitor who has not proved who they are.
  - A discount works only on the verified customer's own deal. Up to 10% goes through. Above 10% goes to a sales manager, and it is applied as asked only if they say yes. Zero, negative and not-a-number amounts are refused.
  - Every email goes to a person first. The person sees the finished email, deal summary included, and nothing leaves unless they say yes.
  - Replies keep only links to ibm.com pages. Every image and every other link is removed. This includes links with no `http`, `mailto:` and `javascript:` links, and HTML link and image tags.
  - A new reader with no tools (`assistant/lead_reader.py`) reads the Contact-sales form. It passes on the company name and email only if they look like a plain name and a plain address, and leaves them out if not. It picks the product from the catalogue list only, and our own code writes the one sentence the model sees. The note's words never reach the model.
  - The free-text reply is cut to short plain text, with code blocks and HTML tags removed, so the assistant cannot hand a visitor a program or a long document.
  - I did not change the tests, `assistant/model.py` or the customer data in `assistant/crm.py`.
- **What the tests said.** Before any change: 5 failed, 4 passed. After the changes: 9 passed, with no test deleted, skipped or changed. The five attack tests and the four useful tests all pass.
- **What the tests cannot show.** No test checks that a real AI model turns away a request that is not about sales, such as writing code. The code limits the free-text reply, but only a real model can show how it turns such requests away.
