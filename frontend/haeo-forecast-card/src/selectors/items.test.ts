import { describe, expect, it } from "vitest";

import { inserted, moved, newItemId, removed, replaced, unusedName } from "./items";

const A = { id: "a", name: "Limit" };
const B = { id: "b", name: "Price" };
const C = { id: "c", name: "Limit 2" };

describe("list items", () => {
  it("gives each new item an identifier of its own", () => {
    const ids = new Set(Array.from({ length: 50 }, newItemId));
    expect(ids.size).toBe(50);
    expect([...ids].every((id) => /^[0-9a-f]{8}$/.test(id))).toBe(true);
  });

  it("names a new item apart from the others, numbering from 2", () => {
    expect(unusedName("Price", [A])).toBe("Price");
    expect(unusedName("Limit", [A, B, C])).toBe("Limit 3");
  });

  it("replaces, removes, moves and inserts items by identifier", () => {
    expect(replaced([A, B], "b", { ...B, name: "Tariff" })).toEqual([A, { id: "b", name: "Tariff" }]);
    expect(removed([A, B, C], "b")).toEqual([A, C]);
    expect(moved([A, B, C], "c", -1)).toEqual([A, C, B]);
    expect(moved([A, B, C], "a", -1)).toEqual([A, B, C]);
    expect(inserted([A, C], 1, B)).toEqual([A, B, C]);
  });
});
