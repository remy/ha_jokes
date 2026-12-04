"""Selects for joke type and language."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import JOKE_TYPES, LANGUAGES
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
            OptionSelect(coordinator, "joke_type", JOKE_TYPES),
            OptionSelect(coordinator, "lang", LANGUAGES),
        ]
    )


class OptionSelect(JokeOptionEntity, SelectEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self, coordinator: JokeCoordinator, key: str, options: list[str]
    ) -> None:
        super().__init__(coordinator, key)
        self._key = key
        self._attr_options = options

    @property
    def current_option(self) -> str:
        return getattr(self.coordinator.options, self._key)

    async def async_select_option(self, option: str) -> None:
        self.coordinator.set_option(self._key, option)
        self.async_write_ha_state()
