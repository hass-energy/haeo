import { describe, expect, it } from "vitest";

describe("the selector bundle", () => {
  it("registers an element for every HAEO selector type", async () => {
    await import("./selectors-entry");

    const types = ["haeo_input", "haeo_connection", "haeo_connection_path", "haeo_policy_rules", "haeo_buffer_preview"];
    expect(types.filter((type) => customElements.get(`ha-selector-${type}`) === undefined)).toEqual([]);
  });
});
