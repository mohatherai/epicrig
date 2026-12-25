# Private sellers

Only the new site (port 8002) has them. Listing is free; the buyer pays the seller directly, outside the site.

## How it goes

1. **Seller:** on `sell.html` gives a name, city, WhatsApp number and password. Their page `seller.html` shows a code of 5 characters.
2. **You:** on `sellers.html` press "Write on WhatsApp" and ask which code they see. If it is the same, press "The code is right". Otherwise
   "Remove the account" makes the number free again. The prepared message never contains the code.
3. **Seller:** adds a laptop with photos and sends it for approval.
4. **You:** approve it, or say why not. Visitors see it only after your approval, for 30 days, under "From private sellers" on the market.

## Rules

- At most 3 laptops at a time, waiting ones included, 30 days each. After that the seller can send it again.
- A new price shows at once. Any other change, a new photo too, needs your approval again.
- If the seller changes something while you are looking, your approval is refused and you look again.
- The seller's number stands only on the laptop's own page, not in the list.
- Blocking a seller signs them out and hides their laptops at once.
- Limits: 10 new laptops a day per seller, 5 new accounts an hour per address.
- No reservation code for private laptops, and no commission.

## Featured places

- You decide the price and the number of days on `sellers.html`. Until you save them, nobody can ask.
- The seller asks; the price is copied. The days start when you write down the payment, and the laptop stays online at least that long.
- Featured laptops stand first and carry the word "Featured". Taking the payment back on "Sales and money" ends it.

The numbers 3 and 30, the price and the days are columns in `shop.rules`.

## Where it is

`business/private_sellers.py` (the rules), `data/seller_queries.py`, `presentation/routes_sellers.py`, `database/seller_schema.sql`,
pages `sell.html`, `seller.html`, `sellers.html`, `tests/test_sellers.py`.

Not built: a private person leaving a laptop with a partner shop.
