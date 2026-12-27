"""Data update coordinator for the Home Assistant Energy Optimizer integration."""

import asyncio
from collections.abc import Callable, Collection, Coroutine, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from functools import partial
import logging
import time
from typing import TYPE_CHECKING, Literal, TypedDict

from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.const import STATE_ON, EntityCategory, UnitOfTime
from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import EventStateChangedData, async_call_later, async_track_state_change_event
from homeassistant.helpers.translation import async_get_translations
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.json import JsonValueType

from custom_components.haeo.const import (
    DOMAIN,
    ELEMENT_TYPE_NETWORK,
    OPTIMIZATION_STATUS_DEGRADED,
    OPTIMIZATION_STATUS_FAILED,
    OPTIMIZATION_STATUS_PENDING,
    OPTIMIZATION_STATUS_SUCCESS,
    OUTPUT_NAME_OPTIMIZATION_COST,
    OUTPUT_NAME_OPTIMIZATION_DURATION,
    NetworkOutputName,
)
from custom_components.haeo.core.adapters.network_builder import (
    ElementUpdater,
    build_element_updaters,
    build_network,
    periods_in_hours,
)
from custom_components.haeo.core.adapters.registry import ELEMENT_TYPES
from custom_components.haeo.core.const import (
    CONF_DEBOUNCE_SECONDS,
    CONF_ELEMENT_TYPE,
    CONF_INPUT_HOLD_SECONDS,
    CONF_RELAX_INFEASIBLE,
    DEFAULT_DEBOUNCE_SECONDS,
    DEFAULT_INPUT_HOLD_SECONDS,
)
from custom_components.haeo.core.context import OptimizationContext
from custom_components.haeo.core.data.loader.config_loader import load_element_config_from_values
from custom_components.haeo.core.data.loader.extractors.haeo import InterpolationMode
from custom_components.haeo.core.explain import (
    ExplanationNames,
    PlanExplanation,
    PlanInputs,
    TextFormat,
    buffer_limits,
    decision,
    explain,
    participant_name,
    plan_inputs,
    policy_limit,
    render_plan,
    render_reasons,
    revision,
)
from custom_components.haeo.core.model import ModelOutputName, Network, OutputData, OutputType, SolverError
from custom_components.haeo.core.model.const import SHADOW_PRICE_TYPES
from custom_components.haeo.core.model.infeasibility import InfeasibleError, RowLabel, listing
from custom_components.haeo.core.model.topology import serialize_topology
from custom_components.haeo.core.schema.elements import ElementConfigData, ElementConfigSchema
from custom_components.haeo.core.state import EntityState
from custom_components.haeo.core.units import currency_symbol, localize_currency, price_currency
from custom_components.haeo.elements import (
    ElementDeviceName,
    ElementOutputName,
    collect_element_subentries,
    get_element_configs,
)
from custom_components.haeo.flows import HUB_SECTION_ADVANCED
from custom_components.haeo.horizon import HorizonManager
from custom_components.haeo.input_stores import (
    DegradedInput,
    degraded_inputs,
    raise_for_rejected_input,
    unavailable_input_placeholders,
    unavailable_input_sources,
)
from custom_components.haeo.repairs import (
    create_optimization_infeasible_issue,
    create_optimization_persistent_failure_issue,
    create_optimization_relaxed_issue,
    dismiss_optimization_failure_issue,
    optimization_infeasible_issue_raised,
    optimization_relaxed_issue_raised,
    sync_input_issues,
    sync_mixed_price_currencies_issue,
)
from custom_components.haeo.services import async_save_diagnostics
from custom_components.haeo.text_format import async_get_text_format
from custom_components.haeo.util import network_subentry

from .network import evaluate_network_connectivity

if TYPE_CHECKING:
    from custom_components.haeo import HaeoConfigEntry, HaeoRuntimeData
    from custom_components.haeo.core.data.input_store import InputStore, InputValue
    from custom_components.haeo.elements import InputFieldPath
    from custom_components.haeo.input_stores import InputStoreKey

_LOGGER = logging.getLogger(__name__)
# What each plan does and why, one line per optimization, enabled on its own
_PLAN_LOGGER = logging.getLogger("custom_components.haeo.plan")

# How long optimizations must keep failing before HAEO raises a repair issue, so a
# brief failure, such as an input that is unavailable for a moment, does not raise one
FAILURE_SECONDS_BEFORE_REPAIR_ISSUE = 300


class ReportedUpdateFailed(UpdateFailed):
    """An optimization failure that raises a repair issue of its own.

    The general optimization failure issue is not raised for it, so the user
    sees one issue that names the cause rather than two.
    """


class ForecastPoint(TypedDict):
    """Single point in a forecast time series.

    Attributes:
        time: Timestamp as datetime object (timezone-aware)
        value: Forecast value (numeric or other types depending on output type)

    """

    time: datetime
    value: float | str


@dataclass(frozen=True, slots=True)
class PlanReport:
    """A plan that decided differently, to report in the logbook.

    ``context`` is the context of the optimize action that started its
    optimization, or None when an input change started it. ``reasons`` is why
    the plan does it, when it has reasons.
    """

    data: Mapping[str, object]
    context: Context | None
    reasons: Mapping[str, object] | None = None


@dataclass(frozen=True, slots=True)
class CoordinatorOutput:
    """Processed output ready for Home Assistant entities."""

    type: OutputType
    unit: str | None
    state: StateType | None
    forecast: list[ForecastPoint] | None
    # How the forecast varies between its points, when it is not linear
    interpolation_mode: InterpolationMode | None = None
    direction: Literal["+", "-"] | None = None
    entity_category: EntityCategory | None = None
    device_class: SensorDeviceClass | None = None
    state_class: SensorStateClass | None = None
    options: tuple[str, ...] | None = None
    advanced: bool = False
    priority: int | None = None
    fixed: bool = False
    display_precision: int | None = None


DEVICE_CLASS_MAP: dict[OutputType, SensorDeviceClass] = {
    OutputType.POWER: SensorDeviceClass.POWER,
    OutputType.POWER_FLOW: SensorDeviceClass.POWER,
    OutputType.POWER_LIMIT: SensorDeviceClass.POWER,
    OutputType.ENERGY: SensorDeviceClass.ENERGY,
    OutputType.SHORTFALL: SensorDeviceClass.ENERGY,
    OutputType.STATE_OF_CHARGE: SensorDeviceClass.BATTERY,
    OutputType.COST: SensorDeviceClass.MONETARY,
    OutputType.PRICE: SensorDeviceClass.MONETARY,
    **dict.fromkeys(SHADOW_PRICE_TYPES, SensorDeviceClass.MONETARY),
    OutputType.DURATION: SensorDeviceClass.DURATION,
    OutputType.STATUS: SensorDeviceClass.ENUM,
}

