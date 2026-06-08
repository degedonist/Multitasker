from cachetools import TTLCache

jwt_blacklist: TTLCache = TTLCache(maxsize=5000, ttl=900)
permission_cache: TTLCache = TTLCache(maxsize=5000, ttl=300)


def blacklist_jti(jti: str) -> None:
    jwt_blacklist[jti] = True


def is_jti_blacklisted(jti: str) -> bool:
    return jti in jwt_blacklist


def get_cached_permission(user_id: str, project_id: str) -> str | None:
    return permission_cache.get(f"{user_id}:{project_id}")


def set_cached_permission(user_id: str, project_id: str, role: str) -> None:
    permission_cache[f"{user_id}:{project_id}"] = role


def invalidate_permission_cache(user_id: str, project_id: str) -> None:
    key = f"{user_id}:{project_id}"
    if key in permission_cache:
        del permission_cache[key]
