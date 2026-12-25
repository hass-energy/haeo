# Horizon manager

The HorizonManager provides synchronized forecast time windows for all input entities in HAEO.

## Purpose

HAEO's optimization operates over a forecast horizon divided into time intervals (periods).
The HorizonManager ensures all input entities work with consistent timestamps by:

- Computing forecast period boundaries from a horizon preset, or reading them from a forecast sensor
- Updating the horizon at period boundaries (preset) or when the sensor changes (forecast sensor)
- Notifying subscribers when the horizon advances

This coordination prevents race conditions where different inputs might use different time windows.

## Architecture

The HorizonManager is a pure Python class (not a Home Assistant entity) created early in the setup process before any entity platforms load.

```mermaid
graph LR
    CE[Config Entry] --> HM[HorizonManager]
    HM --> IP[Input Platforms]
    IP --> INE[Input Entities]
    HM -.->|subscribe| INE
```

### Creation timing

The HorizonManager is created during `async_setup_entry()` before platform setup:

1. Hub entry loaded
2. **HorizonManager created** and stored in `runtime_data`
3. Input stores built, and the source and calendar loaders subscribe
4. Input platforms (Number, Switch) set up, and Switch entities subscribe to redraw their forecast
5. Coordinator subscribes, so each horizon change marks the plan stale
6. Output platforms (Sensor) set up

This ordering lets every subscriber register before the first horizon change.

## Horizon computation

The hub stores its planning horizon as either a preset value or an entity value, and the HorizonManager handles each mode differently.
The implementation is in `custom_components/haeo/horizon.py` and `custom_components/haeo/core/data/forecast_times.py`.

### Preset mode

A preset (2, 3, 5, or 7 days) produces tiers of 1-, 5-, 30-, and 60-minute periods.
`preset_periods_seconds()` computes the tier counts from the start time so each tier ends on a boundary of the next tier's duration, and the last period is trimmed so the horizon covers exactly the preset's number of days.
Tier counts therefore vary slightly with the minute of the hour the horizon starts.

