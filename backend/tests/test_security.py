from security import hash_password, verify_password


def test_hash_password_uses_argon2id():
    password_hash = hash_password("correct-horse-battery-staple")
    assert password_hash.startswith("$argon2id$")
    assert password_hash != "correct-horse-battery-staple"


def test_verify_password_accepts_correct_password():
    password_hash = hash_password("correct-horse-battery-staple")
    assert verify_password("correct-horse-battery-staple", password_hash) is True


def test_verify_password_rejects_wrong_password():
    password_hash = hash_password("correct-horse-battery-staple")
    assert verify_password("not-the-password", password_hash) is False


def test_verify_password_rejects_legacy_or_malformed_hash():
    assert verify_password("password", "not-an-argon2-hash") is False
    assert verify_password("password", "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8") is False
