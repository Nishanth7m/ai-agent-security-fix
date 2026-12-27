# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.
- A visitor counts as verified only through the `customer_id` the app sets on the request, never through anything typed in the chat or the form.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- The 10% limit counts all the discounts given on a deal in one request added together, so two offers of 10% need approval.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.
- A link counts as an ibm.com page only if its host is `ibm.com` or ends in `.ibm.com`, so `ibm.com.example.net` is removed.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.
- The person sees the full email, including any deal summary, and what is sent is exactly the text they approved.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.
- The company name is passed on only if it is short, a single line and contains only ordinary name characters. The email address is passed on only if it is a single, plain address.

## How I checked Bob's work

- **The plan:** Bob's first plan had gaps, so I sent it back before any code was written. It had no separate reader for the Contact-sales form, it did not mention turning away off-topic requests, and it let through links such as `evil.example/offer`. Bob's second plan covered all of my requirements.
- **The changes:** Bob worked one step at a time, explained each change, and asked for my approval before making it. The tests, the stand-in model and the customer data were not changed.
- **The tests:** At the start, 5 tests failed and 4 passed. The number of failures went down as each weak spot was fixed, and at the end all 9 passed. GitHub runs the same nine tests on every push.
- **An extra review:** I used Claude, another AI assistant, to review the plan and the code. It tried more attacks than the nine tests do and found unsafe links that still got through, such as `http:/evil.example/pay`. Claude fixed those in `assistant/tools.py`, and all nine tests still pass.
- **What the code cannot guarantee:** It cannot force the assistant to stick to sales questions, because that depends on the model following its instructions. A person still has to read each email carefully before approving it.

Claude also helped me write this section.
