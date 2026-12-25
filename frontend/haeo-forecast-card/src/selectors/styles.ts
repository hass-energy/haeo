/** Styles for HAEO's selectors, drawn from Home Assistant's theme variables. */
export const SELECTOR_STYLES = `
:host {
  display: block;
  color: var(--primary-text-color);
  font-family: var(--ha-font-family-body, Roboto, sans-serif);
}
.field { display: flex; flex-direction: column; gap: 6px; }
.field.disabled { opacity: 0.6; }
.label { font-size: 0.875rem; color: var(--secondary-text-color); }
.helper { font-size: 0.75rem; color: var(--secondary-text-color); }
.icon { width: 18px; height: 18px; fill: currentColor; flex: none; }
.readout {
  display: inline-flex; flex-direction: column; align-items: center; justify-content: center; flex: none;
  box-sizing: border-box; width: 48px; height: 26px; border-radius: 13px; line-height: 1;
  background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); color: var(--primary-text-color);
}
.readout.fixed { background: color-mix(in srgb, var(--primary-color) 22%, transparent); }
.readout .icon { color: var(--secondary-text-color); }
.readout.add { background: none; }
.readout.add .icon { color: var(--primary-color); }
.readout-value {
  max-width: 44px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  font-size: 0.75rem; font-weight: 500; font-variant-numeric: tabular-nums;
}
.readout-unit {
  max-width: 44px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  font-size: 0.625rem; color: var(--secondary-text-color); margin-top: 1px;
}
.sparkline { width: 40px; height: 18px; overflow: visible; }
.preview-plot { display: flex; align-items: center; gap: 8px; }
.plot { position: relative; flex: 1; min-width: 0; height: 48px; }
.plot svg { display: block; width: 100%; height: 100%; overflow: visible; }
.plot .sparkline-line { stroke-width: 1.5; }
.plot-day { stroke: var(--divider-color); stroke-width: 1; vector-effect: non-scaling-stroke; }
.plot-zero { stroke: var(--divider-color); stroke-dasharray: 3 3; vector-effect: non-scaling-stroke; }
.plot-max {
  position: absolute; top: 0; right: 0; font-size: 0.625rem; line-height: 1; color: var(--secondary-text-color);
  font-variant-numeric: tabular-nums;
}
.sparkline-line {
  fill: none; stroke: var(--primary-color); stroke-width: 1.5; stroke-linejoin: round; stroke-linecap: round;
  vector-effect: non-scaling-stroke;
}
.sparkline-area { fill: color-mix(in srgb, var(--primary-color) 18%, transparent); stroke: none; }

.tokens {
  display: flex; flex-wrap: wrap; align-items: center; gap: 6px; box-sizing: border-box; min-height: 48px;
  padding: 6px 12px; cursor: text;
  background: var(--input-fill-color, var(--secondary-background-color));
  border-bottom: 1px solid var(--input-idle-line-color, var(--secondary-text-color));
  border-radius: 4px 4px 0 0;
}
.tokens:focus-within { border-bottom: 2px solid var(--primary-color); }
.tokens input::placeholder { color: var(--secondary-text-color); opacity: 1; }
.tokens input:placeholder-shown { text-overflow: ellipsis; }
.tokens input {
  flex: 1; min-width: 80px; height: 32px; padding: 0; border: none; outline: none; background: none;
  font: inherit; color: var(--primary-text-color);
}

.chip {
  display: inline-flex; align-items: center; max-width: 100%; height: 32px; box-sizing: border-box;
  border-radius: 16px; border: 1px solid var(--divider-color); background: var(--card-background-color);
}
.chip-body {
  display: inline-flex; align-items: center; gap: 6px; min-width: 0; padding: 0 4px 0 3px;
  border: none; background: none; font: inherit; color: inherit;
}
.chip.constant .chip-body { cursor: pointer; }
.chip-remove {
  display: inline-flex; align-items: center; justify-content: center; flex: none;
  width: 24px; height: 24px; margin-right: 4px; padding: 0; border: none; border-radius: 50%;
  background: none; color: var(--secondary-text-color); cursor: pointer;
}
.chip-remove .icon { width: 16px; height: 16px; }
.chip-remove:hover { background: var(--secondary-background-color); }

.entity-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.option .entity-name { flex: 1; }
.entity-id { font-size: 0.75rem; color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; }

.options { display: flex; flex-direction: column; gap: 8px; }
.option-group {
  list-style: none; margin: 0; padding: 4px 0;
  background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 8px;
}
.option-group.entities { max-height: 280px; overflow-y: auto; }
.option { display: flex; align-items: center; gap: 12px; padding: 6px 12px; cursor: pointer; }
.option.active, .option:hover { background: var(--secondary-background-color); }
.option[aria-disabled="true"] { opacity: 0.4; cursor: default; }
.option.all {
  position: sticky; top: -4px; z-index: 1; margin-top: -4px; padding-top: 10px;
  border-bottom: 1px solid var(--divider-color); color: var(--primary-color); font-weight: 500;
  background: var(--card-background-color);
}
.option.all:hover { background: var(--secondary-background-color); }
.option-text { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.buses { display: flex; flex-wrap: wrap; gap: 8px; }
.bus {
  flex: 1 1 200px; display: flex; flex-direction: column; align-items: flex-start; gap: 8px;
  padding: 10px 12px; border-radius: 12px; text-align: left; font: inherit; color: inherit; cursor: pointer;
  border: 1px solid var(--divider-color); background: var(--card-background-color);
}
.bus:hover { border-color: var(--secondary-text-color); }
.bus.selected { border: 2px solid var(--primary-color); padding: 9px 11px; }
.bus-head { display: flex; align-items: center; gap: 8px; font-weight: 500; }
.bus-head .icon { color: var(--secondary-text-color); }
.bus-icon { width: 20px; text-align: center; }
.bus.selected .bus-head .icon { color: var(--primary-color); }
.bus-elements { display: flex; flex-wrap: wrap; gap: 4px; min-height: 24px; }
.bus-element {
  display: inline-flex; align-items: center; gap: 4px; height: 24px; padding: 0 8px; border-radius: 12px;
  font-size: 0.8rem; background: var(--secondary-background-color); color: var(--secondary-text-color);
}
.bus-element.ghost {
  background: none; border: 1px dashed var(--primary-color); color: var(--primary-color);
}

.path { display: flex; flex-direction: column; align-items: stretch; }
.path-endpoint {
  display: flex; align-items: center; gap: 8px; padding: 8px 12px; border-radius: 12px;
  border: 1px solid var(--divider-color); background: var(--card-background-color);
}
.path-endpoint-icon { width: 20px; text-align: center; }
.path-endpoint select {
  flex: 1; min-width: 0; height: 32px; border: none; background: none; font: inherit; font-weight: 500;
  color: var(--primary-text-color);
}
.path-step { display: flex; flex-direction: column; align-items: stretch; }
.path-link { display: flex; flex-direction: column; align-items: center; padding: 0 0 0 22px; align-self: flex-start; }
.path-line { width: 2px; height: 10px; background: var(--divider-color); }
.path-arrow { position: relative; }
.path-arrow::after {
  content: ""; position: absolute; left: -4px; bottom: -4px; border: 5px solid transparent;
  border-top-color: var(--divider-color);
}
.path-add, .path-control {
  display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; padding: 0;
  border-radius: 50%; border: 1px solid var(--divider-color); background: var(--card-background-color);
  color: var(--secondary-text-color); cursor: pointer;
}
.path-control { border: none; background: none; }
.path-add:hover, .path-control:hover:not(:disabled) { background: var(--secondary-background-color); }
.path-control:disabled { opacity: 0.3; cursor: default; }
.path-kinds { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; padding: 4px 0; }
.path-kind {
  display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px; border-radius: 16px;
  border: 1px solid var(--primary-color); background: none; color: var(--primary-color); font: inherit; cursor: pointer;
}
.path-kind .icon { color: var(--primary-color); }
.path-segment {
  display: flex; flex-direction: column; gap: 4px; padding: 6px 12px 10px; border-radius: 12px;
  border: 1px solid var(--divider-color); background: var(--card-background-color);
}
.path-segment-head { display: flex; align-items: center; gap: 8px; color: var(--secondary-text-color); }
.path-segment-name {
  flex: 1; min-width: 0; height: 28px; padding: 0 6px; border: none; border-radius: 4px; font: inherit; font-size: 0.875rem;
  background: none; color: var(--primary-text-color);
}
.path-segment-name:hover, .path-segment-name:focus { background: var(--input-fill-color, var(--secondary-background-color)); outline: none; }
.path-controls { display: flex; gap: 2px; }
.visually-hidden {
  position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap;
}

.rule {
  display: flex; flex-direction: column; gap: 8px; padding: 8px 12px 10px; margin-bottom: 8px; border-radius: 12px;
  border: 1px solid var(--divider-color); background: var(--card-background-color);
}
.rule-head { display: flex; align-items: center; gap: 8px; }
.rule-name {
  flex: 1; min-width: 0; height: 32px; padding: 0 8px; border: none; border-radius: 4px; font: inherit; font-weight: 500;
  background: none; color: var(--primary-text-color);
}
.rule-name:hover, .rule-name:focus { background: var(--input-fill-color, var(--secondary-background-color)); outline: none; }
.rule-switch {
  position: relative; flex: none; width: 36px; height: 20px; padding: 0; border: none; border-radius: 10px; cursor: pointer;
  background: var(--divider-color);
}
.rule-switch::after {
  content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px; border-radius: 50%;
  background: var(--card-background-color); transition: left 0.15s;
}
.rule-switch.on { background: var(--primary-color); }
.rule-switch.on::after { left: 18px; }
.rule-owner { gap: 4px; }
.rule-ends { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.rule-end { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; }
.rule-end-label { font-size: 0.75rem; color: var(--secondary-text-color); margin-right: 2px; }
.rule-any { font-style: italic; }
.rule-arrow .icon { color: var(--secondary-text-color); }
.rule-add-end {
  width: 36px; height: 28px; padding: 0 6px; appearance: none; text-align: center; border-radius: 14px; border: 1px dashed var(--divider-color); background: none;
  font: inherit; color: var(--secondary-text-color); cursor: pointer;
}
.rule-add { align-self: flex-start; }

.pill {
  display: inline-flex; align-items: center; gap: 6px; align-self: flex-start; height: 36px; padding: 0 16px;
  border-radius: 18px; border: 1px solid var(--divider-color); background: none; color: var(--primary-color);
  font: inherit; font-size: 0.875rem; font-weight: 500; cursor: pointer;
}
.pill:hover:not(:disabled) { background: color-mix(in srgb, var(--primary-color) 8%, transparent); }
.pill.filled {
  border-color: var(--primary-color); background: var(--primary-color); color: var(--text-primary-color, #fff);
}
.pill.filled:hover:not(:disabled) { background: color-mix(in srgb, var(--primary-color) 85%, black); }
.pill:disabled { opacity: 0.4; cursor: default; }
.pill:focus-visible, .path-control:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
.tokens-action { flex: none; cursor: default; }
.tokens-action > .pill { height: 32px; padding: 0 12px; background: var(--card-background-color); }
.sources {
  display: flex; flex-direction: column; gap: 10px; padding: 4px 12px 12px; border-radius: 8px;
  border: 1px solid var(--divider-color);
}
.source {
  display: flex; flex-direction: column; gap: 6px; padding: 8px 0 10px; border-bottom: 1px solid var(--divider-color);
}
.source-head { display: flex; align-items: center; gap: 10px; }
.source-color { flex: none; width: 12px; height: 12px; border-radius: 50%; }
.source-text { flex: 1; min-width: 0; }
.source-name { font-size: 0.875rem; font-weight: 500; overflow-wrap: anywhere; }
.source-use, .source-reads, .source-item {
  font-size: 0.8125rem; line-height: 1.4; color: var(--secondary-text-color); overflow-wrap: anywhere;
}
.source-use b, .source-item b { font-weight: 500; }
.message {
  padding: 6px 10px; border-radius: 4px; border-left: 3px solid; font-size: 0.8125rem; line-height: 1.4;
  overflow-wrap: anywhere;
}
.message.warning {
  border-color: var(--warning-color, #ffa600);
  background: color-mix(in srgb, var(--warning-color, #ffa600) 15%, transparent);
}
.message.error {
  border-color: var(--error-color, #db4437);
  background: color-mix(in srgb, var(--error-color, #db4437) 15%, transparent);
}
.series-graph svg { display: block; width: 100%; height: 80px; overflow: visible; }
.series-line {
  fill: none; stroke-width: 1.8; stroke-linejoin: round; stroke-linecap: round; vector-effect: non-scaling-stroke;
}
.series-line.estimated { stroke-dasharray: 4 4; }
.series-axis {
  display: flex; justify-content: space-between; gap: 8px; font-size: 0.75rem; color: var(--secondary-text-color);
  font-variant-numeric: tabular-nums;
}
.horizon { display: flex; flex-direction: column; gap: 8px; }
.horizon-length {
  display: flex; flex-direction: column; justify-content: center; height: 56px; padding-left: 8px; font-size: 1.25rem;
  font-weight: 500; line-height: 1.2;
}
.horizon-length .horizon-end { font-weight: 400; }
.horizon-rows { position: relative; padding-top: 24px; container-type: inline-size; }
.horizon-row {
  display: grid; grid-template-columns: 18px 170px minmax(0, 1fr); gap: 2px 12px; align-items: center; min-height: 48px;
  cursor: pointer;
}
.horizon-row.unusable { cursor: default; }
.horizon-longest { display: grid; grid-template-columns: 18px minmax(0, 170px) minmax(0, 1fr); gap: 12px; }
/* Level with the middle of the 56px box, above its help */
.horizon-longest input { margin: 19px 0 0; }
.horizon-row input, .horizon-longest input {
  width: 18px; min-width: 0; height: 18px; accent-color: var(--primary-color); cursor: inherit;
}
.horizon-row input { margin: 0; }
.horizon-name { display: block; font-size: 0.875rem; overflow-wrap: anywhere; }
.horizon-end, .horizon-plan, .horizon-days {
  font-size: 0.8125rem; color: var(--secondary-text-color); font-variant-numeric: tabular-nums;
}
.horizon-row.unusable .horizon-name { color: var(--secondary-text-color); }
.horizon-row svg { display: block; width: 100%; height: 28px; overflow: visible; }
.horizon-after { opacity: 0.3; }
.horizon-off { stroke: var(--disabled-text-color, #bdbdbd); }
.horizon-overlay { position: absolute; inset: 0 0 0 212px; pointer-events: none; }
.horizon-line { position: absolute; top: 20px; bottom: 20px; border-left: 1px dashed var(--secondary-text-color); }
.horizon-plan { position: absolute; top: 0; white-space: nowrap; }
.horizon-days { position: relative; height: 20px; margin-left: 212px; font-size: 0.75rem; }
.horizon-days span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
/* Below the names on a phone, where the graphs would have no room beside them */
@container (max-width: 480px) {
  .horizon-row { grid-template-columns: 18px minmax(0, 1fr); padding: 4px 0; }
  .horizon-row svg { grid-column: 2; }
  .horizon-overlay { left: 30px; }
  .horizon-days { margin-left: 30px; }
}
.source-dialog {
  --dialog-content-padding: 4px 24px 12px; --mdc-dialog-min-width: min(560px, 95vw);
  --mdc-dialog-max-width: min(560px, 95vw); --ha-dialog-width-md: min(560px, 95vw);
}
.dialog-actions { display: flex; justify-content: flex-end; gap: 8px; }
.dialog-content:focus { outline: none; }
.source-form { padding-top: 8px; display: flex; flex-direction: column; gap: 12px; color: var(--primary-text-color); }
/* Level with each other, where only one has its label above it */
.source-sensor { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 12px; }
.source-sensor > * { flex: 1 1 150px; min-width: 0; }
.source-sensor > :first-child { flex: 2 1 260px; }
.source-about { padding: 6px 16px 0; }
.ha-expansion-panel {
  --expansion-panel-content-padding: 0; --ha-card-border-radius: var(--ha-border-radius-md, 8px);
}
.source-values { display: flex; flex-direction: column; gap: 12px; padding: 4px 12px 12px; }
.source-type { display: flex; flex-direction: column; gap: 6px; font-size: 0.875rem; }
.timeline { display: flex; flex-wrap: wrap; gap: 8px 4px; margin-top: 4px; }
.timeline-section { flex: 1 1 0; min-width: 148px; }
.timeline-kind {
  /* The section is the field's box, also in older versions of Home Assistant */
  --ha-color-form-background: transparent; --ha-color-form-background-hover: transparent;
  --mdc-select-fill-color: transparent; --mdc-select-idle-line-color: transparent;
  box-sizing: border-box; overflow: hidden; border: 2px solid var(--divider-color); border-radius: 8px;
}
.timeline-kind.published {
  border-color: var(--source-color); background: color-mix(in srgb, var(--source-color) 30%, transparent);
}
.timeline-kind.estimated { border-color: var(--source-color); border-style: dashed; }
.timeline-name { padding: 8px 16px 0; font-weight: 500; overflow-wrap: anywhere; }
.timeline-times {
  display: flex; justify-content: space-between; gap: 8px; margin-top: 4px; font-size: 0.75rem;
  color: var(--secondary-text-color); font-variant-numeric: tabular-nums;
}
.source-row { display: flex; flex-wrap: wrap; gap: 12px; }
.source-row > * { flex: 1 1 200px; min-width: 0; }
.source-row > .item-box { flex-basis: 100%; }
.attributes { display: flex; flex-wrap: wrap; gap: 10px 24px; margin: 0; padding: 0; border: none; min-width: 0; }
.attributes legend { padding: 0 0 8px; }
.attributes label {
  display: flex; align-items: center; gap: 8px; min-width: 0; font-size: 0.875rem; overflow-wrap: anywhere;
  cursor: pointer;
}
.attributes input {
  flex: none; width: 18px; min-width: 0; height: 18px; margin: 0; accent-color: var(--primary-color); cursor: pointer;
}
.attribute-empty { color: var(--secondary-text-color); }
.attributes .source-item { flex-basis: 100%; }
.item-box { display: flex; flex-direction: column; gap: 6px; }
.item-label { font-size: 0.875rem; }
.item-field { display: flex; align-items: flex-start; gap: 8px; }
.item-field > .ha-selector { flex: 1; min-width: 0; }
/* Centered on the 56px high field, and in the same place beside the taller template editor */
.item-switch { flex: none; width: 40px; height: 40px; margin-top: 8px; color: var(--primary-color); }
.item-switch:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
.item-names { display: flex; flex-wrap: wrap; gap: 6px; }
.item-name {
  padding: 2px 8px; border-radius: 4px; border: 1px solid var(--divider-color); background: none; cursor: pointer;
  font-family: var(--ha-font-family-code, monospace); font-size: 0.75rem; color: var(--primary-text-color);
}
.item-name:hover { background: color-mix(in srgb, var(--primary-color) 8%, transparent); }
.item-name:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
.item-result { font-size: 0.8125rem; font-weight: 500; overflow-wrap: anywhere; }

.buffer-preview svg { display: block; width: 100%; height: 110px; overflow: visible; }
.buffer-zone { fill: color-mix(in srgb, var(--warning-color, #ff9800) 10%, transparent); stroke: none; }
.buffer-line { fill: none; stroke: var(--warning-color, #ff9800); stroke-width: 1.5; stroke-dasharray: 4 3; vector-effect: non-scaling-stroke; }
.buffer-now { fill: none; stroke: var(--secondary-text-color); stroke-width: 7; stroke-opacity: 0.25; stroke-linejoin: round; stroke-linecap: round; vector-effect: non-scaling-stroke; }
.buffer-plan { fill: none; stroke: var(--primary-color); stroke-width: 1.5; stroke-linejoin: round; vector-effect: non-scaling-stroke; }
.buffer-legend { display: flex; flex-wrap: wrap; gap: 12px; font-size: 0.75rem; color: var(--secondary-text-color); }
.buffer-legend span { display: inline-flex; align-items: center; gap: 4px; }
.swatch { display: inline-block; width: 14px; height: 0; border-top: 2px solid; }
.swatch.buffer-plan { border-color: var(--primary-color); border-top-width: 1.5px; }
.swatch.buffer-now { border-color: color-mix(in srgb, var(--secondary-text-color) 25%, transparent); border-top-width: 7px; border-radius: 4px; }
.swatch.buffer-line { border-top-style: dashed; border-color: var(--warning-color, #ff9800); }
`;
