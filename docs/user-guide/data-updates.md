# How data updates work

This guide explains how HAEO keeps its recommendations current.
Use it to understand where the data comes from, what prompts an optimization, and how to give the system a gentle nudge when needed.

## How HAEO receives data

HAEO uses an intermediate input entity layer to receive data from external sensors.
Each configuration field you set, whether to a fixed value or to sensors, creates a corresponding input entity (Number or Switch) in Home Assistant.
These input entities load values from external sensors you select, transform them as needed, and make them available with a `forecast` attribute containing time-series data.

Input entities operate in one of two modes:

- **Editable**: Fixed value you configure directly (e.g., battery capacity)
- **Driven**: Value loaded from an external sensor or forecast (e.g., electricity prices)

You can find input entities in Home Assistant's entity list with the `config` entity category.
Their entity IDs combine the element's name with the field's display name, so the capacity of a battery named "Battery" is `number.battery_capacity`.

## What triggers an optimization

HAEO runs a new optimization when either of the following happens:

- An input entity's state changes (new data arrives from a tracked sensor).
- The optimization horizon advances past a period boundary.

The system is event-driven with guaranteed updates when the horizon advances (for example, every minute with a preset horizon, or whenever a horizon sensor changes).
When sensor data changes between boundaries, the corresponding input entity updates, which triggers a new optimization.

To avoid running multiple optimizations in quick succession, HAEO uses internal debouncing.
Related updates that arrive close together are grouped, and optimization runs after activity settles.

## Manual refresh options

