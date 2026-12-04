import { BufferPreviewSelectorField } from "./selectors/buffer-preview-selector";
import { ClimateZonesField } from "./selectors/ClimateZonesField";
import { ConnectionField } from "./selectors/ConnectionField";
import { ConnectionPathField } from "./selectors/ConnectionPathField";
import { InputField } from "./selectors/InputField";
import { PolicyRulesField } from "./selectors/PolicyRulesField";
import { defineSelector } from "./selectors/selector-element";

// Home Assistant renders a selector of type X as the element `ha-selector-X`, here each with its field
defineSelector("haeo_input", InputField);
defineSelector("haeo_connection", ConnectionField);
defineSelector("haeo_connection_path", ConnectionPathField);
defineSelector("haeo_policy_rules", PolicyRulesField);
defineSelector("haeo_buffer_preview", BufferPreviewSelectorField);
defineSelector("haeo_climate_zones", ClimateZonesField);
