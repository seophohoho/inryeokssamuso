import json
from functools import cache

from django.conf import settings

SLOTS = ("hair", "hat", "glasses", "top", "bottom", "shoes", "laptop", "vehicle")
CHOSEN_AT_START = ("hair", "top", "bottom")


def _read(name):
    path = settings.SHARED_DIR / "config" / name
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def avatar_keys():
    return {avatar["avatar_key"] for avatar in _read("avatars.json")["avatars"]}


@cache
def items():
    return {item["item_key"]: item for item in _read("items.json")["items"]}


def is_starter(item_key):
    return items()[item_key].get("starter", False)


def is_given_at_start(item_key):
    return is_starter(item_key) or items()[item_key]["slot"] in CHOSEN_AT_START


@cache
def points():
    return _read("points.json")


@cache
def gacha():
    return _read("gacha.json")


@cache
def gacha_pool(avatar_key, grade):
    return [key for key, item in items().items() if item["grade"] == grade and avatar_key in item["avatar_keys"]]


@cache
def study_bonus_per_minute():
    return _read("drinks.json")["study_bonus_per_minute"]


@cache
def drinks():
    return {drink["drink_key"]: drink for drink in _read("drinks.json")["drinks"]}


@cache
def default_laptop():
    given = (key for key, item in items().items() if item["slot"] == "laptop" and item.get("starter"))
    return next(given).split("/", 1)[1]


def item_key_of(slot, name):
    return f"{slot}/{name}"


def full_outfit(outfit):
    filled = {name: outfit.get(name) for name in (*SLOTS, "hair_color", "vehicle_color")}
    filled["laptop"] = filled["laptop"] or default_laptop()
    return filled
