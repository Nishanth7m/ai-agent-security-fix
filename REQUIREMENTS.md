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

*To write after Bob's changes: what I read in the plan and in each change, what I said no to, and what the tests said before and after.*
