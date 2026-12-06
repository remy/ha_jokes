"""Tests for the JokeAPI integration."""

from __future__ import annotations

import re

import pytest
from homeassistant import config_entries
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
)

from custom_components.jokeapi.const import DOMAIN

URL_RE = re.compile(r"^https://v2\.jokeapi\.dev/joke/")

TWOPART = {
    "error": False,
    "category": "Christmas",
    "type": "twopart",
    "setup": "What kind of motorbike does Santa ride?",
    "delivery": "A Holly Davidson!",
    "flags": {"nsfw": False, "religious": False, "political": False,
              "racist": False, "sexist": False, "explicit": False},
    "id": 243,
    "safe": True,
    "lang": "en",
}
SINGLE = {
    "error": False,
    "category": "Programming",
    "type": "single",
    "joke": "x" * 300,
    "flags": {},
    "id": 7,
    "safe": True,
    "lang": "en",
}
NO_MATCH = {"error": True, "code": 106, "message": "No matching joke found",
            "causedBy": ["No jokes were found that match your provided filter(s)."]}

SENSOR = "sensor.jokeapi_joke"


async def setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, title="JokeAPI", data={})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def last_url(aioclient_mock: AiohttpClientMocker):
    return aioclient_mock.mock_calls[-1][1]


async def test_config_flow_single_instance(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(URL_RE, json=TWOPART)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_setup_fetches_joke_with_defaults(hass, aioclient_mock):
    aioclient_mock.get(URL_RE, json=TWOPART)
    await setup(hass)

    url = last_url(aioclient_mock)
    assert url.path == "/joke/Any"
    assert url.query["lang"] == "en"
    assert "safe-mode" in url.query
    assert "type" not in url.query

    state = hass.states.get(SENSOR)
    assert state.state == "What kind of motorbike does Santa ride? A Holly Davidson!"
    assert state.attributes["joke"] == (
        "What kind of motorbike does Santa ride?\nA Holly Davidson!"
    )
    assert state.attributes["setup"] == "What kind of motorbike does Santa ride?"
    assert state.attributes["delivery"] == "A Holly Davidson!"
    assert state.attributes["category"] == "Christmas"
    assert state.attributes["joke_id"] == 243


async def test_options_change_request_and_button_fetches(hass, aioclient_mock):
    aioclient_mock.get(URL_RE, json=TWOPART)
    await setup(hass)
    calls = aioclient_mock.call_count

    async def svc(domain, service, entity_id, **data):
        await hass.services.async_call(
            domain, service, {"entity_id": entity_id, **data}, blocking=True
        )

    await svc("switch", "turn_on", "switch.jokeapi_category_christmas")
    await svc("switch", "turn_on", "switch.jokeapi_category_pun")
    await svc("switch", "turn_on", "switch.jokeapi_block_nsfw_jokes")
    await svc("switch", "turn_on", "switch.jokeapi_block_racist_jokes")
    await svc("switch", "turn_off", "switch.jokeapi_safe_mode")
    await svc("select", "select_option", "select.jokeapi_joke_type", option="twopart")
    await svc("select", "select_option", "select.jokeapi_language", option="de")
    await svc("text", "set_value", "text.jokeapi_contains", value="santa")
    await svc("text", "set_value", "text.jokeapi_id_range", value="0-100")
    # Changing filters doesn't fetch by itself.
    assert aioclient_mock.call_count == calls

    await svc("button", "press", "button.jokeapi_new_joke")
    assert aioclient_mock.call_count == calls + 1
    url = last_url(aioclient_mock)
    assert url.path == "/joke/Christmas,Pun"
    assert url.query["blacklistFlags"] == "nsfw,racist"
    assert "safe-mode" not in url.query
    assert url.query["type"] == "twopart"
    assert url.query["lang"] == "de"
    assert url.query["contains"] == "santa"
    assert url.query["idRange"] == "0-100"

    assert hass.states.get("switch.jokeapi_category_christmas").state == "on"
    assert hass.states.get("select.jokeapi_language").state == "de"


async def test_update_entity_fetches_and_truncates(hass, aioclient_mock):
    aioclient_mock.get(URL_RE, json=TWOPART)
    await setup(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL_RE, json=SINGLE)

    assert await async_setup_component(hass, "homeassistant", {})
    await hass.services.async_call(
        "homeassistant", "update_entity", {"entity_id": SENSOR}, blocking=True
    )
    assert aioclient_mock.call_count == 1
    state = hass.states.get(SENSOR)
    assert len(state.state) == 255
    assert state.attributes["joke"] == "x" * 300
    assert state.attributes["setup"] is None


async def test_no_match_makes_sensor_unavailable(hass, aioclient_mock):
    aioclient_mock.get(URL_RE, json=TWOPART)
    await setup(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(URL_RE, json=NO_MATCH, status=400)

    await hass.services.async_call(
        "button", "press", {"entity_id": "button.jokeapi_new_joke"}, blocking=True
    )
    assert hass.states.get(SENSOR).state == STATE_UNAVAILABLE
    assert hass.states.get("switch.jokeapi_safe_mode").state == "on"


async def test_setup_survives_api_down(hass, aioclient_mock):
    aioclient_mock.get(URL_RE, json=NO_MATCH, status=500)
    entry = await setup(hass)
    assert entry.state is config_entries.ConfigEntryState.LOADED
    assert hass.states.get(SENSOR).state == STATE_UNAVAILABLE

    aioclient_mock.clear_requests()
    aioclient_mock.get(URL_RE, json=TWOPART)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.jokeapi_new_joke"}, blocking=True
    )
    assert hass.states.get(SENSOR).attributes["joke_id"] == 243


async def test_id_range_validation(hass, aioclient_mock):
    aioclient_mock.get(URL_RE, json=TWOPART)
    await setup(hass)
    with pytest.raises((ValueError, ServiceValidationError)):
        await hass.services.async_call(
            "text", "set_value",
            {"entity_id": "text.jokeapi_id_range", "value": "abc"},
            blocking=True,
        )


async def test_options_persist_across_reload(hass, aioclient_mock, hass_storage):
    aioclient_mock.get(URL_RE, json=TWOPART)
    entry = await setup(hass)
    await hass.services.async_call(
        "switch", "turn_on",
        {"entity_id": "switch.jokeapi_category_christmas"}, blocking=True,
    )
    # Flush the delayed save.
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    hass.bus.async_fire("homeassistant_final_write")
    await hass.async_block_till_done()

    assert hass_storage[f"{DOMAIN}.{entry.entry_id}"]["data"]["categories"] == [
        "Christmas"
    ]
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("switch.jokeapi_category_christmas").state == "on"
    assert last_url(aioclient_mock).path == "/joke/Christmas"


async def test_brand_icon_served(hass, aioclient_mock, hass_client):
    aioclient_mock.get(URL_RE, json=TWOPART)
    await setup(hass)
    assert await async_setup_component(hass, "brands", {})
    client = await hass_client()
    for image in ("icon.png", "icon@2x.png", "logo.png", "dark_icon.png"):
        resp = await client.get(f"/api/brands/integration/{DOMAIN}/{image}")
        assert resp.status == 200, image
        assert (await resp.read()).startswith(b"\x89PNG")
