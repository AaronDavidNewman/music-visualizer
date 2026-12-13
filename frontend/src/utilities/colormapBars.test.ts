import { describe, expect, it } from "vitest";
import { COLORMAP_BARS, colormapGradient } from "./colormapBars";
import { COLORMAPS } from "./validation";

// That the colors are the backend's tables is checked by backend/tests/test_colormaps.py.
describe("the color bars of the colormaps", () => {
  it("has 64 colors for every offered colormap, in the order of the list", () => {
    expect(Object.keys(COLORMAP_BARS)).toEqual(COLORMAPS.map((c) => c.value));
    for (const [name, colors] of Object.entries(COLORMAP_BARS)) {
      expect(colors, name).toHaveLength(64);
      for (const c of colors) expect(c, name).toMatch(/^#[0-9a-f]{6}$/);
    }
  });

  it("draws a bar as 64 equal bands from the first color at the left to the last at the right", () => {
    const colors = COLORMAP_BARS[COLORMAPS[0].value];
    const css = colormapGradient(COLORMAPS[0].value);
    expect(css.startsWith(`linear-gradient(to right, ${colors[0]} 0.000% 1.563%, ${colors[1]} 1.563% 3.125%`)).toBe(true);
    expect(css.endsWith(`${colors[63]} 98.438% 100.000%)`)).toBe(true);
    expect(css.match(/#[0-9a-f]{6}/g)).toEqual([...colors]);
  });

  it("draws nothing for an unknown name", () => {
    expect(colormapGradient("no_such_colormap")).toBe("none");
  });
});
