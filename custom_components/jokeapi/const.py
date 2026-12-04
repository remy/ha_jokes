"""Constants for the JokeAPI integration."""

from __future__ import annotations

import logging

DOMAIN = "jokeapi"
LOGGER = logging.getLogger(__package__)

API_URL = "https://v2.jokeapi.dev/joke"

# Categories that can be combined; none enabled means "Any".
CATEGORIES = ["Programming", "Misc", "Dark", "Pun", "Spooky", "Christmas"]
FLAGS = ["nsfw", "religious", "political", "racist", "sexist", "explicit"]
LANGUAGES = ["en", "cs", "de", "es", "fr", "pt"]
JOKE_TYPES = ["any", "single", "twopart"]

STORAGE_VERSION = 1
