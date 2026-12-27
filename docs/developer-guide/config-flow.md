# Configuration flow development

Guide to HAEO's ConfigSubentry-based configuration flow implementation.

## Overview

HAEO uses Home Assistant's **ConfigSubentry architecture**, where each element is a subentry of a hub entry:

1. **Hub flow** ([`flows/hub.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/hub.py)): Creates the hub entry with its network and switchboard subentries
2. **Element flows** ([`flows/elements/`](https://github.com/hass-energy/haeo/tree/main/custom_components/haeo/flows/elements)): One `ConfigSubentryFlow` per element type, each creating and reconfiguring that type's subentries
3. **Options flow** ([`flows/options.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/options.py)): Edits the hub settings

This architecture follows Home Assistant's native [subentry pattern](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/).
Elements appear as subentries under the hub in the UI, and their devices are linked to the hub through `config_subentry_id`.

For general information on config flows, see the [Home Assistant Config Flow documentation](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/) and [Data Entry Flow](https://developers.home-assistant.io/docs/data_entry_flow_index/).

## Architecture

```mermaid
graph TD
    A[Add Integration] --> B[Hub flow]
    B --> C[Create hub entry]
    C --> D[Network subentry]
    C --> E[Switchboard junction subentry]
    F[Add element on the hub page] --> G[Element subentry flow for the chosen type]
    G --> H[Configure element]
    H --> I{On/off inputs read word states?}
    I -->|Yes| J[States step]
    I -->|No| K[Create or update subentry]
    J --> K
```

The hub offers one subentry type per element type registered in `ELEMENT_TYPES`.
`HubConfigFlow.async_get_supported_subentry_types()` hides the types whose adapter is marked `advanced` unless the hub has **Expose raw model elements** enabled.

## Hub flow

The hub flow creates the main integration entry that acts as the parent of element subentries and hosts the optimization coordinator.

### Hub entry structure

Hub entries are identified by `integration_type: "hub"` in their data.
Hub settings are stored in `data` under section keys, not in `options`.
This is the shape after the options flow has saved every setting; the hub flow itself stores only the name, horizon, debounce window, input hold, and advanced mode.

```python
{
    "integration_type": "hub",
    "common": {
        "name": "Home Energy System",
        "horizon": {"type": "preset", "value": "5_days"},
    },
    "advanced": {
        "debounce_seconds": 30,
        "input_hold_seconds": 60,
        "advanced_mode": False,
        "relax_infeasible": False,
    },
    "record_forecasts": False,
}
```

The form uses sectioned schemas (`common`, `advanced`) built in [`flows/__init__.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/__init__.py).
The planning horizon field is a `ChooseSelector` between a preset and a forecast sensor, built in [`flows/horizon.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/horizon.py).
The stored `horizon` is either a preset value as shown above or an entity value such as `{"type": "entity", "value": ["sensor.planning_horizon"]}`.
The hub and options flows both validate a forecast sensor with `validate_horizon()` before saving it.

### Key implementation points

- Hub flow uses a standard config flow pattern with a single user step
- Prevents duplicate hub names by checking existing entries
- Creates the network subentry, which holds the optimization sensors, and the switchboard junction that other elements connect to
- Stores settings in `data` sections so the options flow can update them in place

## Element flows

Each element type has its own subentry flow class in `flows/elements/<element_type>.py`.
`get_element_flow_classes()` in [`flows/__init__.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/__init__.py) maps each `ElementType` to its flow class.

### Element entry structure

Element configuration is stored in the subentry's `data`.
The name and connection sit at the top level, and the inputs are grouped into the sections the element's schema declares.
Each input holds a schema value as described in [Schema vs data mode](#schema-vs-data-mode).

```python
{
    "element_type": "grid",
    "name": "Grid",
    "connection": {"type": "connection_target", "value": "Switchboard"},
    "pricing": {
        "price_source_target": {"type": "entity", "value": ["sensor.import_price"]},
        "price_target_source": {"type": "constant", "value": 0.05},
    },
    "power_limits": {
        "max_power_source_target": {"type": "constant", "value": 15.0},
        "max_power_target_source": {"type": "constant", "value": 5.0},
    },
}
```

The subentry's `title` matches `name`, and its `subentry_type` matches `element_type`.

### Base element flow classes

Every element flow subclasses `ElementSubentryFlow` in [`flows/element_flow.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/element_flow.py) and declares its `element_type` as a class attribute.
The base class provides name validation, the participants an element can connect to, endpoint validation, and the save path.
Before saving, it asks which states mean on and off for any on/off input that reads an entity reporting words rather than booleans.

Most element types configure a form of sectioned inputs.
Their flows subclass `SectionedElementSubentryFlow` in [`flows/sectioned_flow.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/sectioned_flow.py) and declare `element_type` and a `sections` tuple of `SectionDefinition`s as class attributes.
That class builds the form, defaults, validation, and stored config from those declarations.
Fields outside the sections come from overriding its hooks: `_top_level_entries` and `_top_level_defaults` add them to the form, `_section_entries` and `_section_defaults` adjust the sections, `_validate_fields` checks them, and `_config_fields` stores them.
It also shows the pricing fields an element type surfaces from policy rules (its `SurfacedPriceHint`s) in whichever of its sections lists them, and saves them as policy rules rather than in the element's config.

An element that connects to one other element subclasses `ConnectedElementSubentryFlow` in [`flows/connected_flow.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/connected_flow.py), which implements those hooks for the `connection` field, so its flow declares only `element_type` and `sections`.

Flows whose forms do not fit that pattern subclass `ElementSubentryFlow` directly, still declare `element_type` and `sections`, and implement their own steps.

### Connection endpoint filtering

Connection elements require selecting source and target endpoints from other configured elements.
The element flow filters available elements based on connectivity level and the **Expose raw model elements** hub setting.

Each adapter in `core/adapters/elements/` declares its level in its `connectivity` attribute.
The `ConnectivityLevel` enum has three values:

- **`ALWAYS`**: Always shown in connection selectors
- **`ADVANCED`**: Only shown when **Expose raw model elements** is enabled
- **`NEVER`**: Never shown in connection selectors

An element is an endpoint only if a connection to it goes through the same constraints as any other power flow.
Plain balance points are endpoints.
An element that applies its own prices, forecasts, limits, or efficiencies on its own connection is `NEVER`, because a connection made directly to it would bypass them.

Existing configurations that already connect to a `NEVER` element are reported through the `invalid_connection_endpoints` repair issue.
`find_invalid_connection_endpoints()` in `validation.py` reads endpoints from the model connections each adapter produces, so it checks every element type the same way.

## HAEO selectors

Fields Home Assistant's own selectors cannot show well are HAEO selectors.
Home Assistant renders a selector of type `X` as the custom element `ha-selector-X`, and the integration loads HAEO's selector bundle into the frontend beside its cards, so each HAEO selector has two halves:

- **A Python selector** in a `flows/*_selector.py` module: a `Selector` subclass whose type argument is its config `TypedDict`, whose `__call__` validates a submitted value and returns it as HAEO stores it, and whose `translation_strings()` lists its labels with the placeholders it fills in.
    The flow saves the value it receives, so it converts nothing.
- **A field component** in [`frontend/haeo-forecast-card/src/selectors/`](https://github.com/hass-energy/haeo/tree/main/frontend/haeo-forecast-card/src/selectors), registered in `selectors-entry.ts` with `defineSelector("haeo_x", Field)`.
    It gets the config, the value, the field's label and state, a `t` that looks up its labels, and `onChange` to report a new value.

`uv run python -m tools.selector_types` writes `src/selectors/generated.ts` from the Python side: every selector's config and value type, the types they name, a map from each selector type to its config, and every label's key with its placeholders.
So `defineSelector` only accepts a field for the config its selector type sends, and `t` only accepts a label that exists with the placeholders it takes.
A test fails while the file is out of date.
`types.ts` adds only what Python cannot spell, such as a segment's input under the field its type names.

A list of named items, such as policy rules or connection segments, uses the helpers in `items.ts` for the editor and `core/schema/item_id.py` for the flow, described under [Connection path selector](#connection-path-selector).

## Input selector

Every input field of an element form is an `InputSelector` (selector type `haeo_input`), defined in [`flows/input_selector.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/input_selector.py).
Home Assistant renders a selector of type `X` as the custom element `ha-selector-X`, so the form shows `ha-selector-haeo_input` from HAEO's selector bundle, which the integration loads into the frontend beside its cards.
The element's source is in [`frontend/haeo-forecast-card/src/selectors/`](https://github.com/hass-energy/haeo/tree/main/frontend/haeo-forecast-card/src/selectors).

### What the field stores

The element reports each value in the form HAEO stores, so the flow saves what it receives:

| Value         | Storage format                       |
| ------------- | ------------------------------------ |
| Entities      | `{"type": "entity", "value": [...]}` |
| A fixed value | `{"type": "constant", "value": ...}` |
| Nothing       | `{"type": "none"}`                   |

Entities whose data is configured have an `attributes` key beside `value`, which holds how each sensor is read; `EntityValue` in [`core/schema/entity_value.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/core/schema/entity_value.py) defines it.

The selector config lists the kinds a field accepts, whether its fixed value is a number or on/off, the number's limits and unit (taken from the field's number entity), and the entities it offers.
A field offers the entities in its domains, or only the compatible ones that `build_inclusion_map()` lists for a field with a unit, a calendar, or a meter.
A field feeding a time series `reads_forecasts`, and shows each entity `carries_forecast()` recognizes by a preview of its values from now; a scalar field reads every entity's current value.
The previews come once for the hub, from the `haeo/entity_previews` websocket command, which every field on the page shares, rather than in each field's config.
`extract_entity_metadata()` builds them with `forecast_preview()` from the same extraction that finds each entity's unit, so the sparklines show what the loaders read.
`InputSelector.__call__` validates a submitted value, rejecting entities the field does not offer, and turns an empty entity list into none.
Whether a required field has a value is checked by the flow instead, so the error can name its section.

### How the field behaves

The element is a token input with no instructional text.
Typing filters the offered entities, and a typed number is offered as a fixed value above them, disabled when it is outside the field's range.
Every chip and choice starts with a readout of the same size, showing the value it gives: a forecast's sparkline, the current value of an entity read as its current value, or the fixed value on a tint, with values rounded to fit and their unit beneath.
The readout's accessible label carries the full value.
A forecast with nothing to preview, such as a calendar, shows a chart icon instead.
The list marks entities the same way, so forecasts and current values appear side by side.
The list offers what can still be added: picking an entity adds it as a chip, and chosen entities leave the list until their chip is removed.
An **Add all** row naming the count adds every entity the list shows, and chosen entities keep the order they were added in.
Words appear only as accessible labels, the **Fixed value** label beside a fixed value's readout, and the On and Off of an on/off field.

A field feeding one time series input carries a `preview` config: the field's output type, whether its values sit at boundaries, and whether it is clamped at zero.
With those and the chosen entities, the element calls the `haeo/input_preview` websocket command in `websocket.py`, which runs `load_fused_sensors()`, the loader's own step for time series inputs, on the hub's horizon.
The element draws the result under the chips: the value for now in a readout, then the combined forecast against time, with its range in the accessible label.

Every input opens with a value, as Home Assistant's form cannot start a required field of a selector it does not know without one.
An existing element's field opens with what it stores, and `{"type": "none"}` when it stores nothing, so saving its form unchanged changes nothing; a new element's field opens with its default.

The element's labels live in `en.json` under `selector.input.options`.
It reads them with `hass.localize` and fills their placeholders itself, and `InputSelector.translation_strings()` lists each label with those placeholders so the translation tests check them.

### Configure data

A field whose hint sets `configures_data` shows a **Configure data** button beside its search while it is empty.
`AttributeSources` replaces the field's chips with one line per source, and `SourceDialog` holds one source's settings, using Home Assistant's own selectors for the sensor, templates, and choices.
`ItemBox` offers the names of the first item for the time, end, and value, and stores the picked name as a template, so the integration only knows templates.
For a template of the user's own, it shows what Home Assistant's `render_template` command gives for the first item.
Both ask the `haeo/sources_preview` websocket command for a report on the sources, which gives the values read, the errors, and the warnings.
The dialog offers the sensors that the `haeo/source_sensors` command says an input may read.
When a sensor is chosen, it asks the `haeo/source_settings` command how to read it, and fills in what it finds.
A list for tomorrow is empty until its data arrives, so `missingTomorrow()` in [`source-settings.ts`](https://github.com/hass-energy/haeo/blob/main/frontend/haeo-forecast-card/src/selectors/source-settings.ts) tells it by its name, both to choose it with the one for today and to warn when it is not chosen.
An error disables the dialog's save button, and `ElementSubentryFlow` refuses one on submit too, except a sensor that only has no reading now.
[Attribute sources](data-loading.md#attribute-sources) describes how the values are read.

With `sets_horizon`, which the form sets for the fields the hub's planning horizon follows, the element warns when its value changes from what the form opened with.

### Horizon selector

The planning horizon in the hub's settings is a `HorizonSettingsSelector` (selector type `haeo_horizon`), defined in [`flows/horizon_selector.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/horizon_selector.py), with its field in `HorizonField.tsx`.
Its config holds the presets and every input the horizon can follow, each with its end and values for a small graph as they were when the form opened, so the element needs no commands of its own.
The form that creates a hub uses Home Assistant's own selectors instead, because HAEO's elements load once a hub exists.

### Connection selector

An element's connection field is a `ConnectionSelector` (selector type `haeo_connection`), defined in [`flows/connection_selector.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/connection_selector.py) and rendered by `ha-selector-haeo_connection` from the same bundle.
It shows each element the new one can connect to as a bus, with the elements already connected to it, and the new element on the chosen bus.
A bus is marked with its kind only when HAEO knows it: a target whose adapter's `side` says what its connection point carries, such as an inverter's DC bus, is a bus of that kind, and outside advanced mode the only element that can be the switchboard is the hub's own, the home's AC bus.
In advanced mode, junctions and nodes are the user's own and may be either, so they are shown by their element's icon.
A new element connects by default to a bus of its own `side` (DC for equipment such as a battery or solar panels, and AC otherwise), then to a bus of unknown kind, and only then to one of the other kind.

### Connection path selector

A connection element's endpoints and segments are one field, a `ConnectionPathSelector` (selector type `haeo_connection_path`) in [`flows/connection_path_selector.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/connection_path_selector.py), rendered by `ha-selector-haeo_connection_path`.
It shows the connection as a chain from the source, through each segment in the order it applies, to the target, with a **+** on each link to insert a segment and controls on each segment to move or remove it.
Its config lists the elements that can be endpoints and, for each kind of segment, the field it sets and that field's input selector config, so each segment edits its value with the same element as any other input.
The selector validates the endpoints and each segment's value, and the flow saves them as the connection's `endpoints` and ordered `segments`.

The segments are a list field: `ListFieldHints` on the schema names `segment_type` as the list's `kind_key`, and `kind_fields` gives each kind's one field, so each segment gets an input entity for its own field only.
Every item of a stored list, a segment or a policy rule, has a name and a hidden `id` from `core/schema/item_id.py`.
The editor gives an item its `id` when it is added and keys its card by it, the selector requires it, and the item's input entities are keyed by it and named by the name, so moving, renaming, or removing items around one keeps its entities.
`item_name_problem()` checks that every item has a name no other item has.

### Policy rules selector

The policy element's rules are one field, a `PolicyRulesSelector` (selector type `haeo_policy_rules`) in [`flows/policy_rules_selector.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/policy_rules_selector.py), rendered by `ha-selector-haeo_policy_rules`.
Adding a policy and reconfiguring the policies open the same form listing every rule as a card, adding with a new rule at the end.
Its config lists the elements each end can name (by whether they source or sink power), the price input's config, and the patterns elements' own price fields stand for, so a card for such a rule shows the element that owns it.
The selector validates endpoints and prices, and the flow checks names and duplicate patterns across rules.

### UI sections

Config flows group related fields using `data_entry_flow.section` so advanced settings can be collapsed by default.
Shared section builders live in [`flows/sections/`](https://github.com/hass-energy/haeo/tree/main/custom_components/haeo/flows/sections), and their TypedDicts and constants live in [`core/schema/sections/`](https://github.com/hass-energy/haeo/tree/main/custom_components/haeo/core/schema/sections).
Element-specific sections are declared as `SectionDefinition`s in the element's flow, with their keys defined in the element's schema module.
When using sections, translation strings for labels must live under
`step.<step_id>.sections.<section_key>.data.<field_name>` (and `data_description` if needed).
The name and connection fields are top-level form fields, so their labels live under `step.<step_id>.data`.

The Home Assistant frontend only shows errors keyed by `base` or by a top-level form field, not by a field inside a section.
`validate_sectioned_input_fields()` therefore keys each error by its section, which shows it above that section.
An error keyed by a field inside a section would re-show the form with no visible message.
Home Assistant also keeps an error until the next submit, so the hub's settings key a horizon error by its field and give it to the horizon element as `rejected`, which shows it only while that choice stands.

### Implementation pattern

The form helpers are in [`flows/field_schema.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/field_schema.py):

- `build_input_selector()`: Builds a field's selector from its field info, kinds and offered entities
- `build_sectioned_input_schema()`: Builds the sectioned form with an input selector per field
- `build_sectioned_input_defaults()`: Gives every input the value it opens with, using `get_input_default()`
- `validate_sectioned_input_fields()`: Reports a required field submitted without a value, keyed by its section
- `convert_sectioned_input_to_config()`: Returns the submitted sections as config

Element forms, the pricing fields they surface from policy rules, and the policy rule price all build their inputs this way.

### Entity creation

HAEO creates an input entity (number or switch) for every field set to entities or a fixed value.
A fixed value's entity is editable, so its value can be adjusted at runtime without reconfiguring the element.
An entity field's entity is driven by its source sensors and shows the value HAEO loaded from them.
Fields left without a value get no input entity.

## Field schema system

HAEO uses a typed schema system to define element configuration fields.
The schema says what each field stores, how the config flow presents it, and how its value loads at runtime.

### Element type registry

All element types are registered in `ELEMENT_TYPES` in [`core/adapters/registry.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/core/adapters/registry.py), mapping each `ElementType` to its adapter.
Each adapter implements the `ElementAdapter` protocol:

- **Attributes**: `element_type`, `advanced`, `connectivity`, `can_source`, `can_sink`, `switchboard`, `device_names`, and `buffer_roles`
- **`model_elements(config)`**: Turns a loaded config into model element parameters
- **`outputs(name, model_outputs, ...)`**: Maps model outputs to the element's device outputs

[`elements/__init__.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/elements/__init__.py) re-exports the registry and adds the Home Assistant-side lookups built from the schemas, such as `get_input_fields()` and `get_input_field_schema_info()`, which returns a `FieldSchemaInfo` for each input field.

### Schema vs data mode

Each element type has two TypedDict definitions in `core/schema/elements/<element_type>.py`:

**Schema mode** (`*ConfigSchema`): What the config flow stores in the subentry

- Each input field holds a schema value: `{"type": "entity", "value": [entity IDs]}`, `{"type": "constant", "value": number or bool}`, or `{"type": "none"}`
- Field hints attached with `Annotated` describe how each field loads

**Data mode** (`*ConfigData`): What the adapters and optimizer use

- Each input field holds its loaded value: a float, a bool, or a NumPy array over the horizon
- A field left without a value takes its field's default, such as 100% efficiency, or is left out when it has none

`GridConfigSchema` and `GridConfigData` in [`core/schema/elements/grid.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/core/schema/elements/grid.py) are a small example of the pair.
`is_element_config_schema()` in [`core/schema/elements/conformance.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/core/schema/elements/conformance.py) checks that stored data conforms to its element type's schema.

### Field hints

Field hints in [`core/schema/field_hints.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/core/schema/field_hints.py) attach to schema fields through `Annotated` metadata:

- **`FieldHint`**: One input field.
    `output_type` sets its unit, device class, and default limits.
    `time_series` and `boundaries` choose between a scalar, a value per period, and a value per boundary.
    `default_mode` and `default_value` choose what the config flow pre-selects.
    `min_value`, `max_value`, `step`, `force_required`, `calendar`, and `meter` refine it further.
    `outputs` makes the field feed several inputs instead of being one, each loaded under its own name with its own hint and entity, such as one calendar feeding both a window and a due amount.
- **`SectionHints`**: The field hints for the fields inside a section
- **`ListFieldHints`**: The field hints for each item of a list field, such as policy rules
- **`SurfacedPriceHint`**: A pricing field shown on an element's form but stored as a policy rule

`elements/field_hints.py` turns these hints into the `InputFieldInfo` that the config flow and the input entities use.
A new kind of field is usually a new `OutputType` or a new hint attribute rather than a new class.

### Data loading flow

The schema system integrates with data loading:

1. The user sets each field to entities, a fixed value, or nothing, and the config flow stores the schema value (Schema mode)
2. `validate_sectioned_input_fields()` checks the input before it is stored
3. At setup, each entity or constant field gets an input store, which resolves its value with `resolve_field` as its field hint directs
4. The coordinator assembles each element's Data mode config from the stores' resolved values with `load_element_config_from_values`
5. Adapters receive the Data mode config and create model elements

For details on loading, see [Data loading](data-loading.md).

## Options flow

The options flow edits the hub settings after initial setup: the planning horizon, the debounce window, the input hold, **Expose raw model elements**, relaxing infeasible plans, and forecast recording.
Elements are managed as subentries, not through the options flow.

The options flow implementation is in [`flows/options.py`](https://github.com/hass-energy/haeo/blob/main/custom_components/haeo/flows/options.py).
It writes the settings back into the hub entry's `data` sections, and the entry's update listener reloads the integration to apply them.

## Element management

Users add, reconfigure, and delete elements as subentries from the hub's integration page.
Each element type the hub supports appears as an add option there, and each subentry's menu offers reconfigure and delete.
Reconfiguring an element runs its flow's `reconfigure` step, which shows the same form as creation.
See the [user configuration guide](../user-guide/configuration.md) for end-user instructions.

## Testing config flow

Config flow testing uses Home Assistant's [testing fixtures](https://developers.home-assistant.io/docs/development_testing/#test-fixtures) and follows standard patterns.

Hub and options flow tests are in [`flows/tests/`](https://github.com/hass-energy/haeo/tree/main/custom_components/haeo/flows/tests), and each element type's flow tests are in [`flows/elements/tests/`](https://github.com/hass-energy/haeo/tree/main/custom_components/haeo/flows/elements/tests).
Shared element flow tests in `flows/tests/test_element_flows.py` run against every element type using the configurations in `flows/tests/test_data/<element_type>.py`.
See the [testing guide](testing.md) for details.

## Related documentation

<div class="grid cards" markdown>

- :material-sitemap:{ .lg .middle } **Architecture**

    ---

    Overall system design.

    [:material-arrow-right: Architecture guide](architecture.md)

- :material-database:{ .lg .middle } **Data loading**

    ---

    Field types and data validation.

    [:material-arrow-right: Data loading guide](data-loading.md)

- :material-network:{ .lg .middle } **Energy models**

    ---

    Element type implementations.

    [:material-arrow-right: Energy models](energy-models.md)

- :material-test-tube:{ .lg .middle } **Testing**

    ---

    Testing patterns for config flows.

    [:material-arrow-right: Testing guide](testing.md)

- :material-file-document:{ .lg .middle } **User configuration guide**

    ---

    End-user configuration instructions.

    [:material-arrow-right: Configuration guide](../user-guide/configuration.md)

- :material-home-assistant:{ .lg .middle } **Home Assistant config flow**

    ---

    Upstream pattern documentation.

    [:material-arrow-right: HA Config Flow](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/)

- :material-home-assistant:{ .lg .middle } **Data entry flow**

    ---

    Flow framework reference.

    [:material-arrow-right: Data Entry Flow](https://developers.home-assistant.io/docs/data_entry_flow_index/)

</div>
