"""Text entities for the 'contains' search and the ID range filter."""

from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import JokeConfigEntry, JokeCoordinator
from .entity import JokeOptionEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JokeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            OptionText(coordinator, "contains"),
            # Empty, a single ID ("42") or a range ("0-100").
            OptionText(coordinator, "id_range", pattern=r"^(\d+(-\d+)?)?$"),
        ]
    )


class OptionText(JokeOptionEntity, TextEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min = 0
    _attr_native_max = 100

    def __init__(
        self, coordinator: JokeCoordinator, key: str, pattern: str | None = None
    ) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self._attr_pattern = pattern

    @property
    def native_value(self) -> str:
        return getattr(self.coordinator.options, self._key)

    async def async_set_value(self, value: str) -> None:
        self.coordinator.set_option(self._key, value.strip())
        self.async_write_ha_state()
