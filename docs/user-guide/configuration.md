# Configuration

This guide explains how to configure your first HAEO energy network using the Home Assistant UI.

For more details on Home Assistant integration setup, see the [Home Assistant integration setup guide](https://www.home-assistant.io/getting-started/integration/).

## Overview

HAEO configuration happens entirely through Home Assistant's UI. You'll:

1. Create a **Hub** (the main integration entry coordinating optimization)
2. Add **Element Entries** (batteries, grids, solar, loads)
3. Add **Connection Entries** (defining how energy flows between elements)

## Creating your first hub

### Add the integration

1. Navigate to **Settings** → **Devices & Services**
2. Click the **Add Integration** button (+ in bottom right)
3. Search for **HAEO** or **Home Assistant Energy Optimizer**
4. Click on it to start the configuration flow

### Configure hub settings

The hub configuration form includes these fields:

#### Name

A unique name for your energy hub (for example, "Home Energy System").

!!! tip "Multiple Hubs"

    You can create multiple separate hubs for distinct energy systems (separate buildings, testing configurations, different optimization strategies).
    Each hub manages its own set of element and connection entries independently.

#### Planning horizon

The planning horizon sets how far ahead HAEO plans and how long each period in the plan is.
A new hub starts with **Preset** or **Forecast sensor**.
Once you have added a grid or solar, the hub's settings also offer **Follow prices and solar**.

**Preset** plans 2, 3, 5, or 7 days ahead (5 days by default).
In the hub's settings, the number of days is directly in the list.
Choose a horizon that matches your forecast coverage.
Periods start at 1 minute, then grow to 5, 30, and 60 minutes further out.
Each change in period length lines up with the clock, and the horizon ends exactly the chosen number of days after it starts.

Near-term decisions benefit from high resolution because they directly influence immediate actions.
Distant periods can use coarser resolution since forecasts become less reliable further out and battery decisions today rarely depend on hour-by-hour precision three days from now.

HAEO uses [forecast cycling](forecasts-and-sensors.md#forecast-coverage-and-cycling) to extend partial forecast data across the full horizon.
A 24-hour solar forecast cycles to cover longer horizons with time-of-day alignment preserved.

**Follow prices and solar** plans exactly as far as your own data reaches, so HAEO does not plan on repeated values.
The settings list the import and export price of every grid and the forecast of every solar element, each with a small graph and the time it ends.
Check the ones to follow, and the plan stops where the first of them ends.
The dashed line shows that time, and **Plan length** says how long the plan is.

**Longest plan** is the most days the plan can be, 7 to start with.
Uncheck the box in front of it for no limit, and the plan goes as far as the checked data reaches.
A longer plan has more periods, so it takes longer to calculate.

- When new prices arrive, the plan gets longer by itself.
- Something without an end, such as a fixed price or a sensor with only a current value, cannot be checked.
- When a sensor has no data for a while, HAEO keeps using the last end it knew until that time has passed.
- With nothing checked, or nothing that has an end, the plan is as long as the longest plan.
    Without a limit the plan would go on forever, so the settings ask you to check something or set a longest plan.
- When everything you follow loses its end later and there is no limit, HAEO plans 7 days until there is an end again.

!!! tip "Check what reaches far enough"

    Day-ahead prices only reach until the end of today or tomorrow.
    Following only those gives a short plan, which gets shorter until the next prices arrive.
    Add a price forecast to the price field to plan further ahead.

If you later change a price or forecast that the horizon follows, its field warns you before you save.
When the new value has no end, HAEO also raises a repair issue that names it, until it has an end again or you choose another horizon.

**Forecast sensor** takes the horizon from a sensor whose `forecast` attribute lists the period boundaries.
Use it when you want a period layout the presets do not offer, or to plan two hubs on the same horizon.
The attribute is a list of points, and the `time` of each point is a period boundary, so a forecast with 25 points describes 24 periods.
Any other keys in a point, such as `value`, are ignored.
Another hub's [forecast horizon sensor](optimization.md#forecast-horizon) publishes exactly this format.
The horizon updates whenever the sensor's forecast times change.

The setup and options forms reject a sensor that does not report at least two increasing times.
They also reject the hub's own sensors, because those are calculated on its horizon.
If the sensor is not available when Home Assistant starts, HAEO retries setting up the hub until it is.
If the sensor later stops reporting a usable forecast, HAEO keeps planning with the last horizon it read and logs a warning.

For example, this [template sensor](https://www.home-assistant.io/integrations/template/) describes 48 hours of 15-minute periods, starting at the current quarter hour:

```yaml
template:
  - sensor:
      - name: Planning horizon
        state: '48'
        attributes:
          forecast: >-
            {% set start = now().replace(second=0, microsecond=0) %}
            {% set start = start - timedelta(minutes=start.minute % 15) %}
            {% set ns = namespace(points=[]) %}
            {% for i in range(4 * 48 + 1) %}
            {% set time = (start + timedelta(minutes=15 * i)).isoformat() %}
            {% set ns.points = ns.points + [{"time": time}] %}
            {% endfor %}
            {{ ns.points }}
```

The template renders again every minute, but the forecast only changes at each quarter hour, so the horizon moves forward every 15 minutes.

!!! note "Upgrading from custom tiers"

    Earlier versions offered a **Custom** horizon with up to four tiers of interval counts and durations.
    Custom tiers are no longer available.
    When you upgrade, a hub that used custom tiers switches to the 5-day preset, and a hub on a preset keeps it.
    A hub that switched raises a repair issue titled "*hub name* now plans 5 days ahead" so the change does not go unnoticed; ignore it once you have read it.
    To recreate a custom layout, build a sensor that lists your period boundaries and choose it as a **Forecast sensor**.

#### Expose raw model elements

**Expose raw model elements** is a hub-level setting that shows low-level model building blocks you connect manually.

**When enabled**, additional element types become available that provide direct access to model layer components.
These raw model elements require manual connection configuration and are intended for deliberately building the optimization model yourself.

**When disabled** (default), only standard elements are available.
Standard elements provide automatic connections and optimized behavior suitable for most use cases.

Most users should leave this setting off.
Turn it on only if you are deliberately building the optimization model yourself.

Each element that needs this setting says so in a **Raw model element** note at the top of its page in the [elements overview](elements/index.md).

Click **Submit** to create your hub.

## Adding elements

After creating your hub, add elements to represent your devices through the Home Assistant UI.

1. Navigate to **Settings** → **Devices & Services**
2. Find your **HAEO** integration
3. Click on the integration card to open the hub details page
4. Click the button for the element type you want to add (**Battery**, **Grid**, **Solar**, **Load**, **EV**, ...) at the top of the page
5. Complete the configuration
6. Click **Submit** to create the element

**Editing existing elements**: Click the :material-cog: **cog icon** next to each element entry to modify its configuration.

### Element configuration

Most elements are configured in a single step where you enter:

1. **Element name**: A unique, descriptive name for the element
2. **Connection target**: Which element this connects to (for elements that require connections).
    Each element it can connect to is shown as a bus with the elements already on it.
    An inverter is marked as a DC bus, for the batteries and solar panels behind it, and the Switchboard as the home's AC bus.
    In advanced mode, junctions and nodes you create yourself show their own icon instead, as HAEO can't tell whether they are AC or DC.
    HAEO picks a DC bus for a battery or solar panels and an AC bus for other elements, preferring a bus of unknown kind to one of the other kind, and you can change it by clicking another bus.
3. **Input fields**: The value for each field, as described below

#### Input fields

Each input field takes a fixed value, one or more entities, values built from sensors, or nothing.
Type into the field and pick from the list below it:

- **Fixed value**: Type a number, and the list's first row offers it with the field's unit.
    Pick it, or press Enter, and it becomes a **Fixed value** chip showing the value on a tinted background.
    An on/off field offers **On** and **Off** instead.
    Click a fixed value's chip to change it.
- **Entities**: Type part of an entity's name to narrow the list, then pick one to add it as a chip; the list offers only entities you haven't added.
    The list offers only entities whose unit fits the field.
    **Add all** at the top of the list adds every entity it shows, so type a search to narrow the list first.
    That suits forecast integrations that create one sensor per day or per array, such as Forecast.Solar or Solcast.
    Each entity starts with what the field reads from it: a forecast shows a small line of its values from now, and a sensor whose current value is used shows that value, rounded to fit.
    A forecast field takes both kinds, such as a consumption forecast and the live consumption sensor.
    Each entity becomes a chip with the same readout, and HAEO [combines them](forecasts-and-sensors.md#multiple-sensors).
    Below the chips of a forecast field, a small plot shows what they combine to over the planning horizon, as HAEO will read them: the value for now on the left, then the combined forecast, with a line at each midnight.
- **Build from sensors**: The button at the right end of an empty import price, export price, or solar forecast.
    It takes the values from any sensor's attribute, calculated and combined as you say.
    See [build from sensors](build-from-sensors.md).
- **Nothing**: Remove a field's chips with **×**, or Backspace in the empty field, for an optional field you don't need, such as an export limit.
    HAEO leaves that field out of the optimization.

!!! tip "Fixed values are adjustable"

    Every field you set creates an input entity in Home Assistant.
    A field set to a fixed value can be adjusted from its input entity at runtime without reconfiguring the element.
    A field left not set creates no input entity.

See [Forecasts and sensors](forecasts-and-sensors.md#fixed-values-vs-sensors) for when to use a fixed value, a helper, or a forecast sensor.

!!! note "Network entry"

    A network entry appears automatically when you set up your hub.
    It provides optimization sensors for the overall system and does not require manual configuration.

### Available element types

HAEO provides element types for modeling different aspects of energy systems:
energy storage, power generation, consumption, grid connections, and network topology.

Most elements create automatic connections to simplify configuration.
Some raw model elements provide direct access to model layer components and require manual connection setup.

See the [elements overview](elements/index.md) for detailed configuration guides for each element type.

## Defining connections

Connections define how energy flows between elements.
Add them from the same hub page as elements by selecting **Connection** from the element type list.

### Example network topology

```mermaid
graph LR
    Source1[Source] <--> Net[Main Node]
    Net <--> Storage[Storage]
    Source2[Source] --> Net
    Net --> Sink[Sink]
```

This network requires connections between elements and the central node.
Most elements create these connections automatically.
You only need explicit Connection elements when you need custom power flow paths, efficiency losses, or transmission costs.

See the [Connections guide](elements/connection.md) for detailed information and examples.

## Viewing configuration

### Integration page

On the HAEO integration page, you'll see:

- **Network device**: Represents your entire energy system
- **Network sensors**: Optimization status, cost, duration
- **Element sensors**: Power, energy, SOC for each configured element

Each sensor includes forecast attributes with future timestamped values.
See the [Understanding Results guide](optimization.md) for details on interpreting sensor values.

## Modifying configuration

### Editing elements and connections

Use the **Configure** button on each entry in **Settings** → **Devices & Services** to edit parameters.
Changes trigger a new optimization.

### Removing elements and connections

Use the three-dot menu on each entry to delete it.
Deleting an element also deletes the prices set on its own form.
Everything else that names it stays as it is, including connections, buffers, and policy rules you wrote yourself.
This means you can delete an element and add it again under the same name, and everything that named it works as before; only its own prices need setting again.

!!! warning "Elements that name a deleted element"

    While any element names an element that no longer exists, HAEO cannot plan.
    A repair issue titled "Elements refer to elements that do not exist" lists each element and the names it is missing.
    Add the missing element again with the same name, or reconfigure or delete each element that names it.
    See [elements refer to elements that do not exist](troubleshooting.md#elements-refer-to-elements-that-do-not-exist).

Renaming an element renames it everywhere it is named.

### Editing hub settings

Click **Configure** on the hub entry to modify the planning horizon or advanced settings.
Changes trigger immediate re-optimization with the new parameters.

**Sensor gap tolerance**, in the advanced settings, is how long HAEO plans with a sensor's last reading silently when the sensor stops reporting, such as while its integration reloads or a cloud service is briefly down.
HAEO keeps planning with that last reading for as long as the sensor is out, so one flaky device does not stop the whole plan.
Once the tolerance passes, the optimization status reads **Degraded** and a repair issue names the sensor, until it reports again.
It is 60 seconds by default, which covers a short dropout without a warning; set it to 0 to be told about every gap at once.
After a restart, a sensor that has not reported yet is planned on with its last reading in the recorder, and the tolerance counts from when the sensor last reported it, so a long restart is reported as degraded at once.
Repair issues for those sensors wait one tolerance after HAEO starts, so integrations that are still starting have time to report before HAEO raises one; a sensor still out after that gets its repair issue.
A sensor with no last reading in the recorder either, because it is new, excluded from the recorder, or its history was purged, still makes its input unavailable, and HAEO stops planning until it reports.
Calendars and energy meters read over a window are not held: when HAEO cannot read a calendar's upcoming events, or a meter stops reporting, the input becomes unavailable at once rather than plan on events or totals that may be out of date.
See [an input has no reading](troubleshooting.md#an-input-has-no-reading) for what happens and how to tell.

**Relax impossible plans**, in the advanced settings, keeps planning when your forecasts ask for more than your system can do.
It is off by default, so an impossible plan fails and a repair issue names the constraints that conflict.
See [no plan meets every constraint](troubleshooting.md#no-plan-meets-every-constraint) for what each setting does.

## Best practices

### Start simple

Begin with a minimal configuration to verify optimization works, then add complexity gradually.

**Recommended first configuration**:

- One grid connection element with import/export pricing
- One energy storage element with current state tracking
- One consumption element (constant or forecast-based)
- Connections linking these elements through a central node

This simple network is enough to test optimization behavior before adding generation sources, additional loads, or complex connection patterns.

### Use meaningful names

Choose descriptive element names using friendly, readable format:

- ✅ "Main Battery", "Grid Import", "Rooftop Solar"
- ❌ "Battery1", "Thing", "Device"

### Monitor performance

Watch optimization duration in the sensor.
If it takes too long, choose a shorter preset or a forecast sensor with fewer periods.
See [performance considerations](optimization.md#performance-considerations) for more details.

## Next steps

Use these resources to expand your configuration and understand the results.

<div class="grid cards" markdown>

- :material-cog-transfer-outline:{ .lg .middle } __Configure individual elements__

    Set up elements for your energy system with detailed guidance.

    [:material-arrow-right: Element guides](elements/index.md)

- :material-view-dashboard-outline:{ .lg .middle } __Understand optimization outputs__

    Interpret HAEO sensor data and forecast attributes.

    [:material-arrow-right: Optimization overview](optimization.md)

- :material-play-circle-outline:{ .lg .middle } __Review a complete example__

    Follow a full walkthrough that combines all configuration steps.

    [:material-arrow-right: Sigenergy walkthrough](../walkthroughs/sigenergy-system.md)

</div>
