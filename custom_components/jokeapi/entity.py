"""Base entity for JokeAPI."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .coordinator import JokeCoordinator


def device_info(coordinator: JokeCoordinator) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, coordinator.config_entry.entry_id)},
        name="JokeAPI",
        manufacturer="JokeAPI",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://v2.jokeapi.dev/",
    )


class JokeOptionEntity(Entity):
    """An entity that controls one of the request filters."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, coordinator: JokeCoordinator, key: str) -> None:
        self.coordinator = coordinator
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = device_info(coordinator)
