# Reservations, sales and money

Only the new site (port 8002) has them. Payment always happens outside the site: here it is only written down.

## How it goes

1. **Buyer:** on a laptop's page, types a WhatsApp number and gets a code such as `ABC-DEFG` and a private link. No account.
2. **Shop:** on its page, types the buyer's code and presses "Confirm the sale". The list shows reservations, never their codes.
3. **Buyer:** opens the private link and presses "I bought it".
4. **You:** `admin.html`, "Sales and money": reservations, sales, what each shop owes and paid, and the cases you must decide.

## When does a shop owe you money?

The agreement says a sale counts **when both confirm**. So:

| Shop says | Buyer says | Result |
|---|---|---|
| sold | bought | Sold: the commission is written down |
| sold | nothing yet | Waiting for the buyer; after the last day **you decide** |
| nothing yet | bought | Waiting for the shop; after the last day **you decide** |
| sold | not bought | You decide |
| not sold | bought | You decide |
| not sold | nothing, or not bought | Not sold |
| nothing | not bought | Cancelled |

- The amount comes from the price bands **that shop accepted**, at the price when the code was made. Later changes do not touch it.
- A price agreed in the shop is not known to the site. The commission uses the price on the page.
- A shop with a monthly fee owes nothing per sale. See "Monthly fees" below.
- "Cancel this sale" adds a correcting row; nothing is ever changed or deleted. The laptop comes back hidden.
- A payment pays the oldest debts first and can never be more than the shop owes. "Take back" adds the opposite row.

## Monthly fees

- A month is due on the day of the month the shop was activated; the first one on the activation day. On short months: the last day.
- The amount is the monthly fee of the plan that shop accepted. The site writes each month down by itself, once, on the first visit of a day.
- Not paid after 7 days (`grace_days` in `shop.rules`): the shop's laptops are hidden. They come back with the payment.
- No fee for a month that begins while the shop is blocked or after the agreement ended. What was already due stays due.
- On "Sales and money" you write payments down, cancel the unpaid part of a fee, or charge it again.

## The buyer's reward

Point 6 of the agreement promises buyers a reward. The shop writes on its page what it gives; empty shows nothing. The text is copied into the
reservation when the code is made, so a later change does not touch it. After both confirmed, the shop presses "I gave the reward".

## Protection

| Against | Rule |
|---|---|
| Blocking a laptop with fake codes | A reservation never hides or locks a laptop. The first confirmed sale closes the other codes |
| Repeated reservations | One open code per number and laptop, 3 open codes per number, 5 new codes a day per number, 10 an hour per address |
| Old codes | They end after 7 days |
| Invented numbers | The number is **not verified** (no SMS). The shop sees it and can write to it on WhatsApp |
| A shop reserving its own laptop | Refused for the shop's own numbers |
| A shop hiding a sale | The buyer can still say "I bought it" after "not sold", after the end, and after a cancel; then you decide |
| Guessing codes or links | 20 wrong tries in 15 minutes, then a pause. Only the hash of a private link is stored |
| Another shop | Codes and rows of another shop are "not found" |
| A changed price | The buyer must see the new price first |

The numbers 7, 3 and 5, and the 90 days below, are columns in `shop.rules`.

**Privacy:** only the shop and you see a buyer's number. Once a reservation is closed and 90 days old, the number is removed the next
time somebody reserves.

## Where it is

`business/reservations.py` and `business/fees.py` (the rules), `data/reservation_queries.py`, `data/money_queries.py`, `presentation/routes_reservations.py`,
`database/reservation_schema.sql` (settings and one view), pages `reservation.html` and `sales.html`, `tests/test_reservations.py`.
