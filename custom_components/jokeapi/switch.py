"""Switches for joke categories, blacklist flags and safe mode."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CATEGORIES, FLAGS
from .coordinator import JokeConfigEntry, JokeCoordinator
from .entity import JokeOptionEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: JokeConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[SwitchEntity] = [SafeModeSwitch(coordinator, "safe_mode")]
    entities += [
        MemberSwitch(coordinator, "categories", f"category_{c.lower()}", c)
        for c in CATEGORIES
    ]
    entities += [
        MemberSwitch(coordinator, "blacklist_flags", f"blacklist_{f}", f)
        for f in FLAGS
    ]
    async_add_entities(entities)


class SafeModeSwitch(JokeOptionEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        return self.coordinator.options.safe_mode

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.set_option("safe_mode", True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.coordinator.set_option("safe_mode", False)
        self.async_write_ha_state()


class MemberSwitch(JokeOptionEntity, SwitchEntity):
    """Toggles one value in a list option (a category or a blacklist flag)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self, coordinator: JokeCoordinator, option: str, key: str, member: str
    ) -> None:
        super().__init__(coordinator, key)
        self._option = option
        self._member = member

    @property
    def is_on(self) -> bool:
        return self._member in getattr(self.coordinator.options, self._option)

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.set_member(self._option, self._member, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        self.coordinator.set_member(self._option, self._member, False)
        self.async_write_ha_state()
