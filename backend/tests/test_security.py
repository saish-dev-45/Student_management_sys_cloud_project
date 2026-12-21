import unittest

from app.security import hash_password, verify_and_update_password


class PasswordSecurityTests(unittest.TestCase):
    def test_hashes_and_verifies_new_passwords(self):
        stored_password = hash_password("a-secure-password")

        self.assertNotEqual(stored_password, "a-secure-password")
        self.assertTrue(stored_password.startswith("$argon2id$"))
        self.assertEqual(
            verify_and_update_password("a-secure-password", stored_password),
            (True, None),
        )
        self.assertEqual(
            verify_and_update_password("wrong-password", stored_password),
            (False, None),
        )

    def test_legacy_plain_text_password_is_rehashed_after_verification(self):
        password = "pässword-with-unicode"

        is_valid, updated_hash = verify_and_update_password(password, password)

        self.assertTrue(is_valid)
        self.assertIsNotNone(updated_hash)
        self.assertNotEqual(updated_hash, password)
        self.assertEqual(
            verify_and_update_password(password, updated_hash),
            (True, None),
        )

    def test_malformed_hash_does_not_authenticate(self):
        self.assertEqual(
            verify_and_update_password("password", "$argon2id$invalid"),
            (False, None),
        )


if __name__ == "__main__":
    unittest.main()