STATE_CLASS_MAP: dict[OutputType, SensorStateClass | None] = {
    OutputType.POWER: SensorStateClass.MEASUREMENT,
    OutputType.POWER_FLOW: SensorStateClass.MEASUREMENT,
    OutputType.POWER_LIMIT: SensorStateClass.MEASUREMENT,
    OutputType.STATE_OF_CHARGE: SensorStateClass.MEASUREMENT,
    OutputType.DURATION: SensorStateClass.MEASUREMENT,
}

STATUS_OPTIONS: tuple[str, ...] = tuple(
    sorted(  # Keep a stable order for enum options in Home Assistant UI
        {
            OPTIMIZATION_STATUS_DEGRADED,
            OPTIMIZATION_STATUS_FAILED,
            OPTIMIZATION_STATUS_PENDING,
            OPTIMIZATION_STATUS_SUCCESS,
        }
    )
)


def detect_currency_symbol(
    source_states: Mapping[str, "EntityState"],
    *,
    fallback_currency: str | None = None,
) -> str:
    """Detect the user's currency symbol from source entity units.

    Scans entity states for a price-like unit (e.g. ``£/kWh``) and returns the
    currency prefix, or the main currency of a minor unit such as ``p/kWh``.
    Cents written as ``c/kWh`` name no currency and are skipped. Falls back to
    the configured currency when no price entity names one, and then ``$`` if
    no configured currency is available. A currency code such as ``EUR`` reads
    as its symbol, so every spelling of a currency shows the same way.
    """
    for state in source_states.values():
        if (currency := price_currency(state.attributes.get("unit_of_measurement"))) is not None:
            return currency_symbol(currency)
    return currency_symbol(fallback_currency) if fallback_currency else "$"


def price_currency_sources(source_states: Mapping[str, "EntityState"]) -> dict[str, list[str]]:
    """Group the source entities that report a price by the currency they report it in.

    A currency code and its symbol, such as ``EUR`` and ``€``, group together.
    Cents written as ``c/kWh`` name no currency and are left out.
    """
    sources: dict[str, list[str]] = {}
    for entity_id, state in source_states.items():
        if (currency := price_currency(state.attributes.get("unit_of_measurement"))) is not None:
            sources.setdefault(currency_symbol(currency), []).append(entity_id)
    return sources


def forecast_datetimes(timestamps: Sequence[float]) -> tuple[datetime, ...] | None:
    """Convert horizon timestamps to datetimes in Home Assistant's time zone.

    Every output sensor's forecast shares these times, so they are converted once
    per optimization. Returns None when a timestamp is outside the supported range.
    """
    local_tz = dt_util.get_default_time_zone()
    try:
        return tuple(datetime.fromtimestamp(timestamp, tz=local_tz) for timestamp in timestamps)
    except ValueError:
        return None


def build_coordinator_output(
    output_name: ElementOutputName,
    output_data: OutputData,
    *,
    forecast_times: tuple[datetime, ...] | None,
    currency_sym: str,
) -> CoordinatorOutput:
    """Convert model output values into coordinator state and forecast.

    This function handles the boundary alignment problem where different output types
    require different numbers of timestamps:

    - **Interval values** (power, prices): Average values over time periods.
      These have n values, each representing the average from the start
      of that period to its end. Use the first n timestamps.

    - **Boundary values** (energy, SOC): Instantaneous state at specific points in time.
      These have n+1 values representing the state at each time boundary.
      Use all n+1 timestamps.

    The forecast_times tuple contains n+1 datetimes (all boundaries), from
    ``forecast_datetimes``. Each output type zips its values with however
    many times it needs.

    Example with 3 periods of 5 minutes starting at 12:00:
      - forecast_times: [12:00, 12:05, 12:10, 12:15] (n+1 = 4 boundaries)
      - Interval values (n=3): zip with [12:00, 12:05, 12:10]
      - Boundary values (n=4): zip with [12:00, 12:05, 12:10, 12:15]

    Interval forecasts carry the previous interpolation mode, so a HAEO input
    reading one holds each value across its period rather than ramping.
    """

    values = tuple(output_data.values)
    if output_data.state is not None:
        state = output_data.state
    elif not values:
        state = None
    elif output_data.state_last:
        state = values[-1]
    else:
        state = values[0]
    forecast: list[ForecastPoint] | None = None
    interpolation_mode: InterpolationMode | None = None

    if forecast_times and len(values) > 1:
        # Interval values use n_periods times and boundary values use all n_periods+1
        if len(values) not in (len(forecast_times) - 1, len(forecast_times)):
            msg = (
                f"Output {output_name!r} has {len(values)} values for {len(forecast_times)} forecast times; "
                f"expected {len(forecast_times) - 1} interval values or {len(forecast_times)} boundary values"
            )
            raise ValueError(msg)
        forecast = [
            ForecastPoint(time=time, value=value)
            for time, value in zip(forecast_times[: len(values)], values, strict=True)
        ]
        if len(values) < len(forecast_times):
            interpolation_mode = InterpolationMode.PREVIOUS

    return CoordinatorOutput(
        type=output_data.type,
        unit=localize_currency(output_data.unit, currency_sym),
        state=state,
        forecast=forecast,
        interpolation_mode=interpolation_mode,
        direction=output_data.direction,
        entity_category=EntityCategory.DIAGNOSTIC if output_data.diagnostic else None,
        device_class=DEVICE_CLASS_MAP.get(output_data.type),
        state_class=STATE_CLASS_MAP.get(output_data.type),
        options=(STATUS_OPTIONS if output_data.type == OutputType.STATUS else None),
        advanced=output_data.advanced,
        priority=output_data.priority,
        fixed=output_data.fixed,
        display_precision=output_data.display_precision,
    )


def build_optimization_context(
    hub_config: Mapping[str, object],
    participant_configs: Mapping[str, ElementConfigSchema],
    input_stores: Mapping["InputStoreKey", "InputStore"],
    horizon_manager: HorizonManager,
) -> OptimizationContext:
    """Build an optimization context by pulling from existing sources."""
    source_states: dict[str, EntityState] = {}
    for store in input_stores.values():
        source_states.update(store.captured_source_states)

    horizon_start = horizon_manager.current_start_time
    if horizon_start is None:
        horizon_start = datetime.now(UTC)

    return OptimizationContext(
        hub_config=hub_config,
        horizon_start=horizon_start,
        participants=dict(participant_configs),
        source_states=source_states,
    )


