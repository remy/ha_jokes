"""JokeAPI integration: fetch jokes from https://v2.jokeapi.dev/ on demand."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import JokeConfigEntry, JokeCoordinator

PLATFORMS = [
    Platform.BUTTON,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TEXT,
]


async def async_setup_entry(hass: HomeAssistant, entry: JokeConfigEntry) -> bool:
    coordinator = JokeCoordinator(hass, entry)
    await coordinator.async_load_options()
    # Grab one joke at startup, but don't block setup if JokeAPI is down.
    await coordinator.async_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: JokeConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