Sometimes you want the latest recommendation right away.
Run the [`haeo.optimize` action](actions.md#run-an-optimization) to start a new optimization immediately.
It skips the waiting period and runs even when the **Auto optimize** switch is off.

## Troubleshooting stale data

If the values stop moving, first check your input entities:

1. Navigate to Developer Tools → States
2. Search for `number.` or `switch.` prefixed with your element names to find input entities
3. Verify each input entity shows a valid state and has a `forecast` attribute with time-series data

If input entities show valid data but sensors still seem stale:

- Confirm the upstream source sensors are still reporting
- Check that HAEO is loaded without issues in the Integrations screen
- A quick manual refresh tests whether the optimizer can run with available data

Persistent problems usually point to missing inputs or external services that need attention.

Monitor your system occasionally to ensure updates finish comfortably within the time windows that matter for your automations.
Long optimization runs usually mean the problem has become quite large, so start by simplifying inputs before you shorten the [planning horizon](configuration.md#planning-horizon).

## Debugging updates

### Enable debug logging

To see detailed update information:

```yaml
# configuration.yaml
logger:
  default: info
  logs:
    custom_components.haeo: debug
```

**Logged information:**

- Update trigger sources
- Data collection timing
- Optimization solve time
- Result processing steps
- Error details and stack traces

### See what the plan does and why

Each time an element starts or stops a flow in the plan, such as the battery going from idle to charging, HAEO adds two entries to the **Logbook**, in the language of your Home Assistant server: a **Plan** entry with what the plan has each element do, and a **Reason** entry with why.
After Home Assistant starts, the first plan always adds them.
HAEO updates its sensors with the plan first, so the entries follow a moment later, and a plan that is replaced before then gets none.
The entries belong to the optimization status sensor, so filtering the Logbook by HAEO, its network device, or that sensor shows them.
Their details show what started the optimization: the latest change to an input, a new period of the horizon, or the optimize action.
HAEO plans and does not control anything itself, so what your system really does can differ from the entries.
For example, a battery that charges from the grid before the price rises:

```text
Plan [16:00-18:00] Battery: idle → charging 46.2 kW (23% → 79%), [18:00-21:00] discharging | Grid: importing 47.2 kW | Load: 1.0 kW
Reason [16:00-18:00] Grid → Battery: price 0.192 $/kWh | Battery → Load: +0.004 $/kWh | Solar → Battery: [22:00-Wed 04:00] charging 80.6 kWh, forecast 97.0 kWh | Battery: value 0.192 $/kWh, [21:00-22:00] 0.054 $/kWh, limit 46.2 kW | Grid → Load: price 0.190 $/kWh
```

The plan charges the battery because a kWh delivered into it costs 0.192, no more than it is worth there.
The grid serves the load, because energy from the battery would cost 0.004 more.
From 21:00 a stored kWh is worth much less, as solar charges the battery soon after.

#### How to read an entry

Every entry has the same form: a word, the time it covers, and then each element or flow with its details.
Numbers and times follow the number and time format in the profile of the Home Assistant owner, for every user, as an entry is written once.
The log always shows a decimal point and 24 hours.

| Sign           | Meaning                                                                              |
| -------------- | ------------------------------------------------------------------------------------ |
| `[ ]`          | A time: first the one the entry covers, later ones for what applies then.            |
| `[Mon 00:00+]` | From then on, for as long as the plan reaches or beyond it.                          |
| `\|`           | The next element or flow.                                                            |
| `→`            | From one to the other: from grid to battery, from 23% to 79%, from idle to charging. |
| `( )`          | What belongs together, such as `(23% → 79%)` or `(Solar + Battery)`.                 |
| `~`            | The lowest to the highest in that time.                                              |
| `+0.004`       | How much more an option costs that the plan does not use.                            |

#### What the plan does

The entry covers the time from now until an element starts or stops a flow.

- The power is the one planned now, and the state of charge is the one at the start and the end of that time.
- An arrow before the power shows what the last reported plan had the element do, not what it was really doing.
- A battery or vehicle whose power at least doubles in that time shows its highest power and when that is, such as `discharging 0.4 kW (100% → 38%), [17:00-18:00] 19.2 kW`.
- A battery that does not discharge now shows when it next does.
- A vehicle on a trip from its trip calendar is **away**.
    The plan takes the energy of the whole trip when it leaves, so its state of charge drops then.
- Elements of one type that only produce, following a forecast, show as one under the type's name with their power added together, such as two solar arrays as **Solar**.

#### Why it does it

The reasons follow the order of the plan: first all about its first element, then all about the next.
A flow between two elements shows at the one the plan names first, and reasons about an element the plan does not show come last.
A buffer or a policy rule comes before the other reasons about that element.

- **price**: what a kWh costs where the arrow points, with all losses and [policy prices](../walkthroughs/power-policies.md) on the way.
    Energy from a battery starts at what it is worth there.
    Solar is free, so it has no price.
- **value**: what a kWh brings in.
    For a battery, it is what a kWh kept in it is worth, followed by the time that next changes.
    When it holds until the plan ends, the [salvage value](elements/battery.md#salvage-value) follows.
    For energy sold to the grid, it is what the grid pays, less policy prices.
- **+** in front of a price: what an option the plan does not use costs more.
    For a load, that is compared with the energy it does use.
    For an idle battery, `Grid → Battery` compares charging with what the energy is worth.
    A minus means the option would cost less, but a limit keeps the plan from using more of it.
- **limit**: a limit that holds now, at the element that has it: `Battery: limit 19.2 kW` for its power, and `Battery: limit 5%` for its state of charge.
- **more** and **less**: what a [buffer](elements/buffer.md) changes, such as `Backup Reserve: charging 3.6 kWh more, [Wed 06:00] limit 41%`.
    It is how much more or less its batteries charge or discharge in the entry's time than without the buffer.
    The limit is the state of charge they should stay above for a reserve, or below for headroom, and the time is when they reach it, if that is later.
    A buffer shows only when its batteries would do something else without it, and with only its limit when they charge the same amount at other times.
    For a [policy rule](../walkthroughs/power-policies.md), it is how much more or less the rule's **To** elements take, or its **From** elements give when **To** is any element, such as `Battery discharge cost: discharging 2.4 kWh less, price 0.020 €/kWh`.
    Only the rule that changes the plan's cost most shows, and with only its price when it changes something else, such as what another element does.
    A rule that has no price in the entry's time shows when it next has one.
- **charging** and **forecast**: when solar next charges the battery, how much it charges, and all the solar expected in that time.
    Without policies, only the forecast shows when other energy charges the battery too.
    A wrong solar forecast is a common cause of a plan that looks odd, so compare it with what you expect.
- **unused**: solar the plan has no use for.
    The flows from solar then show how much they use, such as `Solar → Load: 4.2 kWh | Solar: unused 77.2 kWh`.
- **shortfall**: what an element gets less than it needs.

Without policies, HAEO does not track where energy comes from.
Elements whose energy reaches the same place at the same time then show together, such as `(Solar + Battery) → Load`, at the price of the one that is not free.

#### When the plan changes early

An entry's time ends where that plan expects the next change.
When a new plan decides differently before then, its entry is a **Revision** instead of a **Plan**, with what was planned after each value that differs:

```text
Revision [18:00-21:00] Battery: idle → discharging 1.2 kW (62% → 45%), planned 65% | Grid: importing → idle | Load: 1.2 kW, planned 0.8 kW
```

- **What it compares**: every input of every element, such as forecasts, prices, limits, and switches, and the state of charge with the one planned for now.
    An input the plan does not show has its name, such as `Import price 0.423 €/kWh, planned 0.223 €/kWh`.
- **Now first**: when nothing differs now, it shows each input that differs later, at the time it differs most.
- **Only what you would see**: a difference too small to change the shown number, such as 0.43 and 0.44 kW, does not count.
    When nothing visible differs, nothing shows as planned; two options can cost so nearly the same that the plan tips either way.
- **No cause**: it says what differs, not which difference changed the plan.
- **What HAEO can see**: it compares what its inputs say.
    A load that the load input does not follow, such as an appliance it does not measure, shows only as a lower state of charge.
- Amounts that the plan starts from, such as a charge level input or a meter reading, and calendar events placed at a period boundary are not compared.

After Home Assistant starts or HAEO reloads, there is no earlier plan to compare with, so the first entry is a Plan.

#### In the log and in automations

To get the lines for every optimization, enable debug logging for the plan only:

```yaml
# configuration.yaml
logger:
  logs:
    custom_components.haeo.plan: debug
```

Automations can react to the `haeo_plan_changed` event.
Its data holds the rendered `message`, the `entity_id` of the optimization status sensor, the `device_id` of the network device, and the same explanation as typed fields.
Its `revises` field holds what differs from the plan it revises, and is empty for a plan that revises none.
The reasons fire the `haeo_plan_reasons` event just before it, with the same `entity_id` and `device_id`, their rendered `message`, and the range, unit and reasons as typed fields.

### Check coordinator status

Use developer tools to inspect the system state:

1. Navigate to Developer Tools → States
2. Find input entities (Number and Switch entities for your configured elements) and check their states and `forecast` attributes
3. Find output sensors and check their states and attributes
4. Check the optimization status sensor's `error` attribute for the cause of a failed optimization

### Monitor with automations

Create automations to alert on persistent optimization failures:

```yaml
automation:
  - alias: HAEO persistent failure alert
    trigger:
      - platform: state
        entity_id: sensor.optimizer_status
        to: failed
        for:
          minutes: 15
    action:
      - service: notify.persistent_notification
        data:
          title: HAEO optimization failing
          message: >
            HAEO has failed to optimize for 15 minutes.
            Check configuration and logs.
```

## Using updated sensors in automations

HAEO sensors update automatically when new optimizations complete.
Automations can trigger on state changes to respond to updated recommendations.

[Automating your hardware](automations.md) explains how to turn each new plan into control of your inverter, with:

- Rules for choosing your inverter's mode from the plan
- Price guards for negative prices
- A manual override and a safe fallback when no plan is available

## Frequently asked questions

### Why do sensors sometimes show "unavailable"?

Sensors become unavailable when:

- Optimization fails to find a solution
- Required data sources are offline
- Configuration errors prevent optimization
- Integration is initializing

Check the system logs for optimization error messages.

### How can I speed up updates?

HAEO is event-driven, so optimizations run immediately when input data changes.
To improve responsiveness:

- Ensure your source sensors update frequently (check their polling intervals)
- Choose a shorter [planning horizon](configuration.md#planning-horizon) preset, or a forecast sensor with fewer periods, for faster solving
- Simplify network topology when possible
- Run the [`haeo.optimize` action](actions.md#run-an-optimization) when you need immediate feedback

### How do I inspect input entity data?

Input entities are visible in Home Assistant's entity list with the `config` entity category.
Each input entity has a `forecast` attribute containing the time-series data used for optimization.

To inspect input data:

1. Navigate to Developer Tools → States
2. Search for your element names (e.g., `number.battery_` or `switch.solar_`)
3. Expand the `forecast` attribute to see the time-series data

See [How HAEO receives data](#how-haeo-receives-data) above for the two modes input entities work in.

### Do I need to restart Home Assistant after configuration changes?

No. Configuration changes through the UI take effect immediately:

- Element settings updates trigger optimization refresh
- New connections rebuild network and re-optimize
- Sensor changes detected automatically

Only changes to integration code (development) require restart.

## Next steps

Focus on these areas to keep data updates reliable and useful.

<div class="grid cards" markdown>

- :material-tune:{ .lg .middle } __Tune configuration settings__

    Adjust horizon, period, and solver options to balance accuracy and speed.

    [:material-arrow-right: Configuration options](configuration.md)

- :material-chart-line:{ .lg .middle } __Monitor optimization performance__

    Track solve duration and update frequency to spot bottlenecks.

    [:material-arrow-right: Performance tips](optimization.md#performance-considerations)

- :material-robot-outline:{ .lg .middle } __Automate responses to new data__

    Trigger actions when HAEO publishes fresh recommendations.

    [:material-arrow-right: Automating your hardware](automations.md)

- :material-help-circle-outline:{ .lg .middle } __Resolve persistent issues__

    Work through common problems when data updates fall behind.

    [:material-arrow-right: Troubleshooting tips](troubleshooting.md)

</div>
