from app.core.security import (
    create_refresh_token,
    refresh_token_key,
    user_refresh_tokens_key,
)
from app.services.token_store import (
    consume_refresh_token,
    revoke_all_refresh_tokens,
    store_refresh_token,
)


def test_consume_refresh_token_is_single_use(fake_redis):
    token = create_refresh_token()
    store_refresh_token(fake_redis, "user-1", token)

    assert consume_refresh_token(fake_redis, token) == "user-1"
    assert consume_refresh_token(fake_redis, token) is None


def test_refresh_token_is_never_stored_raw(fake_redis):
    token = create_refresh_token()
    store_refresh_token(fake_redis, "user-1", token)

    assert all(token not in key for key in fake_redis.strings)
    assert all(token not in members for members in fake_redis.sets.values())
    assert refresh_token_key(token) in fake_redis.strings


def test_consume_removes_token_from_user_set(fake_redis):
    token = create_refresh_token()
    store_refresh_token(fake_redis, "user-1", token)

    consume_refresh_token(fake_redis, token)

    assert not fake_redis.smembers(user_refresh_tokens_key("user-1"))


def test_revoke_all_invalidates_every_user_token(fake_redis):
    tokens = [create_refresh_token() for _ in range(3)]
    for token in tokens:
        store_refresh_token(fake_redis, "user-1", token)

    revoke_all_refresh_tokens(fake_redis, "user-1")

    for token in tokens:
        assert consume_refresh_token(fake_redis, token) is None
