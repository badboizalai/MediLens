"""RedisLimiter: unit tests against a tiny fake (only the commands used) + one container test."""

import pytest
from medilens.modules.document.application.rate_limit import MINUTE
from medilens.modules.document.infra.redis_limiter import SLOT_TTL, RedisLimiter
from redis.exceptions import ConnectionError as RedisConnectionError


class FakeRedis:
    def __init__(self) -> None:
        self.v: dict[str, int] = {}
        self.ttl: dict[str, int] = {}

    def incr(self, k: str) -> int:
        self.v[k] = self.v.get(k, 0) + 1
        return self.v[k]

    def decr(self, k: str) -> int:
        self.v[k] = self.v.get(k, 0) - 1
        return self.v[k]

    def pttl(self, k: str) -> int:
        return self.ttl.get(k, -1)

    def pexpire(self, k: str, ms: int) -> None:
        self.ttl[k] = ms

    def expire(self, k: str, s: int) -> None:
        self.ttl[k] = s * 1000

    def delete(self, k: str) -> None:
        self.v.pop(k, None)


class DownRedis:
    def __getattr__(self, name: str):
        def boom(*a: object, **kw: object) -> None:
            raise RedisConnectionError("down")

        return boom


def test_hit_allows_then_denies_without_recording() -> None:
    r = FakeRedis()
    lim = RedisLimiter(r)  # type: ignore[arg-type]
    assert [lim.hit("k", 2, MINUTE) for _ in range(2)] == [None, None]
    assert lim.hit("k", 2, MINUTE) == pytest.approx(MINUTE)
    assert lim.hit("k", 2, MINUTE) == pytest.approx(MINUTE)
    assert r.v["medilens:rl:k"] == 2  # denied hits rolled back
    assert lim.hit("other", 2, MINUTE) is None


def test_slots_ttl_refresh_and_never_negative() -> None:
    r = FakeRedis()
    lim = RedisLimiter(r)  # type: ignore[arg-type]
    assert [lim.acquire("s", 2) for _ in range(3)] == [True, True, False]
    assert r.ttl["medilens:rl:s"] == SLOT_TTL * 1000
    for _ in range(4):
        lim.release("s")
    assert lim.acquire("s", 1)


def test_denied_acquire_does_not_refresh_ttl() -> None:
    r = FakeRedis()
    lim = RedisLimiter(r)  # type: ignore[arg-type]
    assert [lim.acquire("s", 2) for _ in range(2)] == [True, True]
    r.ttl["medilens:rl:s"] = 1234  # remaining TTL of the leaked slots
    assert [lim.acquire("s", 2) for _ in range(5)] == [False] * 5
    assert r.ttl["medilens:rl:s"] == 1234
    assert r.v["medilens:rl:s"] == 2


def test_redis_down_hit_fails_open_acquire_fails_closed() -> None:
    lim = RedisLimiter(DownRedis())  # type: ignore[arg-type]
    assert lim.hit("k", 1, MINUTE) is None
    assert lim.acquire("s", 1) is False
    lim.release("s")  # swallowed


def test_against_real_redis() -> None:
    try:
        import docker

        docker.from_env().ping()
    except Exception:
        pytest.skip("Docker not available")
    from redis import Redis
    from testcontainers.redis import RedisContainer

    with RedisContainer("redis:7-alpine") as c:
        client = Redis(host=c.get_container_host_ip(), port=int(c.get_exposed_port(6379)))
        lim = RedisLimiter(client)
        assert [lim.hit("k", 2, MINUTE) for _ in range(2)] == [None, None]
        assert 1 <= lim.hit("k", 2, MINUTE) <= MINUTE  # type: ignore[operator]
        assert 0 < client.pttl("medilens:rl:k") <= 60000
        assert [lim.acquire("s", 2) for _ in range(3)] == [True, True, False]
        assert 0 < client.ttl("medilens:rl:s") <= SLOT_TTL
        for _ in range(3):
            lim.release("s")
        assert client.get("medilens:rl:s") is None
