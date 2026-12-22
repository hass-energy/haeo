"""Home Assistant's number and time format settings, for text HAEO writes itself.

The frontend formats entity states in the browser, by the settings in the
profile of the user who looks. Text made on the server is the same for every
user, so it follows the settings of the owner.
"""

from homeassistant.components.frontend.storage import async_user_store
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from custom_components.haeo.core.explain import TextFormat

# The key the frontend stores a user's language and formats under
_LOCALE_KEY = "language"

# The decimal sign of each number format a user can choose; the others follow a language
_DECIMAL_SIGNS = {"comma_decimal": ".", "decimal_comma": ",", "quote_decimal": ".", "space_comma": ","}
# Whether each time format a user can choose has 12 hours; the others follow a language
_TWELVE_HOURS = {"12": True, "24": False}

# Of the languages Home Assistant has, those that write a decimal point, and those with a 12-hour clock,
# as the browser's own language data (CLDR) has them
_POINT_LANGUAGES = frozenset(
    {
        "ar", "bn", "cy", "en", "en-GB", "es-419", "fa", "ga", "gsw", "he", "hi", "ja", "ko", "ml", "ta", "te", "th",
        "ur", "zh-Hans", "zh-Hant",
    }
)  # fmt: skip
_TWELVE_HOUR_LANGUAGES = frozenset(
    {"ar", "bn", "el", "en", "es-419", "hi", "ko", "ml", "sq", "ta", "te", "ur", "zh-Hant"}
)


async def async_get_text_format(hass: HomeAssistant) -> TextFormat:
    """Return how the owner of Home Assistant has numbers and times shown, in Home Assistant's time zone.

    A format that follows the language, or the browser's system, which the server
    does not know, is the one of the owner's language, or else of the server's.
    """
    owner = await hass.auth.async_get_owner()
    locale = (await async_user_store(hass, owner.id)).data.get(_LOCALE_KEY, {}) if owner is not None else {}
    language = locale.get("language", hass.config.language)
    return TextFormat(
        dt_util.get_default_time_zone(),
        decimal_sign=_DECIMAL_SIGNS.get(locale.get("number_format", ""), "." if language in _POINT_LANGUAGES else ","),
        twelve_hours=_TWELVE_HOURS.get(locale.get("time_format", ""), language in _TWELVE_HOUR_LANGUAGES),
    )