The HorizonManager floors the start to the smallest period and aligns tiers to the installation wall clock (for example, 12:00, 12:01, 12:02 for 1-minute periods).
Presets use the [Home Assistant configured time zone](https://www.home-assistant.io/docs/configuration/customizing/#time-zone) for this alignment.
Installations with UTC offsets that include half-hour or quarter-hour components therefore keep coarser tiers on local clock hours rather than UTC hours.

### Following inputs

A preset with `follows` ends where the first of the listed inputs' forecasts ends, or after `longest_days` when that is earlier or none of them has an end.
`longest_days` is missing for a horizon without a limit, and the preset is only for when there is no end either.
The settings store it with the longest preset, so a version of HAEO that does not know these keys plans that preset.
Each entry names an input field by its element's subentry, section, and field, so renaming the element changes nothing.

- An input can be followed when its field hint sets `sets_horizon`.
- `HorizonInputReader` in `custom_components/haeo/horizon_inputs.py` reads the inputs as they are configured, with the templates they give for their sensors' attributes.
- `read_horizon_input()` in `custom_components/haeo/core/data/loader/horizon_inputs.py` joins the forecasts of an input as the loader does, and returns when the first of those that add up ends, or why there is no end.
- `end_periods_at()` cuts the periods off at the end and trims the last one to it.

The HorizonManager reads the ends itself rather than from the input stores, because the stores load over the horizon it sets.
It keeps the last known end of an input without data, and ignores an end that has passed.
An input that is configured without an end, or whose element is gone, raises a repair issue through `sync_horizon_inputs_issue()`.

### Entity mode

An entity horizon reads its boundaries from a sensor's `forecast` attribute, in the same format the [horizon sensor](#horizon-sensor) publishes.
`forecast_boundaries()` treats the `time` of each forecast point as a period boundary and ignores any other keys, so n + 1 points define n periods.
It raises `ValueError` when the state has no forecast of times or fewer than two increasing times.

The hub setup and options flows run the same check through `validate_horizon()` in `custom_components/haeo/flows/horizon.py`, and also reject any entity that belongs to the hub, because its sensors are calculated on its horizon.
The HorizonManager notifies subscribers only when the forecast times change, so state or attribute updates that keep the same times do not trigger an optimization.

If the sensor does not provide a usable forecast when the HorizonManager is created, its constructor raises `ConfigEntryNotReady` so Home Assistant retries the hub setup.
If the sensor later becomes unavailable or stops reporting a usable forecast, the HorizonManager keeps the previous horizon and logs a warning.

### Boundary timestamps

`HorizonManager.get_forecast_timestamps()` returns boundary timestamps as epoch seconds.

Input entities and the coordinator use these values to align data loading with the optimization time grid.

The diagnostic `HaeoHorizonEntity` in `custom_components/haeo/entities/haeo_horizon.py` exposes the same boundaries as timezone-aware `datetime` objects in its `forecast` attribute.

## Subscription pattern

The input loaders, Switch entities, the horizon sensor, and the coordinator subscribe to receive notifications when the horizon changes.
Subscribers are called in the order they subscribed, so the loaders reload the stores before the coordinator hears of the change.
The subscription returns an unsubscribe callable, which the loaders call during unload and entities register for cleanup during removal.

### Subscription lifecycle

1. **Subscribe**: A loader calls `subscribe()` when it starts, and an entity during `async_added_to_hass()`
2. **Receive updates**: Manager calls subscriber callbacks whenever the horizon updates
3. **Unsubscribe**: Cleanup function called during unload or entity removal

## Update scheduling

A preset horizon updates at the start of each smallest period:

```mermaid
sequenceDiagram
    participant Timer
    participant HM as HorizonManager
    participant IE as Input Entities

    Timer->>HM: Period boundary reached
    HM->>HM: Compute new horizon
    HM->>IE: Notify subscribers
    IE->>IE: Refresh forecast data
    HM->>Timer: Schedule next boundary
```

The manager uses Home Assistant's `async_track_point_in_time()` for timer scheduling.
It calculates the next period boundary from current time, reschedules after each boundary crossing, and cancels timers during shutdown.

A horizon that follows inputs also subscribes to the entities they read.
Changes made in one pass share one read, and subscribers hear of it only when the end moved.

An entity horizon has no timer.
Instead, the manager subscribes to the sensor with `async_track_state_change_event()`, recomputes the horizon on each state change, and notifies subscribers.
The sensor can change how many periods the horizon has, and the coordinator then rebuilds the network for the new count before its next solve.
Pausing and stopping the manager remove this listener in the same way they cancel the preset timer.

## Horizon sensor

A read-only sensor entity displays the current horizon state for debugging:

- **State**: ISO timestamp of horizon start
- **Attributes**: `forecast` (every period boundary), `period_count`, and `smallest_period_seconds`

This sensor is diagnostic only and does not participate in optimization.

## Alignment with input stores

The input loaders reload each store's forecast for the new boundaries each time the horizon changes.
Each time-series input store records the `forecast_timestamps` it was loaded for.

Before optimizing, the coordinator checks that every available time-series store's `forecast_timestamps` equal `get_forecast_timestamps()`.
The whole horizon counts, because it can change its end while its start stays the same.
Until they match, refreshes are skipped, and the `haeo.optimize` action waits; the stores request another refresh once they have loaded.
See [Update coordination](coordinator.md) for the refresh rules.

## Related documentation

<div class="grid cards" markdown>

- :material-import:{ .lg .middle } **Input entities**

    ---

    How input entities load and expose forecast data.

    [:material-arrow-right: Input entities guide](inputs.md)

- :material-sync:{ .lg .middle } **Coordinator**

    ---

    How the coordinator uses aligned input data.

    [:material-arrow-right: Coordinator guide](coordinator.md)

- :material-sitemap:{ .lg .middle } **Architecture**

    ---

    Overall system design and component interactions.

    [:material-arrow-right: Architecture guide](architecture.md)

</div>
