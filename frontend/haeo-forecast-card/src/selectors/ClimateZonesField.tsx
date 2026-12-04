import { mdiClose, mdiPlus } from "@mdi/js";
import type { JSX } from "preact";

import { InputField } from "./InputField";
import type { FieldContext } from "./selector-element";
import type {
  ClimateWallValue,
  ClimateZoneValue,
  ClimateZones,
  ClimateZonesSelectorConfig,
  SchemaValue,
} from "./types";
import { Icon } from "./icons";
import { newItemId, removed, replaced, unusedName } from "./items";

/** The fields of a zone, each with one input, in the order its card shows them. */
type ZoneField = Exclude<keyof ClimateZoneValue, "id" | "name">;

const NONE: SchemaValue = { type: "none" };

/** A new zone named apart from the others, with no inputs set. */
function newZone(zones: ClimateZoneValue[], base: string): ClimateZoneValue {
  return {
    id: newItemId(),
    name: unusedName(base, zones),
    temperature: NONE,
    heat_capacity: NONE,
    heat_loss: NONE,
    max_output: NONE,
    min_temperature: NONE,
    max_temperature: NONE,
    fresh_air: NONE,
  };
}

/** The wall two zones share, whichever order it names them in. */
function wallBetween(walls: ClimateWallValue[], one: string, other: string): ClimateWallValue | undefined {
  return walls.find((wall) => wall.zones.includes(one) && wall.zones.includes(other));
}

/**
 * A climate system's zones and the walls they share.
 *
 * Each zone is a card holding its inputs. Below them the zones are set against
 * each other in a grid: the cell of two zones holds the conductance of the wall
 * they share, or adds one, so which rooms touch reads off the grid.
 */
export function ClimateZonesField(props: FieldContext<ClimateZonesSelectorConfig, ClimateZones>): JSX.Element {
  const { config, value, hass, label, helper, required, disabled, t, onChange } = props;
  const zones = value?.zones ?? [];
  const walls = value?.walls ?? [];
  const fields = Object.keys(config.zone_fields) as ZoneField[];
  const fieldLabel = (field: ZoneField): string => t(`climate_zones.options.${field}`);
  const zoneName = (id: string): string => zones.find((zone) => zone.id === id)?.name ?? "";

  const setZones = (next: ClimateZoneValue[]): void => {
    // A wall goes with either zone it joins
    const ids = new Set(next.map((zone) => zone.id));
    onChange({ zones: next, walls: walls.filter((wall) => wall.zones.every((id) => ids.has(id))) });
  };
  const setWalls = (next: ClimateWallValue[]): void => onChange({ zones, walls: next });
  const addWall = (one: ClimateZoneValue, other: ClimateZoneValue): void =>
    setWalls([
      ...walls,
      {
        id: newItemId(),
        name: unusedName(`${one.name} – ${other.name}`, [...zones, ...walls]),
        zones: [one.id, other.id],
        conductance: NONE,
      },
    ]);

  return (
    <div class={`field${disabled ? " disabled" : ""}`}>
      <div class="label">
        {label}
        {required ? " *" : ""}
      </div>
      {zones.map((zone) => (
        <div key={zone.id} class="rule zone">
          <div class="rule-head">
            <input
              type="text"
              class="rule-name"
              aria-label={t("climate_zones.options.zone_name", { zone: zone.name })}
              disabled={disabled}
              value={zone.name}
              onInput={(event) => setZones(replaced(zones, zone.id, { ...zone, name: event.currentTarget.value }))}
            />
            <button
              type="button"
              class="path-control"
              disabled={disabled}
              aria-label={t("climate_zones.options.remove_zone", { zone: zone.name })}
              onClick={() => setZones(removed(zones, zone.id))}
            >
              <Icon path={mdiClose} />
            </button>
          </div>
          <div class="zone-fields">
            {fields.map((field) => {
              const fieldConfig = config.zone_fields[field];
              return fieldConfig === undefined ? null : (
                <InputField
                  key={field}
                  config={fieldConfig}
                  value={zone[field]}
                  hass={hass}
                  label={fieldLabel(field)}
                  required={config.required_zone_fields.includes(field)}
                  disabled={disabled}
                  t={t}
                  onChange={(next) => setZones(replaced(zones, zone.id, { ...zone, [field]: next }))}
                />
              );
            })}
          </div>
        </div>
      ))}
      <button
        type="button"
        class="path-kind rule-add"
        disabled={disabled}
        onClick={() => setZones([...zones, newZone(zones, t("climate_zones.options.new_zone"))])}
      >
        <Icon path={mdiPlus} />
        {t("climate_zones.options.add_zone")}
      </button>
      {zones.length > 1 && (
        <div class="walls" role="group" aria-label={t("climate_zones.options.walls")}>
          <div class="label">{t("climate_zones.options.walls")}</div>
          <table class="wall-grid">
            <thead>
              <tr>
                <th />
                {zones.slice(1).map((zone) => (
                  <th key={zone.id} scope="col">
                    {zone.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {zones.slice(0, -1).map((one, row) => (
                <tr key={one.id}>
                  <th scope="row">{one.name}</th>
                  {zones.slice(1).map((other, column) => {
                    if (column < row) {
                      return <td key={other.id} class="wall-none" />;
                    }
                    const wall = wallBetween(walls, one.id, other.id);
                    return (
                      <td key={other.id} class="wall-cell">
                        {wall === undefined ? (
                          <button
                            type="button"
                            class="path-add"
                            disabled={disabled}
                            aria-label={t("climate_zones.options.add_wall", { zone: one.name, other: other.name })}
                            onClick={() => addWall(one, other)}
                          >
                            <Icon path={mdiPlus} />
                          </button>
                        ) : (
                          <div class="wall">
                            <InputField
                              config={config.wall}
                              value={wall.conductance}
                              hass={hass}
                              label={t("climate_zones.options.wall_conductance", {
                                wall: `${zoneName(wall.zones[0] ?? "")} – ${zoneName(wall.zones[1] ?? "")}`,
                              })}
                              labelHidden={true}
                              required={true}
                              disabled={disabled}
                              t={t}
                              onChange={(conductance) => setWalls(replaced(walls, wall.id, { ...wall, conductance }))}
                            />
                            <button
                              type="button"
                              class="path-control"
                              disabled={disabled}
                              aria-label={t("climate_zones.options.remove_wall", { wall: wall.name })}
                              onClick={() => setWalls(removed(walls, wall.id))}
                            >
                              <Icon path={mdiClose} />
                            </button>
                          </div>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {helper !== undefined && helper !== "" && <div class="helper">{helper}</div>}
    </div>
  );
}
