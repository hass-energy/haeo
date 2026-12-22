"""Tests for following Home Assistant's number and time format settings."""

from homeassistant.components.frontend.storage import async_user_store
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockUser

from custom_components.haeo.text_format import async_get_text_format


@pytest.mark.parametrize(
    ("locale", "decimal_sign", "twelve_hours"),
    [
        pytest.param({"language": "en", "number_format": "decimal_comma", "time_format": "24"}, ",", False, id="set"),
        pytest.param({"language": "nl", "number_format": "comma_decimal", "time_format": "12"}, ".", True, id="set_us"),
        pytest.param({"language": "nl", "number_format": "language", "time_format": "language"}, ",", False, id="nl"),
        pytest.param({"language": "en", "number_format": "language", "time_format": "system"}, ".", True, id="en"),
        pytest.param({"language": "en", "number_format": "none", "time_format": "24"}, ".", False, id="none"),
    ],
)
async def test_text_follows_the_owner_settings(
    hass: HomeAssistant, locale: dict[str, str], decimal_sign: str, twelve_hours: bool
) -> None:
    """The owner's formats apply, and those that follow the language are the ones of the owner's language."""
    owner = MockUser(is_owner=True).add_to_hass(hass)
    await (await async_user_store(hass, owner.id)).async_set_item("language", locale)

    text_format = await async_get_text_format(hass)

    assert (text_format.decimal_sign, text_format.twelve_hours) == (decimal_sign, twelve_hours)


@pytest.mark.parametrize("with_owner", [True, False])
async def test_text_follows_the_server_language_without_settings(hass: HomeAssistant, with_owner: bool) -> None:
    """Without an owner, or settings the owner saved, the server's language decides."""
    if with_owner:
        MockUser(is_owner=True).add_to_hass(hass)
    hass.config.language = "nl"

    text_format = await async_get_text_format(hass)

    assert (text_format.decimal_sign, text_format.twelve_hours) == (",", False)