type SubentryDevices = dict[ElementDeviceName, dict[ElementOutputName | NetworkOutputName, CoordinatorOutput]]
type ElementOutputs = dict[str, Mapping[ElementDeviceName, Mapping[ElementOutputName, OutputData]]]


@dataclass(slots=True)
class CoordinatorData:
    """Result of an optimization run including inputs and outputs."""

    context: OptimizationContext
    """Immutable snapshot of all inputs used for this optimization."""

    outputs: dict[str, SubentryDevices]
    """Element outputs organized by element_name -> device_name -> output_name."""

    started_at: datetime
    """When the optimization started."""

    completed_at: datetime
    """When the optimization completed."""

    degraded_inputs: dict["InputStoreKey", DegradedInput] = field(default_factory=dict)
    """Inputs the optimization used a reading held past the hold for, with the sources held."""


class HaeoDataUpdateCoordinator(DataUpdateCoordinator[CoordinatorData]):
    """Data update coordinator for HAEO integration.

    Reads pre-loaded data from input entities (HaeoInputNumber/HaeoInputSwitch)
    instead of loading directly from source entities. This provides:
    - Single source of truth for loaded data
    - User visibility into intermediate values
    - Event-driven optimization triggered by input entity changes

    Custom debouncing logic:
    - Optimize immediately when inputs are valid and aligned
    - During cooldown period, batch updates and optimize after cooldown expires
    - No time-based updates - driven entirely by input entity changes
    """

    config_entry: "HaeoConfigEntry"

    def __init__(self, hass: HomeAssistant, config_entry: "HaeoConfigEntry") -> None:
        """Initialize the coordinator for an entry whose runtime data is already set.

        Raises:
            RuntimeError: When the entry has no runtime data.

        """
        if config_entry.runtime_data is None:
            msg = "The config entry's runtime data must be set before its coordinator is created"
            raise RuntimeError(msg)
        self._runtime_data: HaeoRuntimeData = config_entry.runtime_data

        # Built by async_initialize, once every input has loaded
        self._network: Network | None = None
        self._element_updaters: dict[str, ElementUpdater] = {}
        # The network's outputs are keyed by its subentry's title, which its sensors look them up by
        self._network_subentry_title = network_subentry(config_entry).title
        # The last reported plan, so a plan that decides the same is not reported again
        self._plan_explanation: PlanExplanation | None = None
        # What the last reported plan was made with, to say what differs when a plan revises it
        self._plan_inputs: PlanInputs | None = None
        # The latest plan that decided differently, until the status sensor reports it
        self._plan_report: PlanReport | None = None
        # Called when there is a plan to report
        self._plan_listeners: list[Callable[[], None]] = []
        # Explains the plan just solved, until its outputs are published
        self._explain_solved: Callable[[], Coroutine[None, None, None]] | None = None
        self._explaining: asyncio.Task[None] | None = None
        # The context of the optimize action that requested the next optimization, and of the running one
        self._action_context: Context | None = None
        self._run_context: Context | None = None
        self.topology: dict[str, JsonValueType] = {}  # Serialized topology for frontend

        # Snapshot the participant structure (which elements exist and the shape
        # of each, including list fields like policy rules) taken from the same
        # subentry view that built the input stores. Field *values* are read live
        # from the stores at optimization time, so value edits still apply; only
        # the structure is fixed. Structural changes always trigger a reload,
        # which rebuilds both the stores and this snapshot together. Reading the
        # structure live instead would let a subentry committed during setup's
        # awaits (which schedules its own reload) leak in without matching
        # stores, breaking config assembly.
        self._participant_configs: dict[str, ElementConfigSchema] = get_element_configs(
            config_entry,
            {
                participant.name: participant.subentry.subentry_id
                for participant in collect_element_subentries(config_entry)
            },
        )

        # Custom debouncing state
        advanced_data = config_entry.data.get(HUB_SECTION_ADVANCED, {})
        self._debounce_seconds = float(advanced_data.get(CONF_DEBOUNCE_SECONDS, DEFAULT_DEBOUNCE_SECONDS))
        self._relax_infeasible: bool = advanced_data.get(CONF_RELAX_INFEASIBLE, False)
        # When the last optimization started or ended, on the monotonic clock, so the
        # debounce window holds when the wall clock is set back
        self._last_optimization_time: float | None = None
        self._debounce_timer: CALLBACK_TYPE | None = None
        # The optimization requested in this event loop pass, which starts on the next iteration
        self._pending_optimization: asyncio.Task[None] | None = None
        # Held while an optimization runs, so optimizations never overlap
        self._optimization_lock = asyncio.Lock()
        # How many optimizations are waiting for the running one to end
        self._waiting_optimizations = 0
        # Whether an optimization is wanted without waiting out the debounce window
        self._skip_debounce = False
        # Optimize actions waiting for the result of the next optimization to start
        self._result_waiters: list[asyncio.Future[None]] = []
        # Whether an optimization was requested that no optimization has started reading inputs for since
        self._rerun_wanted: bool = False
        # When optimizations started failing, and whether that failure raises an issue of its own
        self._failing_since: float | None = None
        self._failure_reported = False
        self._failure_issue_raised = False
        # Elements whose inputs changed since an optimization last applied them to the network
        self._stale_elements: set[str] = set()
        # New degraded input issues wait until one hold has passed since setup, on the
        # monotonic clock, so sources that have not reported yet after a restart
        # are not reported while their integrations start
        hold_seconds = float(advanced_data.get(CONF_INPUT_HOLD_SECONDS, DEFAULT_INPUT_HOLD_SECONDS))
        self._repair_grace_ends = time.monotonic() + hold_seconds
        self._repair_grace_timer: CALLBACK_TYPE | None = None

        # No update_interval - we're event-driven from input entities
        # No request_refresh_debouncer - we handle debouncing ourselves
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{config_entry.entry_id}",
            config_entry=config_entry,
            always_update=False,
        )

        # State change subscriptions - set up in async_initialize()
        self._state_change_unsubs: list[Callable[[], None]] = []

    @property
    def network(self) -> Network:
        """Return the network that async_initialize built.

        Raises:
            RuntimeError: Before async_initialize has built it.

        """
        if self._network is None:
            msg = "The network is built by async_initialize"
            raise RuntimeError(msg)
        return self._network

    async def async_initialize(self) -> None:
        """Initialize the network and set up subscriptions.

        Must be called after the coordinator is created but before any optimizations.
        This is called from async_setup_entry after all input entities are loaded.
        """
        loaded_configs = self.loaded_configs()

        _LOGGER.debug("Initializing network with %d participants", len(loaded_configs))

        network = self._build_network(loaded_configs)

        # Build topology for frontend card
        element_types = {name: str(config[CONF_ELEMENT_TYPE]) for name, config in loaded_configs.items()}
        self.topology = serialize_topology(network, element_types=element_types)
        evaluate_network_connectivity(self.hass, self.config_entry, participants=loaded_configs)

        self._subscribe_to_input_stores()

    def _build_network(self, loaded_configs: dict[str, ElementConfigData]) -> Network:
        """Build the network over the current horizon's periods from the loaded element configs."""
        self._network = build_network(
            f"haeo_network_{self.config_entry.entry_id}",
            loaded_configs,
            self._runtime_data.horizon_manager.periods_seconds,
            relax_infeasible=self._relax_infeasible,
        )
        self._element_updaters = build_element_updaters(self._network, loaded_configs)
        return self._network

    def _subscribe_to_input_stores(self) -> None:
        """Subscribe to value changes from input stores.

        Sets up per-store listeners so each store only updates its specific
        element's TrackedParams when its value changes.

        Also subscribes to the auto-optimize switch to control horizon manager
        pause/resume and trigger optimization on re-enable.
        """
        runtime_data = self._runtime_data

        # Subscribe to auto-optimize switch state changes
        if runtime_data.auto_optimize_switch is not None:
            self._state_change_unsubs.append(
                async_track_state_change_event(
                    self.hass,
                    [runtime_data.auto_optimize_switch.entity_id],
                    self._handle_auto_optimize_switch_change,
                )
            )
            # Apply the switch's initial state, which may have been restored. This
            # happens before subscribing to the horizon, so resuming it does not
            # request the optimization that setup runs itself.
            self._apply_auto_optimize_state(is_enabled=runtime_data.auto_optimize_switch.is_on or False)

        # Horizon changes require a full re-optimization. The new period durations
        # are applied to the network when that optimization runs.
        runtime_data.horizon_manager.subscribe(self._handle_horizon_change)

        # Subscribe each store to update only its element when its value changes
        for (element_name, _field_path), store in runtime_data.input_stores.items():
            self._state_change_unsubs.append(store.add_listener(self._create_store_listener(element_name)))

    def _create_store_listener(self, element_name: str) -> Callable[[], None]:
        """Create a listener that updates a specific element when its inputs change."""

        @callback
        def store_listener() -> None:
            self._handle_element_update(element_name)

        return store_listener

    @callback
    def _handle_element_update(self, element_name: str) -> None:
        """Mark an element whose inputs changed, so the next optimization applies them, and request one."""
        self._stale_elements.add(element_name)
        self.signal_optimization_stale()

    @callback
    def _handle_horizon_change(self) -> None:
        """Optimize for the new horizon without waiting out the debounce window.

        Until it does, every output plans from a period that has already ended.
        Input stores subscribe to the horizon first, so their reload for the new
        horizon usually requests an optimization through the debounce window
        before this runs; this replaces that wait. The optimization still starts
        on the next loop iteration, so every input reloaded in this pass is marked
        stale before it reads them. It also covers a roll that no input reloads for.
        """
        if self.auto_optimize_enabled:
            self._request_optimization(immediate=True)

    @callback
    def _handle_auto_optimize_switch_change(self, event: Event[EventStateChangedData]) -> None:
        """Handle auto-optimize switch state change.

        Turning it on resumes the horizon and requests an optimization that
        catches up on changes made while it was off, unless resuming the horizon
        already started one. Turning it off pauses the horizon.
        """
        new_state = event.data["new_state"]
        if new_state is None:
            return

        is_enabled = new_state.state == STATE_ON
        self._apply_auto_optimize_state(is_enabled=is_enabled)
        if is_enabled and not self._optimization_lock.locked():
            self.signal_optimization_stale()

    def _apply_auto_optimize_state(self, *, is_enabled: bool) -> None:
        """Pause or resume the horizon manager to match the auto-optimize setting.

        Pausing cancels a scheduled automatic optimization, but not one an optimize
        action waits for.
        """
        if is_enabled:
            self._runtime_data.horizon_manager.resume()
        else:
            if not self._result_waiters:
                self._cancel_scheduled_optimization()
            self._runtime_data.horizon_manager.pause()

    @property
    def auto_optimize_enabled(self) -> bool:
        """Return whether automatic optimization is enabled.

        Reads from the auto-optimize switch entity stored in runtime_data.
        """
        switch = self._runtime_data.auto_optimize_switch
        if switch is None:
            msg = "auto_optimize_switch not available"
            raise RuntimeError(msg)
        return switch.is_on or False

    async def async_run_optimization(self, *, immediate: bool = True, context: Context | None = None) -> None:
        """Return once the next optimization to start has finished, whatever the auto-optimize setting.

        An optimization already scheduled is that next one. Otherwise this requests
        one, which starts on the next loop iteration when immediate, or once the
        debounce window has passed. While forecast inputs are still loading for a
        new horizon, it waits for them to load.

        ``context`` is the context of the call that asked for it, which the logbook
        shows as the cause of a plan it reports.

        Raises:
            HomeAssistantError: When that optimization fails.

        """
        result: asyncio.Future[None] = self.hass.loop.create_future()
        self._result_waiters.append(result)
        self._action_context = context
        try:
            self._request_optimization(immediate=immediate)
            await result
        finally:
            if result in self._result_waiters:
                self._result_waiters.remove(result)

    async def async_refresh(self) -> None:
        """Optimize with the current inputs, after any optimization already running."""
        await self._optimize()

    async def async_request_refresh(self) -> None:
        """Optimize when the debounce window allows, as an entity update requests."""
        self._request_optimization()

    async def _optimize(self) -> bool:
        """Optimize with the current inputs once any optimization already running ends.

        Returns False when the optimization is skipped because forecast inputs are
        still loading for a new horizon; they request another once loaded. Requests
        made while an optimization runs share one follow-up, since it reads every
        input as it is when it starts.
        """
        self._rerun_wanted = True
        self._waiting_optimizations += 1
        try:
            await self._optimization_lock.acquire()
        finally:
            self._waiting_optimizations -= 1
        try:
            # An optimization that started after this request has already read the inputs
            if not self._rerun_wanted:
                return True
            if not self._are_inputs_aligned():
                return False
            self._rerun_wanted = False
            self._skip_debounce = False
            waiters, self._result_waiters = self._result_waiters, []
            self._run_context, self._action_context = self._action_context, None
            await super().async_refresh()
            self._start_explaining()
        finally:
            self._optimization_lock.release()
        failure = self._optimization_failure()
        for waiter in waiters:
            if not waiter.done():
                if failure is None:
                    waiter.set_result(None)
                else:
                    waiter.set_exception(failure)
        # Inputs that changed while it ran request another through the debounce window,
        # unless an optimization waiting for this one reads them first
        if self._rerun_wanted and not self._waiting_optimizations:
            self.signal_optimization_stale()
        return True

    def _optimization_failure(self) -> HomeAssistantError | None:
        """Return the error of the latest optimization, translated for the user, or None when it succeeded."""
        if self.last_update_success:
            return None
        if isinstance(self.last_exception, HomeAssistantError):
            return self.last_exception
        return HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key="optimization_failed",
            translation_placeholders={"error": str(self.optimization_error)},
        )

    @callback
    def signal_optimization_stale(self) -> None:
        """Request an optimization because inputs changed, when auto-optimize is on or an optimize action waits."""
        if self.auto_optimize_enabled or self._result_waiters:
            self._request_optimization()

    @callback
    def _request_optimization(self, *, immediate: bool = False) -> None:
        """Optimize on the next loop iteration, or once the running optimization and debounce window have passed.

        An immediate request skips the debounce window, for this request and every
        other until an optimization starts reading the inputs, so a request that
        waits for inputs to align or for the running optimization keeps skipping it.
        """
        self._rerun_wanted = True
        self._skip_debounce = self._skip_debounce or immediate
        if self._skip_debounce:
            self._cancel_debounce_timer()
        # The running optimization requests the follow-up when it ends, and a scheduled one meets this request
        if (
            self._optimization_lock.locked()
            or self._debounce_timer is not None
            or self._pending_optimization is not None
        ):
            return
        if self._last_optimization_time is not None and not self._skip_debounce:
            elapsed = time.monotonic() - self._last_optimization_time
            if elapsed < self._debounce_seconds:
                self._debounce_timer = async_call_later(
                    self.hass, self._debounce_seconds - elapsed, self._debounce_timer_callback
                )
                return
        self._schedule_optimization()

    @callback
    def _debounce_timer_callback(self, _now: datetime) -> None:
        """Optimize once the debounce window has passed."""
        self._debounce_timer = None
        self._schedule_optimization()

    @callback
    def _schedule_optimization(self) -> None:
        """Start an optimization on the next event loop iteration, unless one is already scheduled.

        Not starting it eagerly lets every input notified in this pass mark its
        element stale before the optimization reads them.
        """
        if self._pending_optimization is None:
            self._pending_optimization = self.hass.async_create_task(self._optimize_scheduled(), eager_start=False)

    async def _optimize_scheduled(self) -> None:
        """Run the scheduled optimization, unless an optimization has read the inputs since it was requested."""
        self._pending_optimization = None
        if self._rerun_wanted:
            await self._optimize()

    def _cancel_debounce_timer(self) -> None:
        """Cancel the optimization waiting out the debounce window."""
        if self._debounce_timer is not None:
            self._debounce_timer()
            self._debounce_timer = None

    def _cancel_scheduled_optimization(self) -> None:
        """Cancel the optimization waiting out the debounce window or for the next event loop iteration."""
        self._skip_debounce = False
        self._cancel_debounce_timer()
        if self._pending_optimization is not None:
            self._pending_optimization.cancel()
            self._pending_optimization = None

    def _are_inputs_aligned(self) -> bool:
        """Return whether every forecast input is loaded for the horizon's current start.

        Scalar (non-forecast) inputs are alignment-neutral since they have no
        time-series data to align.
        """
        expected_start = self._runtime_data.horizon_manager.get_forecast_timestamps()[0]
        # A store that rejected its source's value, or could not load it, keeps its
        # previous horizon; the update reports the problem instead of waiting on
        # alignment that will not come.
        return all(
            store.horizon_start is not None and abs(store.horizon_start - expected_start) <= 1.0
            for store in self._runtime_data.input_stores.values()
            if store.time_series and store.available
        )

    @property
    def relax_infeasible(self) -> bool:
        """Return whether an infeasible plan is relaxed rather than failing."""
        return self._relax_infeasible

    def loaded_configs(self) -> dict[str, ElementConfigData]:
        """Assemble every element's config from the resolved values of its input stores."""
        forecast_times = self._runtime_data.horizon_manager.get_forecast_timestamps()
        field_values: dict[str, dict[InputFieldPath, InputValue | None]] = {}
        for (name, field_path), store in self._runtime_data.input_stores.items():
            field_values.setdefault(name, {})[field_path] = store.value
        return {
            name: load_element_config_from_values(name, config, field_values.get(name, {}), forecast_times)
            for name, config in self._participant_configs.items()
        }

    def cleanup(self) -> None:
        """Clean up coordinator resources when unloading."""
        for unsub in self._state_change_unsubs:
            unsub()
        self._state_change_unsubs.clear()
        self._cancel_scheduled_optimization()
        if self._repair_grace_timer is not None:
            self._repair_grace_timer()
            self._repair_grace_timer = None
        self._stale_elements.clear()
        # Optimize actions still waiting get no optimization from this coordinator
        for waiter in self._result_waiters:
            if not waiter.done():
                waiter.set_exception(
                    HomeAssistantError(
                        translation_domain=DOMAIN,
                        translation_key="config_entry_not_loaded",
                        translation_placeholders={
                            "entry_id": self.config_entry.entry_id,
                            "state": str(self.config_entry.state),
                        },
                    )
                )
        self._result_waiters.clear()

    async def _save_failure_diagnostics(
        self, context: OptimizationContext, started_at: datetime, kind: str, failure: dict[str, object]
    ) -> str | None:
        """Save diagnostics of the optimization that just failed or was relaxed, and return the file's path.

        They hold the config and inputs the optimization used, so the failure can be
        run again from the file a user attaches to a report. Returns None when the
        diagnostics cannot be collected or written, so its issue waits for the next
        optimization rather than the plan or its error being lost.
        """
        # Imported here because the diagnostics package imports the integration, which imports this module
        from custom_components.haeo.diagnostics import diagnostics_from_context  # noqa: PLC0415

        now = dt_util.now()
        try:
            result = await diagnostics_from_context(
                self.hass, self.config_entry, context, started_at=started_at, completed_at=now, outputs=None
            )
            path = await async_save_diagnostics(self.hass, {**result.to_dict(), "failure": failure}, kind, now)
        except Exception:
            # Any failure here must not replace the report of the plan it describes
            _LOGGER.exception(
                "Could not save the %s plan's diagnostics, so its repair issue waits for the next plan", kind
            )
            return None
        return str(path)

    @property
    def optimization_status(self) -> str:
        """Return whether the latest optimization succeeded, succeeded degraded, failed, or has not run yet.

        A degraded optimization succeeded on at least one reading held past the hold.
        """
        if not self.last_update_success:
            return OPTIMIZATION_STATUS_FAILED
        if not self.data:
            return OPTIMIZATION_STATUS_PENDING
        return OPTIMIZATION_STATUS_DEGRADED if self.data.degraded_inputs else OPTIMIZATION_STATUS_SUCCESS

    @property
    def optimization_error(self) -> str | None:
        """Return why the latest optimization failed, or None if it did not fail."""
        error = self.last_exception
        if self.last_update_success or error is None:
            return None
        message = str(error)
        if isinstance(error, HomeAssistantError):
            return message or type(error).__name__
        # Other exceptions often need their type to make sense, such as a KeyError
        return f"{type(error).__name__}: {message}" if message else type(error).__name__

    @callback
    def _async_refresh_finished(self) -> None:
        """Report failed optimizations.

        Home Assistant only notifies listeners when a refresh switches between
        failing and succeeding, so a failure that follows another failure notifies
        them here, keeping the reported error current. Once optimizations have kept
        failing for a while, a repair issue is raised, and the next success
        dismisses it.
        """
        super()._async_refresh_finished()
        if self.last_update_success:
            self._failing_since = None
            self._failure_issue_raised = False
            dismiss_optimization_failure_issue(self.hass, self.config_entry.entry_id)
            return
        now = time.time()
        reported = isinstance(self.last_exception, ReportedUpdateFailed)
        if self._failing_since is None:
            self._failing_since = now
            self._failure_reported = reported
            return
        self.async_update_listeners()
        # Time spent failing for a cause with its own issue does not count toward the general one
        if reported != self._failure_reported:
            self._failing_since = now
            self._failure_reported = reported
            # A cause with its own issue replaces the general one, so the user sees one issue
            self._failure_issue_raised = False
            dismiss_optimization_failure_issue(self.hass, self.config_entry.entry_id)
        if reported:
            return
        if not self._failure_issue_raised and now - self._failing_since >= FAILURE_SECONDS_BEFORE_REPAIR_ISSUE:
            self._failure_issue_raised = True
            create_optimization_persistent_failure_issue(
                self.hass, self.config_entry.entry_id, str(self.optimization_error)
            )

    async def _async_update_data(self) -> CoordinatorData:
        """Optimize with the inputs as they are now and build the outputs of the plan."""
        start_time = time.time()
        started_at = dt_util.utc_from_timestamp(start_time).astimezone()
        # Mark the start at once, so the debounce window holds back requests while this runs
        self._last_optimization_time = time.monotonic()

        horizon_manager = self._runtime_data.horizon_manager
        forecast_timestamps = horizon_manager.get_forecast_timestamps()
        context = build_optimization_context(
            hub_config=self.config_entry.data,
            participant_configs=self._participant_configs,
            input_stores=self._runtime_data.input_stores,
            horizon_manager=horizon_manager,
        )
        degraded = self._check_inputs(context)
        loaded_configs = self.loaded_configs()

        _LOGGER.debug("Running optimization with %d participants", len(loaded_configs))

        # Bring the network to the horizon the inputs were loaded for, and apply the
        # inputs that changed, before the solve is handed to the executor, so the
        # network is never mutated while it is being solved
        network = self.network
        if network.n_periods == len(horizon_manager.periods_seconds):
            network.update_periods(periods_in_hours(horizon_manager.periods_seconds))
            for element_name in self._stale_elements:
                self._element_updaters[element_name](loaded_configs[element_name])
        else:
            # An entity horizon can change how many periods it has, and the network's
            # variables are sized for the count it was built with
            _LOGGER.debug("Rebuilding the network for %d periods", len(horizon_manager.periods_seconds))
            network = self._build_network(loaded_configs)
        self._stale_elements.clear()

        cost = await self._solve(network, context, started_at, forecast_timestamps)

        end_time = time.time()
        self._last_optimization_time = time.monotonic()
        _LOGGER.debug("Optimization completed successfully with cost: %s", cost)
        await self._report_relaxations(network, context, started_at, forecast_timestamps)

        currency_sym = detect_currency_symbol(context.source_states, fallback_currency=self.hass.config.currency)
        element_outputs = _element_outputs(network, context, loaded_configs)
        data = CoordinatorData(
            context=context,
            outputs=self._build_outputs(
                element_outputs, cost, end_time - start_time, forecast_timestamps, currency_sym
            ),
            started_at=started_at,
            completed_at=dt_util.utc_from_timestamp(end_time).astimezone(),
            degraded_inputs=degraded,
        )
        self._explain_solved = partial(
            self._explain_plan,
            network,
            element_outputs,
            loaded_configs,
            forecast_timestamps,
            currency_sym,
            self._run_context,
        )
        return data

    def _check_inputs(self, context: OptimizationContext) -> dict["InputStoreKey", DegradedInput]:
        """Raise when an input cannot be read, keep the input repair issues current, and return the degraded inputs.

        When any input is unavailable the optimization is skipped, matching the
        behaviour during initial setup where the integration stays in the "not
        ready" state until every store can supply data. Inputs that have no reading
        get a repair issue naming their sensors; rejected values are reported
        through their own error. Inputs planned on a reading held past the hold
        get a warning issue naming the sensors and since when, once one hold has
        passed since setup.
        """
        input_stores = self._runtime_data.input_stores
        entry_id = self.config_entry.entry_id
        unavailable, degraded = self._sync_input_issues(in_grace=time.monotonic() < self._repair_grace_ends)
        raise_for_rejected_input(self.hass, entry_id, input_stores, UpdateFailed)
        if unavailable:
            key, entities = next(iter(unavailable.items()))
            raise ReportedUpdateFailed(
                translation_domain=DOMAIN,
                translation_key="input_unavailable",
                translation_placeholders=unavailable_input_placeholders(self.hass, entry_id, key, entities),
            )
        sync_mixed_price_currencies_issue(self.hass, entry_id, price_currency_sources(context.source_states))
        return degraded

    def _sync_input_issues(
        self, *, in_grace: bool
    ) -> tuple[dict["InputStoreKey", tuple[str, ...]], dict["InputStoreKey", DegradedInput]]:
        """Keep the input repair issues current, and return the unavailable and degraded inputs.

        ``in_grace`` is whether one hold has not yet passed since setup. Inputs
        that become degraded in it get no issue yet, and the issues are synced
        again once it has passed.
        """
        input_stores = self._runtime_data.input_stores
        unavailable = unavailable_input_sources(input_stores, lambda store: not store.available)
        degraded = degraded_inputs(input_stores)
        if in_grace and degraded and self._repair_grace_timer is None:
            grace_left = self._repair_grace_ends - time.monotonic()
            self._repair_grace_timer = async_call_later(self.hass, grace_left, self._end_repair_grace)
        sync_input_issues(
            self.hass,
            self.config_entry.entry_id,
            unavailable=unavailable,
            degraded=degraded,
            defer_new_degraded=in_grace,
        )
        return unavailable, degraded

    @callback
    def _end_repair_grace(self, _now: datetime) -> None:
        """Raise the issues of the inputs still degraded once the grace after setup has passed."""
        self._repair_grace_timer = None
        self._sync_input_issues(in_grace=False)

    async def _solve(
        self,
        network: Network,
        context: OptimizationContext,
        started_at: datetime,
        forecast_timestamps: Sequence[float],
    ) -> float:
        """Solve the network in the executor, reporting a plan that cannot be found."""
        entry_id = self.config_entry.entry_id
        try:
            return await self.hass.async_add_executor_job(network.optimize)
        except InfeasibleError as error:
            translation_key = "optimization_infeasible_unexplained"
            placeholders: dict[str, str] = {}
            if error.conflicts:
                translation_key = "optimization_infeasible"
                placeholders = {
                    "elements": _element_names(error.conflicts, context.participants),
                    "minutes": _minutes_into_plan(error.conflicts, forecast_timestamps),
                }
            if not optimization_infeasible_issue_raised(self.hass, entry_id) and (
                diagnostics := await self._save_failure_diagnostics(
                    context,
                    started_at,
                    "infeasible",
                    {"conflicts": [str(row) for row in error.conflicts]},
                )
            ):
                create_optimization_infeasible_issue(
                    self.hass,
                    entry_id,
                    translation_key,
                    {**placeholders, "planned_at": _plan_start(forecast_timestamps)},
                    diagnostics,
                )
            # Without its diagnostics the issue is not raised, so the general one reports the failure
            failure = (
                ReportedUpdateFailed if optimization_infeasible_issue_raised(self.hass, entry_id) else UpdateFailed
            )
            raise failure(
                translation_domain=DOMAIN,
                translation_key=translation_key,
                translation_placeholders=placeholders,
            ) from error
        except SolverError as error:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="optimization_solver_failed",
                translation_placeholders={"status": error.status},
            ) from error

    async def _report_relaxations(
        self,
        network: Network,
        context: OptimizationContext,
        started_at: datetime,
        forecast_timestamps: Sequence[float],
    ) -> None:
        """Log a plan that relaxed constraints, and raise its repair issue unless one is already raised."""
        if not network.relaxations:
            return
        _LOGGER.warning("The plan relaxed constraints it cannot meet: %s", listing(map(str, network.relaxations)))
        entry_id = self.config_entry.entry_id
        if optimization_relaxed_issue_raised(self.hass, entry_id):
            return
        diagnostics = await self._save_failure_diagnostics(
            context,
            started_at,
            "relaxed",
            {
                "conflicts": [str(row) for row in network.conflicts],
                "relaxations": [str(relaxation) for relaxation in network.relaxations],
            },
        )
        if diagnostics is None:
            return
        relaxed_rows = [relaxation.row for relaxation in network.relaxations]
        conflicts = network.conflicts or relaxed_rows
        create_optimization_relaxed_issue(
            self.hass,
            entry_id,
            {
                "elements": _element_names(conflicts, context.participants),
                "minutes": _minutes_into_plan(conflicts, forecast_timestamps),
                "relaxed_elements": _element_names(relaxed_rows, context.participants),
                "relaxed_periods": str(len({row.period for row in relaxed_rows if row.period is not None})),
                "planned_at": _plan_start(forecast_timestamps),
            },
            diagnostics,
        )

    @callback
    def _start_explaining(self) -> None:
        """Explain the plan just solved in the background, once its outputs are published.

        A plan still being explained is dropped, since this one replaces it. The
        task starts at once and reads the network before it first waits, so the
        next optimization can change the network while the plan is explained.
        """
        explain_solved, self._explain_solved = self._explain_solved, None
        if explain_solved is not None:
            if self._explaining is not None:
                self._explaining.cancel()
            self._explaining = self.config_entry.async_create_background_task(
                self.hass, self._report_explained(explain_solved()), f"{self.name}_explain_plan"
            )

    async def _report_explained(self, explaining: Coroutine[None, None, None]) -> None:
        """Tell the listeners once a plan is explained, when there is one to report, or log why it cannot be."""
        try:
            await explaining
        except Exception:
            _LOGGER.exception("Could not explain the plan, so the logbook leaves it out")
        if self._plan_report is not None:
            for listener in self._plan_listeners:
                listener()

    async def _explain_plan(
        self,
        network: Network,
        element_outputs: ElementOutputs,
        loaded_configs: Mapping[str, ElementConfigData],
        forecast_timestamps: Sequence[float],
        currency_sym: str,
        context: Context | None,
    ) -> None:
        """Log what the plan does now and why, and keep it to report when it decides differently.

        A decision that has already ended, as when the horizon still starts in a
        past period, is not kept: the next plan reports what applies now. A plan
        that decides differently before the end of the last reported plan's range
        revises it, and says what differs from it.
        """
        explanation = explain(
            network, element_outputs, loaded_configs, forecast_timestamps, currency_sym, previous=self._plan_explanation
        )
        reported = self._plan_explanation
        changed = (
            reported is None or decision(explanation) != decision(reported)
        ) and explanation.end > dt_util.utcnow()
        logged = _PLAN_LOGGER.isEnabledFor(logging.DEBUG)
        if changed or logged:
            # Solves the model again for each buffer and policy rule, so only for a plan that is shown
            searches = (
                *buffer_limits(network, forecast_timestamps, explanation),
                policy_limit(network, element_outputs, loaded_configs, forecast_timestamps, explanation),
            )
            limits = await self.hass.async_add_executor_job(lambda: [search() for search in searches])
            explanation = replace(
                explanation, reasons=(*explanation.reasons, *(limit for limit in limits if limit is not None))
            )
        inputs = self._plan_inputs
        if changed:
            inputs = plan_inputs(explanation, element_outputs, loaded_configs, forecast_timestamps)
            if self._plan_inputs is not None:
                explanation = replace(explanation, revises=revision(self._plan_inputs, inputs))
        if logged:
            plan, reasons = await self._render_plan(explanation, "en", TextFormat(dt_util.get_default_time_zone()))
            _PLAN_LOGGER.debug("%s", plan if reasons is None else f"{plan}\n{reasons}")
        if changed:
            plan, reasons = await self._render_plan(
                explanation, self.hass.config.language, await async_get_text_format(self.hass)
            )
            self._plan_report = PlanReport(
                {"message": plan, **asdict(explanation)},
                context,
                None
                if reasons is None
                else {
                    "message": reasons,
                    "start": explanation.start,
                    "end": explanation.end,
                    "unit": explanation.unit,
                    "reasons": [asdict(reason) for reason in explanation.reasons],
                },
            )
            # Kept only now, so a plan whose text could not be made is reported by the next one
            self._plan_explanation = explanation
            self._plan_inputs = inputs

    @property
    def input_source_entity_ids(self) -> frozenset[str]:
        """Return the entities HAEO's inputs read their values from."""
        return frozenset(
            entity_id for store in self._runtime_data.input_stores.values() for entity_id in store.source_entity_ids
        )

    @callback
    def async_add_plan_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call a listener when there is a plan to report, and return a function that stops it."""
        self._plan_listeners.append(listener)
        return partial(self._plan_listeners.remove, listener)

    def take_plan_report(self) -> PlanReport | None:
        """Return the plan that decided differently since the last call, or None when there is none.

        The status sensor reports it, so the report belongs to that entity even
        when the plan was made before the sensor was added.
        """
        report, self._plan_report = self._plan_report, None
        return report

    async def _render_plan(
        self, explanation: PlanExplanation, language: str, text_format: TextFormat
    ) -> tuple[str, str | None]:
        """Return the plan as text in a language, and its reasons, or None when it has none."""
        names = await self._explanation_names(language)
        return render_plan(explanation, names, text_format), render_reasons(explanation, names, text_format)

    async def _explanation_names(self, language: str) -> ExplanationNames:
        """Return the translations a plan's text is made from, in a language."""
        prefix = f"component.{DOMAIN}"
        common = await async_get_translations(self.hass, language, "common", integrations=[DOMAIN])
        entity = await async_get_translations(self.hass, language, "entity", integrations=[DOMAIN])
        subentries = await async_get_translations(self.hass, language, "config_subentries", integrations=[DOMAIN])
        subentry_prefix = f"{prefix}.config_subentries."
        return ExplanationNames(
            common={key.removeprefix(f"{prefix}.common."): value for key, value in common.items()},
            input_names={
                **_entity_names(entity, f"{prefix}.entity.number."),
                **_entity_names(entity, f"{prefix}.entity.switch."),
            },
            element_types={
                key.removeprefix(subentry_prefix).removesuffix(".entry_type"): value
                for key, value in subentries.items()
                if key.startswith(subentry_prefix) and key.endswith(".entry_type")
            },
        )

    def _build_outputs(
        self,
        element_outputs: ElementOutputs,
        cost: float,
        duration: float,
        forecast_timestamps: Sequence[float],
        currency_sym: str,
    ) -> dict[str, SubentryDevices]:
        """Build the outputs of a plan, keyed by element, device, and output name."""
        network_output_data: dict[NetworkOutputName, OutputData] = {
            OUTPUT_NAME_OPTIMIZATION_COST: OutputData(type=OutputType.COST, unit="$", values=(cost,)),
            OUTPUT_NAME_OPTIMIZATION_DURATION: OutputData(
                type=OutputType.DURATION, unit=UnitOfTime.SECONDS, values=(duration,), diagnostic=True
            ),
        }
        outputs: dict[str, SubentryDevices] = {
            # HAEO outputs use network subentry name as key, network element type as device
            self._network_subentry_title: {
                ELEMENT_TYPE_NETWORK: {
                    name: build_coordinator_output(name, output, forecast_times=None, currency_sym=currency_sym)
                    for name, output in network_output_data.items()
                }
            }
        }

        forecast_times = forecast_datetimes(forecast_timestamps)
        for element_name, adapter_outputs in element_outputs.items():
            subentry_devices: SubentryDevices = {
                device_name: {
                    output_name: build_coordinator_output(
                        output_name, output_data, forecast_times=forecast_times, currency_sym=currency_sym
                    )
                    for output_name, output_data in device_outputs.items()
                }
                for device_name, device_outputs in adapter_outputs.items()
                if device_outputs
            }
            if subentry_devices:
                outputs[element_name] = subentry_devices
        return outputs


