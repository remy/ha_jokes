# JokeAPI for Home Assistant

Custom integration that pulls jokes from [JokeAPI v2](https://v2.jokeapi.dev/) into a sensor.
It only fetches when asked: at startup, when you press the button, or when something calls
`homeassistant.update_entity` on the sensor. Nothing polls in the background.

## Install

Copy `custom_components/jokeapi` into your Home Assistant `config/custom_components/` folder
(or add this repo to HACS as a custom repository), restart, then go to
**Settings → Devices & services → Add integration → JokeAPI**. There's nothing to fill in.

## Entities

| Entity | What it does |
| --- | --- |
| `sensor.jokeapi_joke` | State is the joke (newlines flattened, cut to 255 chars). Attributes: `joke` (full text), `setup`, `delivery`, `category`, `type`, `joke_id`, `lang`, `safe`, `flags` |
| `button.jokeapi_new_joke` | Fetch a new joke now |
| `switch.jokeapi_category_programming` / `_misc` / `_dark` / `_pun` / `_spooky` / `_christmas` | Categories to pick from. All off = **Any** |
| `switch.jokeapi_block_nsfw_jokes` / `_religious_` / `_political_` / `_racist_` / `_sexist_` / `_explicit_jokes` | Blacklist flags |
| `switch.jokeapi_safe_mode` | JokeAPI safe mode (**on by default**) |
| `select.jokeapi_joke_type` | `any`, `single` or `twopart` |
| `select.jokeapi_language` | `en`, `cs`, `de`, `es`, `fr`, `pt` |
| `text.jokeapi_contains` | Only jokes containing this text (empty = no filter) |
| `text.jokeapi_id_range` | `42` or `0-100` (empty = no filter) |

The filter entities are config entities on the JokeAPI device. Their values are saved and
survive restarts. Changing a filter doesn't fetch a joke; press the button afterwards.

If no joke matches the filters (or JokeAPI is down), the sensor goes `unavailable` and the
reason is logged. The next successful fetch brings it back.

## Examples

Christmas jokes only during December:

```yaml
automation:
  - alias: "Jokes: Christmas mode"
    triggers:
      - trigger: time
        at: "00:00:00"
      - trigger: homeassistant
        event: start
    actions:
      - variables:
          xmas: "{{ now().month == 12 and now().day <= 26 }}"
      - action: "switch.turn_{{ 'on' if xmas else 'off' }}"
        target:
          entity_id: switch.jokeapi_category_christmas
      # Turn the other categories off during Christmas so only Christmas jokes come through
      - if: "{{ xmas }}"
        then:
          - action: switch.turn_off
            target:
              entity_id:
                - switch.jokeapi_category_programming
                - switch.jokeapi_category_misc
                - switch.jokeapi_category_dark
                - switch.jokeapi_category_pun
                - switch.jokeapi_category_spooky
```

A fresh joke every morning, read out:

```yaml
automation:
  - alias: "Jokes: morning joke"
    triggers:
      - trigger: time
        at: "07:30:00"
    actions:
      - action: button.press
        target:
          entity_id: button.jokeapi_new_joke
      - action: tts.speak
        target:
          entity_id: tts.home_assistant_cloud
        data:
          media_player_entity_id: media_player.kitchen
          message: >
            {% set j = state_attr('sensor.jokeapi_joke', 'setup') %}
            {% if j %}{{ j }} ... {{ state_attr('sensor.jokeapi_joke', 'delivery') }}
            {% else %}{{ state_attr('sensor.jokeapi_joke', 'joke') }}{% endif %}
```

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install pytest-homeassistant-custom-component
.venv/bin/pytest
```
