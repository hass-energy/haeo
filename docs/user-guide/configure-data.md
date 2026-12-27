# Configure data

A price or solar forecast field can take its values from any sensor that lists them in an attribute, also when HAEO does not recognize the sensor's format.
You say which attribute holds the list and how to read the time and the value of one item, right in the field.
You need no template sensor in between.

It works in the fields for the grid's import and export price and the solar forecast.

## When to use it

If HAEO [already reads your sensor](forecasts-and-sensors.md#supported-forecast-formats) and you want its values as they are, choose the sensor in the field.
Choose **Configure data** when you want to:

- read a sensor in a format HAEO does not recognize
- calculate with the values, such as adding a fee and VAT to a market price
- read another value from the same list, such as a cautious solar estimate
- combine sensors by your own rule, such as known prices first and predicted prices after them

## Add a source

1. Click **Configure data** at the right end of an empty price or solar forecast field.
    A field that already has values does not show the button; remove them first.
2. Choose the **Sensor**.
    Any sensor will do, whatever its unit.
    HAEO's own sensors are left out, because they are calculated from your fields.
3. Check the other boxes, described below.
    HAEO [fills in what it finds](#what-haeo-fills-in), and you choose the rest.
    Most sensors need no template: you pick the names of the time and the value from a list.
    The boxes that say how to read the values are under **Values**, which you can close once they are filled in.
    When you open a source again they are closed, with a line that says what you chose.
4. Read the result at the bottom of the dialog: how many values HAEO reads and their steps, and the graph with their times and range.
    An error is shown there too, and **Add** stays disabled until it is fixed.
5. Click **Add**, and add more sources with **Add source** if you want to [combine them](#combine-sources).

The boxes are:

- **Attribute**: The attribute that holds the list.
    Attributes with only numbers are left out, because they do not say when each number counts.
    Choose more than one to join lists, such as one for today and one for tomorrow.
    A list can be empty now, such as tomorrow's prices before they are published.
    Choose it anyway: its values join as soon as the sensor has them.
- **Time**: When an item starts.
- **End (optional)**: When an item ends.
    When it is empty, an item lasts until the next one starts, and the last item lasts as long as the one before it.
- **Value**: The number.
- **Unit**: The unit of that number.
    `kWh per period` is for a list that gives the energy of each period; HAEO turns it into power using the length of the period.
- **Interpolation**: What the value is between two times.
    `previous` keeps the value until the next time, which suits prices.
    `linear` goes in a straight line to the next value, which suits a list of power at moments in time.

A price field also has a **Source type**, which says whether the [prices are published](#published-and-estimated-prices).

For **Time**, **End (optional)**, and **Value** you pick one of the names each item of the list has.
Next to each name is what the first item has there, such as `start (2026-12-23T00:00:00+01:00)`.
While the lists you chose are empty, the names come from another list of the sensor.
When the attribute is a table of values by time instead of a list, the names are `time` and `value`.

### What HAEO fills in

HAEO knows no sensor by name.
It offers the sensors whose unit fits and that have a list with times.
A sensor without a unit is offered for its list alone, and one that has no data now for its unit alone.

When you choose a sensor, it looks for a list whose items have a time, and for the value that matches the sensor's own state.
For a price that is the price now, or the first price when the list starts later.
For solar it is the energy of the whole list.

A message under the sensor says how that went:

- **Green**: Everything is prefilled.
    Check the values and the graph before you save.
- **Orange**: The value is left to you, because none matches the state or more than one does.
    When HAEO cannot find the times either, every box is left to you.
    When the sensor has no data now, try again when it does.
- **Red**: The sensor has no list, so it cannot be used here.

HAEO chooses one list.
When that list has "today" in its name, the one with the same name for "tomorrow" is chosen too, also while it is still empty.
A warning says so when it is not chosen, because tomorrow's values would then be missing.
When the sensor has other lists with the same names at other times, a line under **Attribute** says so, and you choose whether to add them.

The same happens when you choose another sensor for a source you already have.
When your settings also read the new sensor, they stay as they are.
Otherwise the boxes are filled in again, and a calculation with one value is kept, with the new sensor's name in it.
For a price you mark the **Source type** again.

## Calculate with a template

To calculate with a value, such as adding a fee, click the `{ }` button next to the box.
The template starts as the name you had picked.
Below it you see the first item as `value`, and under **Result** what the sensor has and what your template makes of it, or why it fails.
The same button, now with a list icon, goes back to picking a value.
While the dialog is open it remembers your template, so you can switch back and forth.
Only the one you see is saved.

It is a [Home Assistant template](https://www.home-assistant.io/docs/configuration/templating/), in which `value` is one item of the list.
Entity names are completed while you type them.

Your own helpers and template sensors work in two ways:

- A template helper or template sensor that gives one number, such as the costs per kWh, goes in the template: `{{ value.value + states('sensor.my_costs') | float }}`.
    It cannot see the items of the list, so the calculation for each item stays in this template.
- A template sensor that has a complete list in an attribute is a **Sensor** you choose like any other, and you pick its names.

HAEO reads the values again when the sensor changes, and when an entity in a template changes.

## Combine sources

One source is the **Base**.
For every other source you choose what happens with it, as its **Source role**:

- **Base**: Counts wherever it has a value.
- **Append**: Added at the end, so only used after the base ends.
- **Fill gaps**: Used wherever the base has no value: before, in between, and after.
- **Average**: The average of the two where both have a value.

With three or more sources, HAEO applies them in the order they are listed, each to the result of the ones before it.
Sources are never added up.

Every source keeps its own steps, so prices per 15 minutes, per hour, and per day can follow each other.
Each period of the plan gets the average over the time it covers.

The field shows one line per source, with a warning when something may not be what you meant.
You can still save with a warning, but not with an error.
These warnings are common:

- Two sources overlap.
    With **Append**, the base is used there.
- Two sources have different steps, such as 15 minutes and an hour.
- **End (optional)** is empty, so the last value counts for as long as the one before it.
    That is too short when a single day price comes after hourly prices, so fill in the end there.
- No source has a value for a while.

After the last value, HAEO [repeats the values by time of day](forecasts-and-sensors.md#forecast-coverage-and-cycling), as it does for every other sensor.

## Published and estimated prices

A published price is final, such as a day-ahead price after the auction.
An estimated price can still turn out different.
In a price field, **Source type** is a timeline of the source's prices, which you mark as **Published** or **Estimated**.
It appears once the **Values** of a new source are filled in.

Most sensors have one kind of price, so there is one section to mark.
Some have both in one list, and give each price a name that says which it is, such as `market` and `forecast`.
The timeline then has a section for each kind, under the sensor's own name for it.

HAEO remembers how you marked each name rather than its dates, so the sections move by themselves when new prices arrive.
When the sensor gets a kind of price you have not marked, it counts as estimated.
When several names tell prices apart, choose the one to use in **Tell prices apart by**.

The graph shows estimated prices as a dashed line, and below it is until when the prices are published.
That time moves by itself when new prices arrive.
The price's number entity has it as the `published_until` attribute, for your dashboards and automations.

This does not change the prices or the plan.
An average of a published and an estimated price counts as estimated.
When a list has both but does not say which is which, choose **Estimated**.

## Samples

These are the settings for sensors they were tried with.
Pick the name given for a box.
Where a sample gives a template instead, click the `{ }` button and copy it.
Names can change when an integration is updated, so compare them with the ones you can pick.

### Solar

Solar forecasts often have a sensor for each day.
Add today's sensor as the **Base** and each following day with **Append**, all with the same settings.

#### Solcast

For [Solcast Solar](https://github.com/BJReplay/ha-solcast-solar).
Each value is the average over half an hour, so the template places it in the middle of that half hour.

- **Attribute**: `detailedForecast`
- **Time**: `{{ value.period_start | as_datetime + timedelta(minutes=15) }}`
- **Value**: `pv_estimate`
- **Unit**: `kW`
- **Interpolation**: `linear`

Solcast also gives a low and a high estimate.
Pick `pv_estimate10` as the **Value** for a cautious plan, or `pv_estimate90` for an optimistic one.
To choose something in between with a number helper from 0 to 100, use this template as the **Value**:

```jinja
{% set caution = states('input_number.solar_caution') | float / 100 %}
{{ value.pv_estimate10 * caution + value.pv_estimate * (1 - caution) }}
```

#### Open-Meteo Solar Forecast

For [Open-Meteo Solar Forecast](https://github.com/rany2/ha-open-meteo-solar-forecast).
Its times are 15 minutes early, which the template corrects.

- **Attribute**: `watts`
- **Time**: `{{ value.time | as_datetime + timedelta(minutes=15) }}`
- **Value**: `value`
- **Unit**: `W`
- **Interpolation**: `linear`

#### PV Strings

One sensor has all days, so it needs no second source.
Each roof has its own sensor; add a solar element for each roof, because sources are not added up.

- **Attribute**: `forecast`
- **Time**: `datetime`
- **Value**: `potential_kwh`
- **Unit**: `kWh per period`
- **Interpolation**: `previous`

### Prices

These samples are in euros; choose the unit your sensor uses.

#### Nord Pool

For the [Nordpool](https://github.com/custom-components/nordpool) custom integration.
Tomorrow's list may still be empty, and joins as soon as it is filled.

- **Attribute**: `raw_today`, `raw_tomorrow`
- **Time**: `start`
- **End (optional)**: `end`
- **Value**: `value`
- **Unit**: `€/kWh`
- **Interpolation**: `previous`
- **Source type**: `Published`

The [Nord Pool integration that comes with Home Assistant](https://www.home-assistant.io/integrations/nordpool/) has no sensor with a list of prices.
Its prices come from an action, so it needs a [template sensor](forecasts-and-sensors.md#creating-custom-forecast-sensors) that calls the action.

#### Spot Forecast

One list has the known market prices followed by predicted ones.

- **Attribute**: `prices`
- **Time**: `time`
- **Value**: `price`
- **Unit**: `€/kWh`
- **Interpolation**: `previous`
- **Source type**: `market` as `Published`, `forecast` as `Estimated`

#### Open Spot Forecast

This list has only predicted prices, starting after the known ones.
Add a source with the known prices as the **Base**, and this one with **Append**.

- **Attribute**: `predictions`
- **Time**: `start`
- **End (optional)**: `end`
- **Value**: `price`
- **Unit**: `€/kWh`
- **Interpolation**: `previous`
- **Source type**: `Estimated`

#### Add a fee and VAT

A market price leaves out what your supplier and the government add.
Calculate the price you pay in the **Value** template, with the fee in a number helper so you can change it without opening HAEO:

```jinja
{{ (value.price + states('input_number.my_fee') | float) * 1.21 }}
```

When you combine a source that has these costs with one that does not, HAEO warns that the two differ where both have a value.

## Next steps

<div class="grid cards" markdown>

- :material-chart-line:{ .lg .middle } **Forecasts and sensors**

    ---

    How HAEO reads sensors and fits their values to the plan.

    [:material-arrow-right: Forecasts and sensors](forecasts-and-sensors.md)

- :material-cog:{ .lg .middle } **Configuration**

    ---

    Set up your hub, its planning horizon, and your elements.

    [:material-arrow-right: Configuration](configuration.md)

- :material-tools:{ .lg .middle } **Troubleshooting**

    ---

    What to do when an input has no reading.

    [:material-arrow-right: Troubleshooting](troubleshooting.md)

</div>
