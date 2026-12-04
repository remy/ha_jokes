"""Coordinator that fetches a joke on demand (never on a timer)."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Joke, JokeApiError, JokeOptions, async_fetch_joke
from .const import DOMAIN, LOGGER, STORAGE_VERSION

type JokeConfigEntry = ConfigEntry[JokeCoordinator]


class JokeCoordinator(DataUpdateCoordinator[Joke]):
    """Holds the current filter options and the last joke fetched."""

    config_entry: JokeConfigEntry

    def __init__(self, hass: HomeAssistant, entry: JokeConfigEntry) -> None:
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=None,  # only fetch when asked (button / update_entity)
        )
        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self.options = JokeOptions()

    async def async_load_options(self) -> None:
        if stored := await self._store.async_load():
            self.options = JokeOptions.from_dict(stored)

    def set_option(self, key: str, value: Any) -> None:
        """Change one filter option and persist it."""
        setattr(self.options, key, value)
        self._store.async_delay_save(self.options.as_dict, 1)

    def set_member(self, key: str, member: str, enabled: bool) -> None:
        """Add/remove a value from a list option (categories, blacklist_flags)."""
        current: list[str] = list(getattr(self.options, key))
        if enabled and member not in current:
            current.append(member)
        elif not enabled and member in current:
            current.remove(member)
        self.set_option(key, current)

    async def _async_update_data(self) -> Joke:
        try:
            return await async_fetch_joke(
                async_get_clientsession(self.hass), self.options
            )
        except JokeApiError as err:
            raise UpdateFailed(str(err)) from err
