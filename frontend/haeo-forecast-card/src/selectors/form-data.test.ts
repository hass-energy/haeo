import { describe, expect, it } from "vitest";

import { formData, sectionData } from "./form-data";

function nestedForms(): HTMLElement {
  const outer = Object.assign(document.createElement("ha-form"), { data: { name: "Outage" } });
  const inner = Object.assign(document.createElement("ha-form"), { data: { window: 12 } });
  const field = document.createElement("div");
  outer.attachShadow({ mode: "open" }).append(inner);
  inner.attachShadow({ mode: "open" }).append(field);
  return field;
}

describe("form data", () => {
  it("reads the outermost form around an element, through shadow roots", () => {
    expect(formData(nestedForms())).toEqual({ name: "Outage" });
  });

  it("reads the innermost form around an element as its section", () => {
    expect(sectionData(nestedForms())).toEqual({ window: 12 });
  });

  it("reads nothing outside a form", () => {
    expect(formData(document.createElement("div"))).toBeNull();
    expect(sectionData(document.createElement("div"))).toBeNull();
  });
});
