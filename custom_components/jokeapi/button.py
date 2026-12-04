"""Button that fetches a new joke."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import JokeConfigEntry
from .entity import JokeOptionEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JokeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([NewJokeButton(entry.runtime_data, "new_joke")])


class NewJokeButton(JokeOptionEntity, ButtonEntity):
    async def async_press(self) -> None:
        await self.coordinator.async_refresh()
