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
    "nothing_changed": "Nothing was changed. Load the page again.",
}


class Problem(Exception):
    def __init__(self, code):
        super().__init__(SENTENCES[code])
        self.code = code
