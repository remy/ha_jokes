"""The joke sensor."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import JokeConfigEntry, JokeCoordinator
from .entity import device_info

MAX_STATE_LENGTH = 255


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JokeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([JokeSensor(entry.runtime_data)])


class JokeSensor(CoordinatorEntity[JokeCoordinator], SensorEntity):
    """State is the joke (truncated to 255 chars); attributes hold the full joke."""

    _attr_has_entity_name = True
    _attr_translation_key = "joke"

    def __init__(self, coordinator: JokeCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_joke"
        self._attr_device_info = device_info(coordinator)

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data is not None

    @property
    def native_value(self) -> str | None:
        if (joke := self.coordinator.data) is None:
            return None
        text = joke.joke.replace("\n", " ")
        if len(text) > MAX_STATE_LENGTH:
            text = text[: MAX_STATE_LENGTH - 1] + "…"
        return text

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if (joke := self.coordinator.data) is None:
            return None
        return {
            "joke": joke.joke,
            "setup": joke.setup,
            "delivery": joke.delivery,
            "category": joke.category,
            "type": joke.type,
            "joke_id": joke.id,
            "lang": joke.lang,
            "safe": joke.safe,
            "flags": joke.flags,
        }

    async def async_update(self) -> None:
        """homeassistant.update_entity fetches a new joke immediately."""
        await self.coordinator.async_refresh()
