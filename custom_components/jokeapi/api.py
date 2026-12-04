"""Minimal async client for https://v2.jokeapi.dev/."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

import aiohttp

from .const import API_URL


class JokeApiError(Exception):
    """Raised when JokeAPI can't be reached or returns an error."""


@dataclass
class JokeOptions:
    """Every filter the joke endpoint accepts."""

    categories: list[str] = field(default_factory=list)  # empty = Any
    blacklist_flags: list[str] = field(default_factory=list)
    safe_mode: bool = True
    joke_type: str = "any"  # any | single | twopart
    lang: str = "en"
    contains: str = ""
    id_range: str = ""  # "" | "42" | "0-100"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> JokeOptions:
        known = {k: v for k, v in data.items() if k in cls.__dataclass_fields__}
        return cls(**known)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)

    def build_request(self) -> tuple[str, dict[str, str]]:
        """Return the URL and query params for these options."""
        categories = ",".join(self.categories) if self.categories else "Any"
        params: dict[str, str] = {"lang": self.lang}
        if self.blacklist_flags:
            params["blacklistFlags"] = ",".join(self.blacklist_flags)
        if self.safe_mode:
            params["safe-mode"] = ""
        if self.joke_type in ("single", "twopart"):
            params["type"] = self.joke_type
        if self.contains:
            params["contains"] = self.contains
        if self.id_range:
            params["idRange"] = self.id_range
        return f"{API_URL}/{categories}", params


@dataclass
class Joke:
    """A joke as returned by JokeAPI."""

    id: int
    category: str
    type: str
    joke: str
    setup: str | None
    delivery: str | None
    flags: dict[str, bool]
    safe: bool
    lang: str

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Joke:
        if data["type"] == "twopart":
            setup, delivery = data["setup"], data["delivery"]
            text = f"{setup}\n{delivery}"
        else:
            setup = delivery = None
            text = data["joke"]
        return cls(
            id=data["id"],
            category=data["category"],
            type=data["type"],
            joke=text,
            setup=setup,
            delivery=delivery,
            flags=data.get("flags", {}),
            safe=data.get("safe", False),
            lang=data.get("lang", ""),
        )


async def async_fetch_joke(session: aiohttp.ClientSession, options: JokeOptions) -> Joke:
    """Fetch a single joke matching the options."""
    url, params = options.build_request()
    try:
        async with session.get(
            url, params=params, timeout=aiohttp.ClientTimeout(total=15)
        ) as resp:
            data = await resp.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise JokeApiError(f"Error talking to JokeAPI: {err}") from err

    if not isinstance(data, dict):
        raise JokeApiError("Unexpected response from JokeAPI")
    if data.get("error"):
        caused_by = "; ".join(data.get("causedBy") or [])
        raise JokeApiError(
            f"JokeAPI error {data.get('code')}: {data.get('message')}"
            + (f" ({caused_by})" if caused_by else "")
        )
    try:
        return Joke.from_api(data)
    except KeyError as err:
        raise JokeApiError(f"JokeAPI response missing {err}") from err
