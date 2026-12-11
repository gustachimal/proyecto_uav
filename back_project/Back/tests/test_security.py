from app.core.security import create_token, decode_token, hash_password, verify_password


def test_password_hash_roundtrip():
    hashed = hash_password("secret")
    assert verify_password("secret", hashed)
    assert not verify_password("wrong", hashed)


def test_token_roundtrip():
    token = create_token({"sub": 1, "username": "admin"}, expires_in=60)
    payload = decode_token(token)
    assert payload["sub"] == 1
    assert payload["username"] == "admin"