def _entity_names(translations: Mapping[str, str], prefix: str) -> dict[str, str]:
    """Return the names of the entities of one platform by translation key."""
    return {
        key.removeprefix(prefix).removesuffix(".name"): value
        for key, value in translations.items()
        if key.startswith(prefix) and key.endswith(".name")
    }


def _element_outputs(
    network: Network, context: OptimizationContext, loaded_configs: Mapping[str, ElementConfigData]
) -> ElementOutputs:
    """Return each element's outputs, keyed by device and output name, from the solved network.

    Each element's adapter turns model outputs into the outputs of its devices,
    of which an element may have several (e.g., battery regions).
    """
    model_outputs: dict[str, Mapping[ModelOutputName, OutputData]] = {
        element_name: element.outputs() for element_name, element in network.elements.items()
    }
    element_outputs: ElementOutputs = {}
    for element_name, element_config in context.participants.items():
        element_type = element_config[CONF_ELEMENT_TYPE]
        try:
            element_outputs[element_name] = ELEMENT_TYPES[element_type].outputs(
                name=element_name,
                model_outputs=model_outputs,
                config=loaded_configs[element_name],
                periods=network.periods,
            )
        except KeyError:
            _LOGGER.exception(
                "Failed to get outputs for config element %r (type=%r): missing model element. "
                "Available model elements: %s",
                element_name,
                element_type,
                list(model_outputs.keys()),
            )
            raise
    return element_outputs


