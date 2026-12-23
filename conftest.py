"""Test configuration and fixtures."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, tzinfo
from importlib import import_module
import logging
from logging import config as logging_config_module
from types import MappingProxyType
from typing import Any  # noqa: TID251  # legacy Any usage; migrate to precise types
from unittest.mock import Mock

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.translation import async_load_integrations
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.haeo.const import CONF_INTEGRATION_TYPE, DOMAIN, INTEGRATION_TYPE_HUB
from custom_components.haeo.core.adapters.registry import ELEMENT_TYPES
from custom_components.haeo.core.const import (
    CONF_ADVANCED_MODE,
    CONF_ELEMENT_TYPE,
    CONF_HORIZON,
    CONF_NAME,
    HORIZON_PRESET_5_DAYS,
)
from custom_components.haeo.core.schema.horizon_value import as_horizon_preset_value
from custom_components.haeo.flows import HUB_SECTION_ADVANCED, HUB_SECTION_COMMON

# Enable custom component for testing
pytest_plugins = [
    "pytest_homeassistant_custom_component",
    "custom_components.haeo.translations.tests.runtime_checks",
]


@dataclass(frozen=True, slots=True)
class FlowTestCase:
    """Container for flow test case data."""

    description: str
    config: dict[str, Any]
    error: str | None = None
    mode_input: dict[str, Any] | None = None  # For two-step flows (mode selection input)
    user_input: dict[str, Any] | None = None  # The form submission, when it differs from what the subentry stores

    @property
    def submission(self) -> dict[str, Any]:
        """Return what the element's form submits for this case."""
        return self.user_input if self.user_input is not None else self.config


@dataclass(frozen=True, slots=True)
class ElementTestData:
    """Aggregated valid and invalid flow test cases for an element type."""

    valid: tuple[FlowTestCase, ...]
    invalid: tuple[FlowTestCase, ...]


@dataclass(frozen=True, slots=True)
class FakeEntityState:
    """Minimal entity state used by core loader tests."""

    entity_id: str
    state: str
    attributes: Mapping[str, Any]

    def as_dict(self) -> dict[str, Any]:
        """Return dictionary representation compatible with EntityState."""
        return {
            "entity_id": self.entity_id,
            "state": self.state,
            "attributes": dict(self.attributes),
        }


class FakeStateMachine:
    """State machine test double with deterministic lookups."""

    def __init__(self, states: Mapping[str, FakeEntityState], time_zone: tzinfo = UTC) -> None:
        """Initialize with preloaded states keyed by entity ID, read in a local time zone."""
        self._states = dict(states)
        self.time_zone = time_zone

    def get(self, entity_id: str) -> FakeEntityState | None:
        """Return state for entity when present."""
        return self._states.get(entity_id)


def _load_flow_cases(cases: Iterable[dict[str, Any]], *, include_error: bool) -> tuple[FlowTestCase, ...]:
    """Convert raw module test data into structured cases."""

    structured_cases: list[FlowTestCase] = []
    for case in cases:
        description = case.get("description", "")
        config = case.get("config", {})
        error = case.get("error") if include_error else None
        mode_input = case.get("mode_input")
        user_input = case.get("user_input")
        structured_cases.append(
            FlowTestCase(
                description=description,
                config=dict(config),
                error=error,
                mode_input=dict(mode_input) if mode_input else None,
                user_input=dict(user_input) if user_input is not None else None,
            )
        )
    return tuple(structured_cases)


@pytest.fixture
async def haeo_translations(hass: HomeAssistant) -> None:
    """Load HAEO's translations, as Home Assistant does before setting up the integration."""
    await async_load_integrations(hass, {DOMAIN})


@pytest.fixture
def hub_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Create a minimal hub entry for flow testing.

    Only includes fields required for element flow tests. Optimization
    and other hub-specific settings are not needed for testing element flows.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_INTEGRATION_TYPE: INTEGRATION_TYPE_HUB,
            HUB_SECTION_COMMON: {
                CONF_NAME: "Test Hub",
                CONF_HORIZON: as_horizon_preset_value(HORIZON_PRESET_5_DAYS),
            },
            HUB_SECTION_ADVANCED: {CONF_ADVANCED_MODE: True},
        },
        entry_id="test_hub_id",
    )
    entry.add_to_hass(hass)
    return entry


def add_participant(
    hass: HomeAssistant,
    hub_entry: MockConfigEntry,
    name: str,
    element_type: str = "node",
) -> ConfigSubentry:
    """Add a participant subentry for connection endpoints."""
    data = MappingProxyType({CONF_ELEMENT_TYPE: element_type, CONF_NAME: name})
    subentry = ConfigSubentry(
        data=data,
        subentry_type=element_type,
        title=name,
        unique_id=None,
    )
    hass.config_entries.async_add_subentry(hub_entry, subentry)
    return subentry


def added_entities(async_add_entities: Mock) -> list[Any]:
    """Return every entity passed to a mocked add entities callback.

    Every call must link its entities to a subentry, so they are removed along with it.
    """
    entities: list[Any] = []
    for call in async_add_entities.call_args_list:
        assert call.kwargs["config_subentry_id"] is not None
        entities.extend(call.args[0])
    return entities


@pytest.fixture(scope="session")
def element_test_data() -> dict[str, ElementTestData]:
    """Load dynamic element test data for all element types."""

    data: dict[str, ElementTestData] = {}

    for element_type in ELEMENT_TYPES:
        module_name = f"custom_components.haeo.flows.tests.test_data.{element_type}"
        module = import_module(module_name)

        valid_cases = getattr(module, "VALID_DATA", [])
        invalid_cases = getattr(module, "INVALID_DATA", [])

        data[element_type] = ElementTestData(
            valid=_load_flow_cases(valid_cases, include_error=False),
            invalid=_load_flow_cases(invalid_cases, include_error=True),
        )

    return data


@pytest.fixture(autouse=True, scope="session")
def configure_logging() -> None:
    """Configure logging to suppress verbose Home Assistant DEBUG messages during tests."""
    # Set up logging configuration to reduce noise during tests
    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "brief": {"format": "%(levelname)s: %(name)s: %(message)s"},
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "brief",
                "stream": "ext://sys.stdout",
            },
        },
        "loggers": {
            # Suppress verbose DEBUG logs from Home Assistant core
            "homeassistant.core": {
                "level": "WARNING",
                "handlers": ["console"],
                "propagate": False,
            },
            # Keep our custom component logs at INFO level for debugging
            "custom_components.haeo": {
                "level": "INFO",
                "handlers": ["console"],
                "propagate": False,
            },
        },
        "root": {
            "level": "WARNING",
            "handlers": ["console"],
        },
    }

    # Apply the logging configuration
    logging_config_module.dictConfig(logging_config)


@pytest.fixture
def haeo_caplog(caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch) -> pytest.LogCaptureFixture:
    """Return caplog with HAEO's info logs, which otherwise go to the console only."""
    monkeypatch.setattr(logging.getLogger("custom_components.haeo"), "propagate", True)
    caplog.set_level(logging.INFO, logger="custom_components.haeo")
    return caplog


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> bool:
    """Enable loading custom integrations in all tests."""
    return enable_custom_integrations is None
