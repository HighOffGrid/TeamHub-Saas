from app.core.config import settings
from app.core.security import (
    hash_refresh_token,
    refresh_token_key,
    refresh_token_key_from_digest,
    user_refresh_tokens_key,
)


def _ttl_seconds() -> int:
    return settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60


def store_refresh_token(redis_client, user_id: str, token: str) -> None:
    digest = hash_refresh_token(token)
    user_key = user_refresh_tokens_key(user_id)
    ttl = _ttl_seconds()

    pipe = redis_client.pipeline(transaction=True)
    pipe.set(refresh_token_key_from_digest(digest), user_id, ex=ttl)
    pipe.sadd(user_key, digest)
    pipe.expire(user_key, ttl)
    pipe.execute()


def consume_refresh_token(redis_client, token: str) -> str | None:
    """Lê e apaga o token numa transação única (MULTI/EXEC).

    Duas requisições simultâneas com o mesmo token nunca obtêm o user_id
    ao mesmo tempo: só a primeira recebe o valor.
    """
    key = refresh_token_key(token)

    pipe = redis_client.pipeline(transaction=True)
    pipe.get(key)
    pipe.delete(key)
    user_id, _ = pipe.execute()

    if user_id:
        redis_client.srem(
            user_refresh_tokens_key(user_id),
            hash_refresh_token(token),
        )

    return user_id


def revoke_refresh_token(redis_client, token: str) -> None:
    consume_refresh_token(redis_client, token)


def revoke_all_refresh_tokens(redis_client, user_id: str) -> None:
    user_key = user_refresh_tokens_key(user_id)
    digests = redis_client.smembers(user_key)

    pipe = redis_client.pipeline(transaction=True)
    for digest in digests:
        pipe.delete(refresh_token_key_from_digest(digest))
    pipe.delete(user_key)
    pipe.execute()
