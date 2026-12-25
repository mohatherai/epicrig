"""Every "no" of the account pages, in one place. The Arabic words are in frontend_v2/src/account/text.ts; a test checks that."""
SENTENCES = {
    "signed_out": "Please sign in.",
    "wrong_login": "The phone number or the password is wrong.",
    "too_many_tries": "Too many wrong tries. Wait 15 minutes, then try again.",
    "blocked": "This account is blocked. Ask EpicRig.",
    "not_allowed": "You are not allowed to do this.",
    "bad_phone": "Write the phone number like 07701234567 or 9647701234567.",
    "short_password": "The password needs at least 12 characters.",
    "link_invalid": "This link does not work. Ask EpicRig for a new one.",
    "phone_used": "This phone number already has an account.",
    "terms_changed": "The agreement has changed. Read it again, then accept.",
    "no_terms": "Publish the agreement in Settings first.",
    "no_commission": "Set the commission amounts in Settings first.",
    "fee_needed": "Write the monthly fee.",
    "bad_bands": "Each price must be higher than the one before, and the last row must have no upper price.",
    "open_points": "The agreement still has an open point between [[ and ]].",
    "shop_closed": "Only an active shop can change its laptops.",
    "not_yours": "This laptop was not found.",
    "photo_kind": "This file is not a photo we can use. Send a JPEG, PNG or WebP.",
    "photo_size": "A photo can have at most 5 MB and 25 megapixels.",
    "photo_count": "A laptop can have at most 8 photos.",
    "own_laptop": "A shop cannot reserve its own laptop.",
    "price_changed": "The price has changed. Load the page again.",
    "already_reserved": "This number already has an open code for this laptop.",
    "too_many_reservations": "Too many reservations. Use the codes you have, or try again tomorrow.",
    "code_unknown": "No open reservation of your shop has this code.",
    "no_reservation": "This reservation was not found.",
    "answered": "This reservation is already closed. Load the page again.",
    "too_much": "This is more than the shop owes.",
    "bad_date": "The date cannot be in the future.",
    "phone_unchecked": "EpicRig has not checked your phone number yet.",
    "private_limit": "This seller has no free place now: too many laptops are on the site or waiting.",
    "too_many_laptops": "You can add at most 10 new laptops a day.",
    "too_many_accounts": "Too many new accounts from here. Try again in an hour.",
    "nothing_changed": "Nothing was changed. Load the page again.",
}


class Problem(Exception):
    def __init__(self, code):
        super().__init__(SENTENCES[code])
        self.code = code
