"""Make the admin account, or set a new password for any account. Run by the owner, on the server.

    python -I scripts/account.py admin          make an admin account
    python -I scripts/account.py password       set a new password, when somebody forgot theirs

The password is typed without being shown. It is never logged, and only its hash is stored.
"""
import getpass
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend_new.business import accounts  # noqa: E402
from backend_new.business.problems import Problem  # noqa: E402


def ask_password():
    while True:
        first = getpass.getpass("Password (at least 12 characters, not shown): ")
        if first == getpass.getpass("The same password again: "):
            return first
        print("The two are different. Try again.")


def main():
    job = sys.argv[1] if len(sys.argv) == 2 else ""
    if job not in ("admin", "password"):
        raise SystemExit(__doc__)
    try:
        phone = accounts.phone_number(input("WhatsApp number, for example 07701234567: "))
        if job == "password":
            print("Done. Every device is signed out." if accounts.reset_password(phone, ask_password()) else "No account has this number.")
            return
        name = input("Your name: ").strip()
        if not name:
            raise SystemExit("A name is needed. Nothing was changed.")
        accounts.create_admin(name, phone, ask_password())
        print("Done. Sign in on the page login.html with this number and password.")
    except Problem as problem:
        raise SystemExit(f"{problem} Nothing was changed.") from None


if __name__ == "__main__":
    main()
