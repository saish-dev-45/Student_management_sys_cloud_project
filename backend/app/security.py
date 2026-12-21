import hmac

from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError


_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_and_update_password(
    password: str, stored_password: str
) -> tuple[bool, str | None]:
    try:
        is_valid, updated_hash = _password_hash.verify_and_update(
            password, stored_password
        )
    except UnknownHashError:
        is_valid = hmac.compare_digest(
            password.encode("utf-8"), stored_password.encode("utf-8")
        )
        return is_valid, hash_password(password) if is_valid else None
    except HashVerificationError:
        return False, None

    return is_valid, updated_hash if is_valid else None