def _plan_start(forecast_timestamps: Sequence[float]) -> str:
    """Return the local time the plan starts, which places a repair issue read later."""
    return f"{dt_util.as_local(dt_util.utc_from_timestamp(forecast_timestamps[0])):%Y-%m-%d %H:%M}"


def _element_names(rows: Sequence[RowLabel], participants: Collection[str]) -> str:
    """Return the configured elements some constraint rows belong to, in the order they first appear."""
    return ", ".join(dict.fromkeys(participant_name(row.element, participants) for row in rows))


def _minutes_into_plan(rows: Sequence[RowLabel], forecast_timestamps: Sequence[float]) -> str:
    """Return the whole minutes from the start of the plan to the first period any of the rows applies in.

    A person can find that point in the plan without reading timestamps.
    """
    periods = [row.period for row in rows if row.period is not None]
    first = forecast_timestamps[min(periods)] if periods else forecast_timestamps[0]
    return str(round((first - forecast_timestamps[0]) / 60))


__all__ = [
    "STATUS_OPTIONS",
    "CoordinatorData",
    "CoordinatorOutput",
    "ForecastPoint",
    "HaeoDataUpdateCoordinator",
    "OptimizationContext",
    "build_coordinator_output",
    "build_optimization_context",
    "forecast_datetimes",
]
