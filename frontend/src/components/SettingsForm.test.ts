import { createSSRApp } from "vue";
import { renderToString } from "vue/server-renderer";
import { describe, expect, it } from "vitest";
import SettingsForm from "./SettingsForm.vue";
import formSource from "./SettingsForm.vue?raw";
import { COLORMAPS, DEFAULT_COLORMAP, IMAGE_TYPES as ALL_IMAGE_TYPES, QUICK_COLORMAPS, colormapLabel } from "../utilities/validation";
import { halfLifeHelp, keyHalfLifeHelp } from "../utilities/help";

const IMAGE_TYPE_VALUES = ALL_IMAGE_TYPES.map((t) => t.value as string);
import {
  chromaticRateHelp,
  decayAmountHelp,
  decayExpRateHelp,
  decayRateHelp,
  peakDistanceHelp,
  polarNotesHelp,
  polychordMaxCopiesHelp,
  polychordMinCopiesHelp,
  polychordNotesHelp,
  polychordRotationHelp,
  spirographFadeHelp,
  spirographLoudInsideHelp,
  spirographHistoryHelp,
  spirographNotesHelp,
  thresholdHelp,
} from "../utilities/help";

async function render(busy = false): Promise<string> {
  const app = createSSRApp(SettingsForm, { busy, file: null });
  return renderToString(app);
}

/** The text of the options of the <select> with this id, in order. */
function options(html: string, id: string): string[] {
  const select = html.match(new RegExp(`<select id="${id}"[^>]*>([\\s\\S]*?)</select>`));
  expect(select, `select #${id}`).not.toBeNull();
  return [...select![1].matchAll(/<option[^>]*>([^<]*)<\/option>/g)].map((m) => m[1]);
}

describe("the threshold slider", () => {
  const input = (html: string) => html.match(/<input id="threshold"[^>]*>/)?.[0] ?? "";

  it("is a range from 0 to 10 in steps of 1, starting at 0 with the readout Off", async () => {
    const html = await render();
    const tag = input(html);
    expect(tag).toContain('type="range"');
    expect(tag).toContain('min="0"');
    expect(tag).toContain('max="10"');
    expect(tag).toContain('step="1"');
    expect(tag).toContain('value="0"');
    expect(html).toMatch(/<output[^>]*for="threshold"[^>]*>Off<\/output>/);
  });

  it("has a label and an info button", async () => {
    const html = await render();
    expect(html).toContain(">Threshold</label>");
    expect(html).toContain('aria-label="About threshold"');
  });

  it("comes after Image type (it is in the group of the type) and is disabled only while a job is running", async () => {
    const html = await render();
    expect(html.indexOf('for="threshold"')).toBeGreaterThan(html.indexOf('for="image-type"'));
    expect(input(html)).not.toContain("disabled");
    expect(input(await render(true))).toContain("disabled");
  });
});

describe("the settings removed by feature 043 (window spacing, smoothing, smoothing window)", () => {
  it("are not on the page for any image type, with their labels, info buttons and group", async () => {
    for (const type of TYPE_IDS) {
      const html = await renderType(type);
      for (const id of ["window-spacing", "smoothing", "smoothing-window"]) {
        expect(html, `${type} ${id}`).not.toContain(`id="${id}"`);
        expect(html, `${type} ${id}`).not.toContain(`for="${id}"`);
      }
      expect(html, type).not.toContain('data-group="data-smoothing"');
      for (const text of ["Window spacing", "Smoothing window", "About smoothing window", "About window spacing", ">Smoothing<"]) expect(html, `${type} ${text}`).not.toContain(text);
    }
  });

  it("leave the window size and the frame rate, which are enough to make the pictures", async () => {
    const html = await render();
    expect(html).toContain('for="window-size"');
    expect(html).toContain('for="frame-rate"');
    expect(formSource).not.toMatch(/spacing|smoothingWindow|sampleRate/i);
    expect(formSource).not.toMatch(/\bsmoothing\b\s*[:=.]/);
  });

  it("does not send them: the settings the form emits have no windowSpacing, smoothing or smoothingWindow", () => {
    const at = formSource.indexOf("function onSubmit");
    expect(at).toBeGreaterThan(0);
    const body = formSource.slice(at, formSource.indexOf("</script>", at));
    for (const name of ["windowSpacing", "smoothing:", "smoothingWindow"]) expect(body, name).not.toContain(name);
  });
});

describe("the image type controls", () => {
  it("offer Contour, Decay, Decay Exp, Polar Chords, Energy graphs, Chromatic Decay, Rhythm Circles, Chromatic Wireframe, Polychord, Polycurve, Spirograph, Ripples, Membrane, Music Character, Harmonograph and Sandbox in a dropdown that starts at Contour, with a label and an info button", async () => {
    const html = await render();
    expect(options(html, "image-type")).toEqual(["Contour", "Decay", "Decay Exp", "Polar Chords", "Energy graphs", "Chromatic Decay", "Rhythm Circles", "Chromatic Wireframe", "Polychord", "Polycurve", "Spirograph", "Ripples", "Membrane", "Music Character", "Harmonograph", "Sandbox"]);
    const select = html.match(new RegExp(`<select id="image-type"[^>]*>([^]*?)</select>`));
    expect(select![1]).toMatch(/<option value="contour"[^>]*selected/);
    for (const removed of ["tiles", "blended", "circles", "circles_paint", "concentric"]) expect(select![1]).not.toContain(`<option value="${removed}"`);
    expect(html).toContain(">Image type</label>");
    expect(html).toContain('aria-label="About image type"');
  });


  it("disable the dropdown only while a job runs", async () => {
    expect(await render(true)).toMatch(/<select id="image-type"[^>]*disabled/);
    expect(await render(false)).not.toMatch(/<select id="image-type"[^>]*disabled/);
  });

  it("come before the group of the type: Image type first, then Threshold and Notes", async () => {
    const html = await renderType("contour");
    expect(html.indexOf('for="threshold"')).toBeGreaterThan(html.indexOf('for="image-type"'));
    expect(html.indexOf('for="notes"')).toBeGreaterThan(html.indexOf('for="threshold"'));
  });
});

describe("the colormap dropdown", () => {
  it("offers the quick colormaps in order, starts at the default, and has a label and an info button", async () => {
    const html = await render();
    expect(options(html, "colormap")).toEqual(QUICK_COLORMAPS.map(colormapLabel));
    const select = html.match(new RegExp(`<select id="colormap"[^>]*>([^]*?)</select>`));
    expect(select![1]).toMatch(new RegExp(`<option value="${DEFAULT_COLORMAP}"[^>]*selected`));
    for (const v of QUICK_COLORMAPS) expect(select![1]).toContain(`<option value="${v}"`);
    expect(html).toContain(">Colormap</label>");
    expect(html).toContain('aria-label="About colormap"');
  });

  it("is disabled while a job is running and not otherwise, and so is the More button", async () => {
    expect(await render(true)).toMatch(/<select id="colormap"[^>]*disabled/);
    expect(await render(false)).not.toMatch(/<select id="colormap"[^>]*disabled/);
    expect(await render(true)).toMatch(/<button[^>]*class="colormap-more"[^>]*disabled/);
    expect(await render(false)).not.toMatch(/<button[^>]*class="colormap-more"[^>]*disabled/);
  });

  it("has a More button that opens a dialog with a color bar to click for every colormap not in the dropdown, in order", async () => {
    const html = await render();
    expect(html).toMatch(/<button type="button" class="colormap-more"[^>]*aria-haspopup="dialog"[^>]*>More…<\/button>/);
    expect(formSource).toMatch(/@click="openColormapDialog"/);
    expect(formSource).toContain("colormapDialog.value?.showModal()");
    const dialog = html.match(/<dialog[^>]*class="colormap-dialog"[^>]*>([\s\S]*?)<\/dialog>/);
    expect(dialog).not.toBeNull();
    const rest = COLORMAPS.filter((c) => !QUICK_COLORMAPS.includes(c.value));
    expect([...dialog![1].matchAll(/data-colormap="([^"]+)"/g)].map((m) => m[1])).toEqual(rest.map((c) => c.value));
    expect(rest.length + QUICK_COLORMAPS.length).toBe(COLORMAPS.length);
    for (const c of rest) {
      const choice = dialog![1].match(new RegExp(`<button[^>]*data-colormap="${c.value}"[^>]*>([\\s\\S]*?)</button>`));
      expect(choice![1], c.value).toContain(`>${c.label}</span>`);
      expect(choice![1], c.value).toMatch(/class="colormap-bar" style="background:linear-gradient\(to right, #[0-9a-f]{6} 0\.000%/);
    }
    expect(dialog![1]).toMatch(/<button type="button" class="colormap-close"[^>]*>Close<\/button>/);
  });

  it("shows the color bar of the chosen colormap under the dropdown", async () => {
    const html = await render();
    const at = html.indexOf('<select id="colormap"');
    expect(html.slice(at, html.indexOf("<dialog", at))).toMatch(/class="colormap-bar" style="background:linear-gradient\(to right, #[0-9a-f]{6} 0\.000%/);
  });

  it("picks a colormap of the dialog by its bar, closes the dialog, and then shows it in the dropdown as well", () => {
    expect(formSource).toMatch(/@click="pickColormap\(map\.value\)"/);
    expect(formSource).toMatch(/function pickColormap\(value: string\) \{\s+colormap\.value = value;\s+closeColormapDialog\(\);/);
    expect(formSource).toMatch(/return chosen \? \[\.\.\.quickColormaps, chosen\] : quickColormaps;/);
  });

  it("comes after the frame rate row, the last control of the top group", async () => {
    const html = await render();
    expect(html.indexOf('for="colormap"')).toBeGreaterThan(html.indexOf('for="frame-rate"'));
  });

  it("replaces the controls that were removed: no brightness, saturation or level steps", async () => {
    const html = await render();
    for (const id of ["brightness", "saturation", "hue-step", "saturation-step", "brightness-step"]) {
      expect(html).not.toContain(`id="${id}"`);
    }
    for (const label of ["Brightness", "Saturation", "Hue steps", "Saturation steps", "Brightness steps"]) {
      expect(html).not.toContain(`>${label}</label>`);
    }
  });
});

describe("the resolution slider", () => {
  const slider = (html: string) => html.match(/<input id="resolution"[^>]*>/)?.[0] ?? "";

  it("is a slider from 1 to 5 in steps of 1 starting at 1, with its readout, label and info button", async () => {
    const html = await render();
    const tag = slider(html);
    expect(tag).toContain('type="range"');
    expect(tag).toContain('min="1"');
    expect(tag).toContain('max="5"');
    expect(tag).toContain('step="1"');
    expect(tag).toContain('value="1"');
    expect(html).toMatch(/<output[^>]*for="resolution"[^>]*>1\u00d7<\/output>/);
    expect(html).toMatch(/<label for="resolution"[^>]*>Oversampling<\/label>/);
    expect(html).toContain('aria-label="About oversampling"');
  });

  it("is enabled when no job runs and disabled while one runs", async () => {
    expect(slider(await render(false))).not.toContain("disabled");
    expect(slider(await render(true))).toContain("disabled");
  });

  it("is in the Image smoothing group, which is shown for the contour only", async () => {
    expect(formSource).toMatch(/<SettingsGroup\s+v-if="showImageSmoothing"/);
    expect(await renderType("decay")).not.toContain('id="resolution"');
    expect(await renderType("contour")).toContain('id="resolution"');
  });

  it("comes after the group of the type and the Local peaks group", async () => {
    const html = await renderType("contour");
    expect(html.indexOf('for="resolution"')).toBeGreaterThan(html.indexOf('for="notes"'));
    expect(html.indexOf('for="resolution"')).toBeGreaterThan(html.indexOf('for="peak-distance"'));
  });
});

describe("the notes slider", () => {
  const slider = (html: string) => html.match(/<input id="notes"[^>]*>/)?.[0] ?? "";

  it("is a slider from 12 to 84 in steps of 1 starting at 84, with its readout, label and info button", async () => {
    const html = await render();
    const tag = slider(html);
    expect(tag).toContain('type="range"');
    expect(tag).toContain('min="12"');
    expect(tag).toContain('max="84"');
    expect(tag).toContain('step="1"');
    expect(tag).toContain('value="84"');
    expect(html).toMatch(/<output[^>]*for="notes"[^>]*>All 84 notes<\/output>/);
    expect(html).toContain(">Notes</label>");
    expect(html).toContain('aria-label="About notes"');
  });

  it("is enabled when no job runs and disabled while one runs", async () => {
    expect(slider(await render(false))).not.toContain("disabled");
    expect(slider(await render(true))).toContain("disabled");
  });

  it("is in the group of the contour (shown by the group model) and not in the other pictures", async () => {
    expect(formSource).toContain("v-if=\"inTypeGroup('notes')\"");
    expect(await renderType("decay")).not.toContain('id="notes"');
    expect(await renderType("contour")).toContain('id="notes"');
  });

  it("comes after the Threshold field and after the Image type field", async () => {
    const html = await render();
    expect(html.indexOf('for="notes"')).toBeGreaterThan(html.indexOf('for="threshold"'));
    expect(html.indexOf('for="notes"')).toBeGreaterThan(html.indexOf('for="image-type"'));
  });
});

describe("the interpolate slider", () => {
  const slider = (html: string) => html.match(/<input id="interpolate"[^>]*>/)?.[0] ?? "";

  it("is a slider from 1 to 5 in steps of 1 starting at 1 with its readout, label and info button", async () => {
    const html = await render();
    const tag = slider(html);
    expect(tag).toContain('type="range"');
    expect(tag).toContain('min="1"');
    expect(tag).toContain('max="5"');
    expect(tag).toContain('step="1"');
    expect(tag).toContain('value="1"');
    expect(html).toMatch(/<output[^>]*for="interpolate"[^>]*>1\s*<\/output>/);
    expect(html).toContain(">Interpolate</label>");
    expect(html).toContain('aria-label="About interpolate"');
  });

  it("is enabled when no job runs and disabled while one runs", async () => {
    expect(slider(await render(false))).not.toContain("disabled");
    expect(slider(await render(true))).toContain("disabled");
  });

  it("has no function dropdown any more (only blend is made)", async () => {
    const html = await render();
    expect(html).not.toContain("interpolate-function");
    expect(html).not.toContain("Interpolation function");
    expect(formSource).not.toContain("interpolate-function");
  });

  it("comes after the Oversampling field", async () => {
    const html = await render();
    expect(html.indexOf('for="interpolate"')).toBeGreaterThan(html.indexOf('for="resolution"'));
  });
});

// --- the groups (feature 020) ---------------------------------------------------------------------------------------------------

async function renderType(type: string, busy = false): Promise<string> {
  const app = createSSRApp(SettingsForm, { busy, file: null, initialImageType: type });
  return renderToString(app);
}

interface RenderedGroup {
  id: string;
  title: string;
  open: boolean;
  controls: string[];
}

/** The groups of the rendered form: the id, the title, whether it is open, and the controls (their label targets) in order. */
function groupsOf(html: string): RenderedGroup[] {
  return html
    .split("<details")
    .slice(1)
    .map((part) => {
      const tag = part.slice(0, part.indexOf(">"));
      const summary = part.match(/<summary[^>]*>([\s\S]*?)<\/summary>/)?.[1] ?? "";
      const body = part.slice(part.indexOf("</summary>"), part.indexOf("</details>"));
      return {
        id: tag.match(/data-group="([^"]+)"/)?.[1] ?? "",
        title: summary.replace(/<[^>]*>/g, "").replace("needs attention", "").trim(),
        open: /\sopen(\s|=|$)/.test(tag),
        controls: [...body.matchAll(/<label for="([^"]+)"/g)].map((m) => m[1]),
      };
    });
}

const TOP = ["window-size", "frame-rate"];
const BEAT_CONTROLS = ["beat-coloring", "peak-distance"];
const EXPECTED_GROUPS: Record<string, [string, string, string[]][]> = {
  contour: [
    ["analysis", "Analysis", TOP],
    ["colormap", "Colormap", ["colormap"]],
    ["image-type", "Image type", ["image-type"]],
    ["contour", "Contour", ["threshold", "notes", "wave-count"]],
    ["obj-export", "3D export", ["export-obj"]],
    ["local-peaks", "Local peaks", BEAT_CONTROLS],
    ["image-smoothing", "Image smoothing", ["resolution", "interpolate", "gaussian"]],
  ],
};
const TYPE_IDS = ["contour"];

describe("the form is a list of titled groups (Story 1)", () => {
  it("starts with the top group, Colormap and Image type, all open, and ends with the Create frames button", async () => {
    const html = await render();
    const groups = groupsOf(html);
    expect(groups.slice(0, 3).map((g) => [g.id, g.title])).toEqual([
      ["analysis", "Analysis"],
      ["colormap", "Colormap"],
      ["image-type", "Image type"],
    ]);
    expect(groups.every((g) => g.open)).toBe(true);
    expect(html.lastIndexOf("</details>")).toBeLessThan(html.indexOf('type="submit"'));
  });

  it("puts Window size and Frame rate in the top group, in that order", async () => {
    expect(groupsOf(await render())[0].controls).toEqual(TOP);
  });

  it("gives Colormap and Image type a group each with their one control", async () => {
    const groups = groupsOf(await render());
    expect(groups[1].controls).toEqual(["colormap"]);
    expect(groups[2].controls).toEqual(["image-type"]);
  });

  it("has every control exactly once, in the group of its image type", async () => {
    for (const type of TYPE_IDS) {
      const html = await renderType(type);
      expect(groupsOf(html).map((g) => [g.id, g.title, g.controls]), type).toEqual(EXPECTED_GROUPS[type]);
      const labels = [...html.matchAll(/<label for="([^"]+)"/g)].map((m) => m[1]);
      expect(new Set(labels).size, type).toBe(labels.length); // no control twice
      expect(labels.length, type).toBe(EXPECTED_GROUPS[type].reduce((n, g) => n + g[2].length, 0)); // none outside a group
    }
  });

  it("ties the open state and the problem flag of each of each of the nine groups (the Local peaks group is one of them for either id) to the form", () => {
    expect((formSource.match(/<SettingsGroup\b/g) ?? []).length).toBe(11); // top, Colormap, Image type, the type's group, Held notes, 3D export, Note layout, Local peaks, Image smoothing, Glow and trails (feature 051), Background (feature 050)
    expect((formSource.match(/:open="isOpen\(/g) ?? []).length).toBe(11);
    expect((formSource.match(/:problem="/g) ?? []).length).toBe(11);
    expect((formSource.match(/@toggle="/g) ?? []).length).toBe(11);
  });

  it("collapses with the open state that the group reports, so that no value is touched by it", () => {
    expect(formSource).toContain("setOpen(");
    const at = formSource.indexOf("function onToggle");
    expect(at).toBeGreaterThan(0);
    const handler = formSource.slice(at, formSource.indexOf("}", at));
    expect(handler).not.toMatch(/\.value\s*=\s*[^=]/); // no setting is assigned there; only the open map changes
  });

  it("flags a group when one of its controls has a value that is not allowed", () => {
    for (const name of ["analysisProblem", "colormapProblem", "imageTypeProblem", "typeGroupProblem", "noteLayoutProblem", "localPeaksProblem", "heldNotesProblem", "imageSmoothingProblem"]) {
      expect(formSource, name).toContain(name);
    }
    expect(formSource).toMatch(/windowError\.value\s*\|\|\s*frameRateError\.value\)/);
  });
});

describe("the groups of the chosen image type (Story 2)", () => {
  it.each(TYPE_IDS)("follow Image type with the controls of %s and no control of another type", async (type) => {
    const groups = groupsOf(await renderType(type));
    const typeGroup = groups[3];
    expect(typeGroup.id).toBe(type);
    expect(typeGroup.controls).toEqual(EXPECTED_GROUPS[type][3][2]);
    expect(groups.filter((g) => TYPE_IDS.includes(g.id))).toHaveLength(1);
  });

  it("has Threshold and Notes first under the title of Contour, then the Wave count", async () => {
    const contour = groupsOf(await renderType("contour"))[3];
    expect(contour.controls).toEqual(["threshold", "notes", "wave-count"]);
    expect(contour.title).toBe("Contour");
  });



  it("keeps the groups of the types in one list, shown by the group model", () => {
    expect(formSource).toContain('TYPE_GROUP_IDS = ["contour", "decay", "decay-exp", "polar-chords", "energy-graphs", "chromatic-decay", "chromatic-wireframe", "polychord", "spirograph", "ripples", "membrane", "music-character", "harmonograph"]');
    for (const removed of ["circleUnit", "circleRadius", "circleResize", "circleMemory", "circleNotes", "blendWidth"]) expect(formSource, removed).not.toContain(removed);
  });


  it.each(TYPE_IDS)("disables nothing because of the image type for %s, only while a job runs", async (type) => {
    const idle = await renderType(type, false);
    for (const tag of idle.match(/<(input|select)[^>]*>/g) ?? []) expect(tag).not.toContain("disabled");
    const busy = await renderType(type, true);
    for (const tag of busy.match(/<(input|select)[^>]*>/g) ?? []) expect(tag).toContain("disabled");
  });

  it("does not grey controls out by image type any more (it hides them)", () => {
    expect(formSource).not.toContain("gridSettingsApply(imageType)");
    expect(formSource).not.toContain("blendWidthApplies(imageType)");
  });

  it("keeps the values of the other types' controls in the form, so that choosing the type again restores them", () => {
    for (const ref of ["threshold", "noteCount", "chromaticRate", "decayRate"]) {
      expect(formSource, ref).toMatch(new RegExp(`const ${ref} = ref`));
    }
    expect(formSource).toContain("threshold: threshold.value");
  });

  it("starts at Contour unless it is given another starting image type", async () => {
    expect(groupsOf(await render())[3].id).toBe("contour");
    expect(formSource).toContain("initialImageType");
  });
});

describe("the gaussian smoothing slider", () => {
  const slider = (html: string) => html.match(/<input id="gaussian"[^>]*>/)?.[0] ?? "";

  it("is a slider from 0 to 5 in steps of one half, starting at 0 with the readout Off, in the Image smoothing group", async () => {
    const html = await render();
    const tag = slider(html);
    expect(tag).toContain('type="range"');
    expect(tag).toContain('min="0"');
    expect(tag).toContain('max="5"');
    expect(tag).toContain('step="0.5"');
    expect(tag).toContain('value="0"');
    expect(html).toMatch(/<output[^>]*for="gaussian"[^>]*>Off<\/output>/);
    expect(html).toMatch(/<label for="gaussian"[^>]*>Gaussian smoothing<\/label>/);
    expect(html).toContain('aria-label="About gaussian smoothing"');
    const group = groupsOf(html).find((g) => g.id === "image-smoothing");
    expect(group?.controls).toEqual(["resolution", "interpolate", "gaussian"]);
  });

  it("is shown for the contour and not for the other pictures", async () => {
    expect(await renderType("contour")).toContain('id="gaussian"');
    for (const type of ["decay", "decay-exp", "polar-chords", "energy-graphs", "chromatic-decay", "rhythm-circles", "chromatic-wireframe"]) expect(await renderType(type), type).not.toContain('id="gaussian"');
  });

  it("is disabled only while a job runs, and its value is sent", async () => {
    expect(slider(await render(false))).not.toContain("disabled");
    expect(slider(await render(true))).toContain("disabled");
    expect(formSource).toMatch(/const gaussian = ref<number>\(DEFAULT_GAUSSIAN\)/);
    expect(formSource).toContain("gaussian: gaussian.value");
    expect(formSource).toContain("gaussianError");
    expect(formSource).toMatch(/const imageSmoothingProblem = computed\([^;]*resolutionError\.value[^;]*interpolateError\.value[^;]*gaussianError\.value/);
    expect(formSource).toMatch(/!gaussianError\.value/); // and Create frames waits for it too
  });
});

describe("the label font", () => {
  it("is the shared label font and size for every label of the form", () => {
    const rule = formSource.match(/\.field-head label\s*\{([^}]*)\}/)?.[1] ?? "";
    expect(rule).toContain("font-family: var(--label-font)");
    expect(rule).toContain("font-size: var(--label-size)");
  });
});

describe("the smoothing groups and the new names (Story 3)", () => {
  it("shows no Data smoothing for any image type and Image smoothing for the grid types only", async () => {
    for (const type of TYPE_IDS) {
      const ids = groupsOf(await renderType(type)).map((g) => g.id);
      expect(ids, type).not.toContain("data-smoothing");
      expect(ids.includes("image-smoothing"), type).toBe(type !== "circles" && type !== "circles_paint");
    }
  });

  it("labels the controls Notes and Oversampling, and has none of the controls of the removed pictures", async () => {
    const contour = await renderType("contour");
    expect(contour).toMatch(/<label for="notes"[^>]*>Notes<\/label>/);
    expect(contour).toMatch(/<label for="resolution"[^>]*>Oversampling<\/label>/);
    expect(contour).toContain('aria-label="About oversampling"');
    for (const type of ["contour", "decay", "chromatic-decay"]) {
      const html = await renderType(type);
      for (const id of ["circle-unit", "circle-radius", "circle-resize", "circle-memory", "circle-notes", "blend-width"]) expect(html, type + id).not.toContain(`id="${id}"`);
    }
  });

  it("shows none of the old names in any rendered label or in the source's labels", async () => {
    const oldLabel = /^(Unit|Size|Circles per frame|Resolution)$/;
    for (const type of TYPE_IDS) {
      const labels = [...(await renderType(type)).matchAll(/<label[^>]*>([^<]*)<\/label>/g)].map((m) => m[1].trim());
      for (const l of labels) expect(l, type).not.toMatch(oldLabel);
    }
    const sourceLabels = [...formSource.matchAll(/<label[^>]*>([^<{]*)<\/label>/g)].map((m) => m[1].trim());
    for (const l of sourceLabels) expect(l).not.toMatch(oldLabel);
    expect(formSource).not.toMatch(/label="(circle unit|circle size|circles per frame|resolution)"/);
  });
});

describe("the Local peaks group (feature 024)", () => {
  const tag = (html: string, id: string) => html.match(new RegExp(`<input id="${id}"[^>]*>`))?.[0] ?? "";

  it("has an unchecked checkbox Beat coloring, a label and an info button", async () => {
    const html = await renderType("contour");
    const box = tag(html, "beat-coloring");
    expect(box).toContain('type="checkbox"');
    expect(box).not.toContain("checked");
    expect(html).toMatch(/<label for="beat-coloring"[^>]*>Beat coloring<\/label>/);
    expect(html).toContain('aria-label="About beat coloring"');
    expect(html).toMatch(/<output[^>]*for="beat-coloring"[^>]*>Off<\/output>/);
  });

  it("has the Minimum distance slider from 100 to 2000 in steps of 50, at 350 ms", async () => {
    const html = await renderType("contour");
    const slider = tag(html, "peak-distance");
    expect(slider).toContain('type="range"');
    for (const part of ['min="100"', 'max="2000"', 'step="50"', 'value="350"']) expect(slider).toContain(part);
    expect(html).toMatch(/<label for="peak-distance"[^>]*>Minimum distance<\/label>/);
    expect(html).toMatch(/<output[^>]*for="peak-distance"[^>]*>350 ms<\/output>/);
    expect(html).toContain('aria-label="About minimum distance"');
  });

  it("has no Prominence control any more: the prominence of the peaks is fixed at 20 percent (feature 040)", async () => {
    for (const type of ["contour", "decay", "chromatic-wireframe", "rhythm-circles"]) {
      const html = await renderType(type);
      expect(html, type).not.toContain("peak-prominence");
      expect(html, type).not.toContain("Prominence");
    }
  });

  it("is shown for Contour, after its group and before Image smoothing, and for no other type", async () => {
    const html = await renderType("contour");
    expect(html).toContain('data-group="local-peaks"');
    expect(html.indexOf('data-group="local-peaks"')).toBeGreaterThan(html.indexOf('data-group="contour"'));
    expect(html.indexOf('data-group="local-peaks"')).toBeLessThan(html.indexOf('data-group="image-smoothing"'));
    for (const type of ["decay", "decay-exp", "polar-chords", "chromatic-decay", "chromatic-wireframe", "rhythm-circles", "energy-graphs"]) {
      const other = await renderType(type);
      expect(other, type).not.toContain('id="beat-coloring"');
      expect(other, type).not.toContain('data-group="local-peaks"');
    }
  });

  it("keeps the values in refs, sends them, checks them and lets an error mark the group and block Create frames", () => {
    expect(formSource).toMatch(/const beatColoring = ref<boolean>\(DEFAULT_BEAT_COLORING\)/);
    expect(formSource).toMatch(/const peakDistance = ref<number>\(DEFAULT_PEAK_DISTANCE\)/);
    for (const part of ["beatColoring: beatColoring.value", "peakDistance: peakDistance.value"]) {
      expect(formSource).toContain(part);
    }
    expect(formSource).not.toMatch(/peakProminence/);
    expect(formSource).toMatch(/const localPeaksProblem = computed\([^;]*peakDistanceError\.value/);
    expect(formSource).toMatch(/!peakDistanceError\.value/);
    expect(formSource).toContain(':problem="localPeaksProblem"');
  });
});

describe("the Note layout dropdown (feature 026)", () => {
  const select = (html: string) => html.match(/<select id="note-layout"[^>]*>[\s\S]*?<\/select>/)?.[0] ?? "";

  it.each(["decay", "decay-exp", "polar-chords"])("is a dropdown of Rows and Spiral with Rows selected, with a label and an info button, for %s", async (type) => {
    const html = await renderType(type);
    expect(options(html, "note-layout")).toEqual(["Rows", "Spiral"]);
    const rows = select(html).match(/<option[^>]*value="rows"[^>]*>/)?.[0] ?? "";
    expect(rows).toContain("selected");
    expect(select(html).match(/<option[^>]*value="spiral"[^>]*>/)?.[0] ?? "").not.toContain("selected");
    expect(html).toMatch(/<label for="note-layout"[^>]*>Note layout<\/label>/);
    expect(html).toContain('aria-label="About note layout"');
  });

  it.each(["contour", "chromatic-decay", "chromatic-wireframe", "energy-graphs", "rhythm-circles"])("is not shown for %s", async (type) => {
    const html = await renderType(type);
    expect(html).not.toContain('id="note-layout"');
    expect(html).not.toContain('data-group="note-layout"');
  });

  it("is in a group of its own after the group of the type and before Local peaks", async () => {
    for (const type of ["decay", "decay-exp", "polar-chords"]) {
      const html = await renderType(type);
      const at = html.indexOf('data-group="note-layout"');
      expect(at, type).toBeGreaterThan(html.indexOf('data-group="image-type"'));
      const peaks = html.indexOf('data-group="local-peaks"') >= 0 ? html.indexOf('data-group="local-peaks"') : html.indexOf('data-group="concentric-peaks"');
      expect(at, type).toBeLessThan(peaks);
    }
  });

  it("keeps the value in a ref, sends it, checks it and lets an error mark the group and block Create frames", () => {
    expect(formSource).toMatch(/const noteLayout = ref<string>\(DEFAULT_NOTE_LAYOUT\)/);
    expect(formSource).toContain("noteLayout: noteLayout.value");
    expect(formSource).toMatch(/const noteLayoutProblem = computed\([^;]*noteLayoutError\.value/);
    expect(formSource).toMatch(/&&\s+!noteLayoutError\.value/); // Create frames waits for it too
    expect(formSource).toContain(':problem="noteLayoutProblem"');
    expect(formSource).toContain("noteLayoutApplies");
  });
});

describe("the page for Decay (feature 027)", () => {
  it("shows Analysis, Colormap, Image type, Decay, Note layout and Local peaks, in this order", async () => {
    const groups = groupsOf(await renderType("decay"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["decay", "Decay", ["decay-rate", "decay-low", "decay-medium", "decay-high", "decay-saturated"]],
      ["held-notes", "Held notes", ["extra-notes"]],
      ["note-layout", "Note layout", ["note-layout"]],
      ["concentric-peaks", "Local peaks", ["peak-distance"]],
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has the Decay rate slider from 0.25 to 4 in steps of 0.25, with a label and an info button", async () => {
    const html = await renderType("decay");
    const slider = html.match(/<input id="decay-rate"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="0.25"');
    expect(slider).toContain('max="4"');
    expect(slider).toContain('step="0.25"');
    expect(html).toMatch(/<label[^>]*for="decay-rate"[^>]*>Decay rate<\/label>/);
    expect(html).toMatch(/<output[^>]*for="decay-rate"[^>]*>1 frame<\/output>/);
  });

  it("has no Beat coloring checkbox and none of the grid controls", async () => {
    const html = await renderType("decay");
    for (const id of ["beat-coloring", "threshold", "notes", "blend-width", "resolution", "interpolate", "gaussian", "circle-unit", "circle-memory"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    expect(html).not.toContain('data-group="image-smoothing"');
    expect(html).not.toContain('data-group="local-peaks"');
  });

  it("does not show the Decay rate for any other type", async () => {
    for (const type of ["tiles", "blended", "contour", "circles", "circles_paint", "concentric"]) {
      expect(await renderType(type), type).not.toContain('id="decay-rate"');
    }
  });

  it("flags the Decay group and blocks the form when the rate is not allowed, and sends the rate", () => {
    expect(formSource).toContain('(inTypeGroup("decay-rate") && !!decayRateError.value)');
    expect(formSource).toContain("!decayRateError.value");
    expect(formSource).toContain("decayRate: isChromaticType(imageType.value) ? chromaticRate.value : decayRate.value"); // the rate of the type: its own value for Chromatic Decay
    expect(formSource).toContain("validateDecayRate(decayRate.value)");
    expect(formSource).toContain("ref<number>(DEFAULT_DECAY_RATE)");
  });
});

describe("the page for Contour: the beat wave (feature 028)", () => {
  it("shows Analysis, Colormap, Image type, Contour, Local peaks and Image smoothing, in this order", async () => {
    const groups = groupsOf(await renderType("contour"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["contour", "Contour", ["threshold", "notes", "wave-count"]],
      ["obj-export", "3D export", ["export-obj"]],
      ["local-peaks", "Local peaks", ["beat-coloring", "peak-distance"]],
      ["image-smoothing", "Image smoothing", ["resolution", "interpolate", "gaussian"]],
    ]);
  });

  it("has the Wave count slider from 2 to 10 in steps of 1 with a label, an info button and a readout in waves", async () => {
    const html = await renderType("contour");
    const slider = html.match(/<input id="wave-count"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="2"');
    expect(slider).toContain('max="10"');
    expect(slider).toContain('step="1"');
    expect(html).toMatch(/<label[^>]*for="wave-count"[^>]*>Wave count<\/label>/);
    expect(html).toMatch(/<output[^>]*for="wave-count"[^>]*>4 waves<\/output>/);
    expect(html).toContain('id="beat-coloring"'); // the checkbox that switches the wave on
  });

  it("does not show the Wave count for any other type", async () => {
    for (const type of ["tiles", "blended", "circles", "circles_paint", "concentric", "decay"]) {
      expect(await renderType(type), type).not.toContain('id="wave-count"');
    }
  });

  it("flags the Contour group and blocks the form when the count is not allowed, keeps the value and sends it", () => {
    expect(formSource).toContain('(inTypeGroup("wave-count") && !!waveCountError.value)');
    expect(formSource).toContain("!waveCountError.value");
    expect(formSource).toContain("waveCount: waveCount.value");
    expect(formSource).toContain("validateWaveCount(waveCount.value)");
    expect(formSource).toContain("ref<number>(DEFAULT_WAVE_COUNT)");
  });
});

describe("the decay amounts, one for each saturation level (feature 027, revised)", () => {
  const LEVELS: [string, string, string][] = [
    ["decay-low", "Low saturation", "0.5 per frame"],
    ["decay-medium", "Medium saturation", "1 per frame"],
    ["decay-high", "High saturation", "2 per frame"],
    ["decay-saturated", "Saturated", "3 per frame"],
  ];

  it.each(LEVELS)("has the %s slider from 0.5 to 3 in steps of 0.5 with its label, an info button and a readout at its default", async (id, label, readout) => {
    const html = await renderType("decay");
    const slider = html.match(new RegExp(`<input[^>]*id="${id}"[^>]*>`))?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="0.5"');
    expect(slider).toContain('max="3"');
    expect(slider).toContain('step="0.5"');
    expect(html).toMatch(new RegExp(`<label[^>]*for="${id}"[^>]*>${label}</label>`));
    expect(html).toMatch(new RegExp(`<output[^>]*for="${id}"[^>]*>${readout}</output>`));
    expect(html).toContain(`aria-label="About ${label.toLowerCase()} decay"`);
  });

  it("calls the categories saturation levels and never lists the points in the page", async () => {
    const html = await renderType("decay");
    for (const word of ["Low saturation", "Medium saturation", "High saturation", "Saturated"]) expect(html).toContain(word);
    for (const text of Object.values(decayAmountHelp)) {
      expect(text).toContain("saturation level");
      expect(text).not.toMatch(/\b\d+ to \d+ points\b|up to \d+ points|above \d+ points|\b64 points\b/);
    }
    expect(decayRateHelp).not.toMatch(/\b\d+ to \d+ points\b|up to \d+ points|above \d+ points|\b64 points\b/);
  });

  it("does not show the amounts for any other type", async () => {
    for (const type of ["tiles", "blended", "contour", "circles", "circles_paint", "concentric"]) {
      const html = await renderType(type);
      for (const [id] of LEVELS) expect(html, type + id).not.toContain(`id="${id}"`);
    }
  });

  it("lays the Decay group out as the rate and the four amounts, the last one alone on its row", async () => {
    const group = groupsOf(await renderType("decay")).find((g) => g.id === "decay");
    expect(group?.controls).toEqual(["decay-rate", "decay-low", "decay-medium", "decay-high", "decay-saturated"]);
  });

  it("keeps the values in one array, checks each by its own level, flags the group, blocks the form and sends all four", () => {
    expect(formSource).toContain("ref<number[]>([...DEFAULT_DECAY_AMOUNTS])");
    expect(formSource).toContain("validateDecayAmount(decayAmounts.value[index], level.name)");
    expect(formSource).toContain("decayAmountErrors.value.every((e) => !e)");
    expect(formSource).toContain('(inTypeGroup("decay-low") && decayAmountErrors.value.some((e) => !!e))');
    for (const [field, index] of [["decayLow", 0], ["decayMedium", 1], ["decayHigh", 2], ["decaySaturated", 3]] as const) {
      expect(formSource).toContain(`${field}: decayAmounts.value[${index}]`);
    }
  });
});

describe("the page for Decay Exp (feature 030)", () => {
  it("shows Analysis, Colormap, Image type, Decay (the rate only), Note layout and Local peaks, in this order", async () => {
    const groups = groupsOf(await renderType("decay-exp"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["decay-exp", "Decay", ["decay-rate"]],
      ["held-notes", "Held notes", ["extra-notes"]],
      ["note-layout", "Note layout", ["note-layout"]],
      ["concentric-peaks", "Local peaks", ["peak-distance"]],
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has the Decay rate slider from 0.25 to 4 in steps of 0.25, as Decay has", async () => {
    const html = await renderType("decay-exp");
    const slider = html.match(/<input id="decay-rate"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="0.25"');
    expect(slider).toContain('max="4"');
    expect(slider).toContain('step="0.25"');
    expect(html).toMatch(/<label[^>]*for="decay-rate"[^>]*>Decay rate<\/label>/);
    expect(html).toMatch(/<output[^>]*for="decay-rate"[^>]*>1 frame<\/output>/);
  });

  it("has none of the four decay amount sliders, no Beat coloring checkbox and none of the grid controls", async () => {
    const html = await renderType("decay-exp");
    for (const id of ["decay-low", "decay-medium", "decay-high", "decay-saturated", "beat-coloring", "threshold", "notes", "blend-width", "resolution", "interpolate", "gaussian", "circle-unit", "circle-memory"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    expect(html).not.toContain('data-group="image-smoothing"');
    expect(html).not.toContain('data-group="local-peaks"');
    expect(html).not.toContain('data-group="decay"');
  });

  it("still shows the four decay amounts for Decay", async () => {
    const html = await renderType("decay");
    for (const id of ["decay-low", "decay-medium", "decay-high", "decay-saturated"]) expect(html, id).toContain(`id="${id}"`);
  });

  it("explains the rate with its own help text, not the one that talks about the saturation levels", () => {
    expect(formSource).toContain("imageType === 'decay-exp' ? decayExpRateHelp : decayRateHelp");
  });

  it("flags the group and blocks the form when the rate is not allowed, through the same check as for Decay", () => {
    expect(formSource).toContain('(inTypeGroup("decay-rate") && !!decayRateError.value)');
  });
});

describe("the page for Polar Chords (feature 032)", () => {
  it("shows Analysis, Colormap, Image type, Polar chords (Notes shown), Note layout and Local peaks, in this order", async () => {
    const groups = groupsOf(await renderType("polar-chords"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["polar-chords", "Polar chords", ["polar-notes"]],
      ["held-notes", "Held notes", ["extra-notes"]],
      ["note-layout", "Note layout", ["note-layout"]],
      ["concentric-peaks", "Local peaks", ["peak-distance"]],
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has the Notes shown slider from 5 to 8 in steps of 1, with a label, a readout and an info button", async () => {
    const html = await renderType("polar-chords");
    const slider = html.match(/<input id="polar-notes"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="5"');
    expect(slider).toContain('max="8"');
    expect(slider).toContain('step="1"');
    expect(html).toMatch(/<label[^>]*for="polar-notes"[^>]*>Notes shown<\/label>/);
    expect(html).toMatch(/<output[^>]*for="polar-notes"[^>]*>5 notes<\/output>/);
    expect(html).toContain('aria-label="About notes shown"');
    expect(html).toContain(polarNotesHelp);
  });

  it("has the Note layout, no Beat coloring checkbox, none of the grid, decay or wave controls and no Image smoothing", async () => {
    const html = await renderType("polar-chords");
    expect(html).toContain('data-group="note-layout"');
    for (const id of ["beat-coloring", "threshold", "notes", "blend-width", "resolution", "interpolate", "gaussian", "circle-unit", "decay-rate", "decay-low", "wave-count"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    for (const group of ["image-smoothing", "local-peaks"]) expect(html).not.toContain(`data-group="${group}"`);
  });

  it("does not show Notes shown for any other type", async () => {
    for (const type of ["tiles", "blended", "contour", "circles", "circles_paint", "concentric", "decay", "decay-exp"]) {
      expect(await renderType(type), type).not.toContain('id="polar-notes"');
    }
  });

  it("flags the group and blocks the form when Notes shown is not allowed, and sends it", () => {
    expect(formSource).toContain('(inTypeGroup("polar-notes") && !!polarNotesError.value)');
    expect(formSource).toContain("!polarNotesError.value");
    expect(formSource).toContain("polarNotes: polarNotes.value");
    expect(formSource).toContain("validatePolarNotes(polarNotes.value)");
    expect(formSource).toContain("ref<number>(DEFAULT_POLAR_NOTES)");
  });
});

describe("the page for Energy graphs (features 034 and 048)", () => {
  it("has none of the controls of the other types and no Data smoothing or Image smoothing", async () => {
    const html = await renderType("energy-graphs");
    for (const id of ["polar-notes", "note-layout", "beat-coloring", "peak-distance", "threshold", "notes", "blend-width", "resolution", "interpolate", "gaussian", "circle-unit", "decay-rate", "wave-count", "smoothing", "smoothing-window"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    for (const group of ["data-smoothing", "image-smoothing", "local-peaks", "concentric-peaks", "note-layout"]) expect(html).not.toContain(`data-group="${group}"`);
  });

  it("is a valid choice: the form is not in a problem state with it", async () => {
    expect(await renderType("energy-graphs")).not.toContain("The image type must be one of");
  });

  it("has no Data smoothing group for any type (feature 043)", async () => {
    for (const type of TYPE_IDS) expect(await renderType(type), type).not.toContain('data-group="data-smoothing"');
  });
});

describe("the page for Chromatic Decay (feature 035)", () => {
  it("shows Analysis, Colormap, Image type, Chromatic Decay (the decay rate) and Local peaks, in this order", async () => {
    const groups = groupsOf(await renderType("chromatic-decay"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["chromatic-decay", "Chromatic Decay", ["threshold", "chromatic-decay-rate"]],
      ["held-notes", "Held notes", ["extra-notes"]],
      ["concentric-peaks", "Local peaks", ["peak-distance"]],
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has the decay rate slider from 1 to 10 in steps of 1, starting at 1, with a label, a readout and an info button", async () => {
    const html = await renderType("chromatic-decay");
    const slider = html.match(/<input id="chromatic-decay-rate"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="1"');
    expect(slider).toContain('max="10"');
    expect(slider).toContain('step="1"');
    expect(slider).toContain('value="1"');
    expect(html).toMatch(/<label[^>]*for="chromatic-decay-rate"[^>]*>Decay rate<\/label>/);
    expect(html).toMatch(/<output[^>]*for="chromatic-decay-rate"[^>]*>1 frame<\/output>/);
    expect(html).toContain('aria-label="About decay rate"');
    expect(html).toContain(chromaticRateHelp);
  });

  it("has none of the controls of the other types and no Note layout or Image smoothing", async () => {
    const html = await renderType("chromatic-decay");
    for (const id of ["decay-rate", "decay-low", "decay-medium", "note-layout", "polar-notes", "beat-coloring", "notes", "blend-width", "resolution", "interpolate", "gaussian", "circle-unit", "wave-count"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    for (const group of ["image-smoothing", "local-peaks", "note-layout"]) expect(html).not.toContain(`data-group="${group}"`);
  });

  it("does not show its control for any other type, and Decay and Decay Exp still show theirs", async () => {
    for (const type of ["tiles", "blended", "contour", "circles", "circles_paint", "concentric", "decay", "decay-exp", "polar-chords", "energy-graphs", "rhythm-circles"]) {
      expect(await renderType(type), type).not.toContain('id="chromatic-decay-rate"');
    }
    expect(await renderType("decay")).toContain('id="decay-rate"');
    expect(await renderType("decay-exp")).toContain('id="decay-rate"');
  });

  it("keeps its own decay rate and sends it as decay_rate only for its type (the other type's value is kept and sent for the others)", () => {
    expect(formSource).toContain("const chromaticRate = ref<number>(DEFAULT_CHROMATIC_RATE)");
    expect(formSource).toContain("decayRate: isChromaticType(imageType.value) ? chromaticRate.value : decayRate.value");
    expect(formSource).toContain("validateChromaticRate(chromaticRate.value)");
    expect(formSource).toMatch(/!decayRateError\.value &&\s+!chromaticRateError\.value &&/); // an invalid rate blocks Create frames
    expect(formSource).toContain('(inTypeGroup("chromatic-decay-rate") && !!chromaticRateError.value)');
    expect(formSource).toContain('"decay-exp", "polar-chords", "energy-graphs", "chromatic-decay", "chromatic-wireframe", "polychord", "spirograph", "ripples", "membrane", "music-character", "harmonograph"]');
  });
});

describe("the Threshold of Chromatic Decay (feature 037)", () => {
  it("has the Threshold slider from 0 to 10 in steps of 1, starting at Off, before the decay rate and the Local peaks", async () => {
    const html = await renderType("chromatic-decay");
    const slider = html.match(/<input id="threshold"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="0"');
    expect(slider).toContain('max="10"');
    expect(slider).toContain('step="1"');
    expect(slider).toContain('value="0"');
    expect(html).toMatch(/<label[^>]*for="threshold"[^>]*>Threshold<\/label>/);
    expect(html).toMatch(/<output[^>]*for="threshold"[^>]*>Off<\/output>/);
    expect(html).toContain('aria-label="About threshold"');
    expect(html).toContain(thresholdHelp);
    expect(html.indexOf('id="threshold"')).toBeLessThan(html.indexOf('id="chromatic-decay-rate"'));
    expect(html.indexOf('id="chromatic-decay-rate"')).toBeLessThan(html.indexOf('for="peak-distance"'));
  });

  it("is the same value and the same control as the other types use, and counts in the problem flag of the group", () => {
    expect(formSource).toContain("(inTypeGroup(\"threshold\") && !!thresholdError.value)");
    expect(formSource).toContain("threshold: threshold.value");
  });

  it("is not shown for the types that did not have it before", async () => {
    for (const type of ["decay", "decay-exp", "polar-chords", "energy-graphs", "rhythm-circles"]) {
      expect(await renderType(type), type).not.toContain('id="threshold"');
    }
    expect(await renderType("contour")).toContain('id="threshold"');
  });
});

describe("the page for Rhythm Circles (features 038, 047 and 055)", () => {
  it("shows Analysis, Colormap, Image type and Local peaks (Minimum distance, no checkbox), in this order: no group of its own since the Vote limit went (feature 055), and no Held notes", async () => {
    const groups = groupsOf(await renderType("rhythm-circles"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["concentric-peaks", "Local peaks", ["peak-distance"]],
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has no Vote limit slider and no Extra notes", async () => {
    const html = await renderType("rhythm-circles");
    expect(html).not.toContain('id="vote-limit"');
    expect(html).not.toContain('id="extra-notes"');
    expect(formSource).not.toContain("voteLimit");
  });

  it("is shown for no other type", async () => {
    for (const type of IMAGE_TYPE_VALUES.filter((t) => t !== "rhythm-circles")) {
      const html = await renderType(type);
      expect(html, type).not.toContain('id="vote-limit"');
      expect(html, type).not.toContain('data-group="rhythm-circles"');
    }
  });

  it("has none of the other controls and no group but those six", async () => {
    const html = await renderType("rhythm-circles");
    for (const id of ["smoothing", "smoothing-window", "threshold", "notes", "resolution", "interpolate", "gaussian", "note-layout", "decay-rate", "chromatic-decay-rate", "polar-notes", "beat-coloring", "blend-width", "wave-count", "circle-unit"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    for (const group of ["data-smoothing", "image-smoothing", "local-peaks", "note-layout", "chromatic-decay"]) expect(html).not.toContain(`data-group="${group}"`);
  });

  it("is a valid choice: the form is not in a problem state with it", async () => {
    expect(await renderType("rhythm-circles")).not.toContain("The image type must be one of");
  });

  it("does not take the Local peaks group away from the types that had it, and gives no Data smoothing group to any type", async () => {
    for (const type of ["decay", "decay-exp", "polar-chords", "chromatic-decay"]) expect(await renderType(type), type).toContain('data-group="concentric-peaks"');
    expect(await renderType("energy-graphs")).not.toContain('data-group="concentric-peaks"');
  });
});

describe("the page for Chromatic Wireframe (feature 039)", () => {
  it("shows Analysis, Colormap, Image type, Chromatic Wireframe (the Threshold and the decay rate) and Local peaks, in this order", async () => {
    const groups = groupsOf(await renderType("chromatic-wireframe"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["chromatic-wireframe", "Chromatic Wireframe", ["threshold", "chromatic-decay-rate"]],
      ["held-notes", "Held notes", ["extra-notes"]],
      ["obj-export", "3D export", ["export-obj"]],
      ["concentric-peaks", "Local peaks", ["peak-distance"]],
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has the decay rate slider of Chromatic Decay, from 1 to 10 in steps of 1, starting at 1, with its help", async () => {
    const html = await renderType("chromatic-wireframe");
    const slider = html.match(/<input id="chromatic-decay-rate"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('min="1"');
    expect(slider).toContain('max="10"');
    expect(slider).toContain('step="1"');
    expect(slider).toContain('value="1"');
    expect(html).toMatch(/<output[^>]*for="chromatic-decay-rate"[^>]*>1 frame<\/output>/);
    expect(html).toContain(chromaticRateHelp);
    expect(html).toContain('id="threshold"');
  });

  it("has none of the controls of the other types and no Note layout or Image smoothing", async () => {
    const html = await renderType("chromatic-wireframe");
    for (const id of ["decay-rate", "decay-low", "note-layout", "polar-notes", "beat-coloring", "notes", "blend-width", "resolution", "interpolate", "gaussian", "circle-unit", "wave-count"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    for (const group of ["image-smoothing", "local-peaks", "note-layout", "chromatic-decay"]) expect(html).not.toContain(`data-group="${group}"`);
  });

  it("sends the rate of Chromatic Decay as decay_rate for its type (the same value as Chromatic Decay)", () => {
    expect(formSource).toContain("decayRate: isChromaticType(imageType.value) ? chromaticRate.value : decayRate.value");
  });
});

describe("the page for Polychord (feature 042)", () => {
  it("shows Analysis, Colormap, Image type, Polychord (the four settings) and Local peaks, in this order", async () => {
    const groups = groupsOf(await renderType("polychord"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["polychord", "Polychord", ["polychord-notes", "polychord-min-copies", "polychord-max-copies", "polychord-rotation"]],
      ["held-notes", "Held notes", ["extra-notes"]],
      ["concentric-peaks", "Local peaks", ["peak-distance"]],
      ["glow-trails", "Glow and trails", ["glow", "trail"]], // feature 051
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has the four sliders with their limits, defaults, readouts and help", async () => {
    const html = await renderType("polychord");
    const tag = (id: string) => html.match(new RegExp(`<input id="${id}"[^>]*>`))?.[0] ?? "";
    for (const [id, min, max, value] of [
      ["polychord-notes", "5", "8", "6"],
      ["polychord-min-copies", "1", "12", "3"],
      ["polychord-max-copies", "1", "12", "12"],
      ["polychord-rotation", "-360", "360", "15"],
    ]) {
      expect(tag(id), id).toContain('type="range"');
      expect(tag(id), id).toContain(`min="${min}"`);
      expect(tag(id), id).toContain(`max="${max}"`);
      expect(tag(id), id).toContain('step="1"');
      expect(tag(id), id).toContain(`value="${value}"`);
    }
    expect(html).toMatch(/<label[^>]*for="polychord-notes"[^>]*>Number of notes<\/label>/);
    expect(html).toMatch(/<label[^>]*for="polychord-min-copies"[^>]*>Copies \(minimum\)<\/label>/);
    expect(html).toMatch(/<label[^>]*for="polychord-max-copies"[^>]*>Copies \(maximum\)<\/label>/);
    expect(html).toMatch(/<label[^>]*for="polychord-rotation"[^>]*>Rotation<\/label>/);
    expect(html).toMatch(/<output[^>]*for="polychord-notes"[^>]*>6 notes<\/output>/);
    expect(html).toMatch(/<output[^>]*for="polychord-min-copies"[^>]*>3 copies<\/output>/);
    expect(html).toMatch(/<output[^>]*for="polychord-max-copies"[^>]*>12 copies<\/output>/);
    expect(html).toMatch(/<output[^>]*for="polychord-rotation"[^>]*>15 degrees\/s<\/output>/);
    for (const help of [polychordNotesHelp, polychordMinCopiesHelp, polychordMaxCopiesHelp, polychordRotationHelp]) expect(html).toContain(help);
  });

  it("has the controls in the order notes, minimum, maximum, rotation, then the Local peaks", async () => {
    const html = await renderType("polychord");
    const at = (id: string) => html.indexOf(`id="${id}"`);
    expect(at("polychord-notes")).toBeLessThan(at("polychord-min-copies"));
    expect(at("polychord-min-copies")).toBeLessThan(at("polychord-max-copies"));
    expect(at("polychord-max-copies")).toBeLessThan(at("polychord-rotation"));
    expect(html.indexOf('for="peak-distance"')).toBeGreaterThan(at("polychord-rotation"));
  });

  it("has none of the controls of the other types and no Note layout or Image smoothing", async () => {
    const html = await renderType("polychord");
    for (const id of ["threshold", "chromatic-decay-rate", "decay-rate", "decay-low", "note-layout", "polar-notes", "beat-coloring", "notes", "resolution", "interpolate", "gaussian", "wave-count"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    for (const group of ["image-smoothing", "local-peaks", "note-layout", "chromatic-decay"]) expect(html).not.toContain(`data-group="${group}"`);
  });

  it("is not shown for the other types", async () => {
    for (const type of ["contour", "decay", "decay-exp", "polar-chords", "energy-graphs", "chromatic-decay", "rhythm-circles", "chromatic-wireframe"]) {
      const html = await renderType(type);
      expect(html, type).not.toContain('id="polychord-notes"');
      expect(html, type).not.toContain('data-group="polychord"');
    }
  });

  it("keeps the four values, checks them, blocks Create frames on a wrong one, and sends them", () => {
    for (const piece of [
      "const polychordNotes = ref<number>(DEFAULT_POLYCHORD_NOTES)",
      "const polychordMinCopies = ref<number>(DEFAULT_POLYCHORD_MIN_COPIES)",
      "const polychordMaxCopies = ref<number>(DEFAULT_POLYCHORD_MAX_COPIES)",
      "const polychordRotation = ref<number>(DEFAULT_POLYCHORD_ROTATION)",
      "validatePolychordNotes(polychordNotes.value)",
      "validatePolychordMinCopies(polychordMinCopies.value)",
      "validatePolychordMaxCopies(polychordMaxCopies.value, polychordMinCopies.value)",
      "validatePolychordRotation(polychordRotation.value)",
      "!polychordNotesError.value",
      "!polychordMinCopiesError.value",
      "!polychordMaxCopiesError.value",
      "!polychordRotationError.value",
      'inTypeGroup("polychord-notes") && !!polychordNotesError.value',
      'inTypeGroup("polychord-min-copies") && !!polychordMinCopiesError.value',
      'inTypeGroup("polychord-max-copies") && !!polychordMaxCopiesError.value',
      'inTypeGroup("polychord-rotation") && !!polychordRotationError.value',
      "polychordNotes: polychordNotes.value",
      "polychordMinCopies: polychordMinCopies.value",
      "polychordMaxCopies: polychordMaxCopies.value",
      "polychordRotation: polychordRotation.value",
    ]) {
      expect(formSource, piece).toContain(piece);
    }
  });
});


describe("the Extra notes (k) control (feature 044)", () => {
  const SEVEN = ["decay", "decay-exp", "polar-chords", "chromatic-decay", "chromatic-wireframe", "polychord", "spirograph"];
  const slider = (html: string) => html.match(/<input id="extra-notes"[^>]*>/)?.[0] ?? "";

  it.each(SEVEN)("is a slider from 1 to the number of notes, starting at 2, with a label and an info button, for %s", async (type) => {
    const html = await renderType(type);
    const tag = slider(html);
    expect(tag).toContain('type="range"');
    expect(tag).toContain('min="1"');
    expect(tag).toContain('step="1"');
    expect(tag).toContain('value="2"');
    expect(html).toContain(">Extra notes (k)</label>");
    expect(html).toContain('aria-label="About extra notes"');
    expect(html).toContain('data-group="held-notes"');
  });

  it("has a maximum that follows the picture: 5 for Decay, Notes shown for Polar Chords, Number of notes for Polychord", async () => {
    expect(slider(await renderType("decay"))).toContain('max="5"');
    expect(slider(await renderType("chromatic-wireframe"))).toContain('max="5"');
    expect(slider(await renderType("polar-chords"))).toContain('max="5"'); // Notes shown starts at 5
    expect(slider(await renderType("polychord"))).toContain('max="6"'); // Number of notes starts at 6
    expect(slider(await renderType("spirograph"))).toContain('max="8"'); // Number of notes starts at 8, and k stops at 8
  });

  it.each(["contour", "energy-graphs", "rhythm-circles"])("is not shown for %s", async (type) => {
    const html = await renderType(type);
    expect(html).not.toContain('id="extra-notes"');
    expect(html).not.toContain('data-group="held-notes"');
  });

  it("is disabled only while a job is running", async () => {
    expect(await renderType("decay")).not.toMatch(/<input id="extra-notes"[^>]*disabled/);
    expect(slider(await renderType("decay", true))).toContain("disabled");
  });

  it("is sent with the settings for every picture, checked against n only for the six", () => {
    const at = formSource.indexOf("function onSubmit");
    expect(formSource.slice(at, formSource.indexOf("</script>", at))).toContain("extraNotes: extraNotes.value");
    expect(formSource).toMatch(/usesHeldNotes\(imageType\.value\) \? validateExtraNotes\(extraNotes\.value, heldCount\.value\) : null/);
    expect(formSource).toMatch(/!extraNotesError\.value/);
  });
});


describe("the Export 3D files control (feature 045)", () => {
  const TWO = ["contour", "chromatic-wireframe"];
  const box = (html: string) => html.match(/<input id="export-obj"[^>]*>/)?.[0] ?? "";

  it.each(TWO)("is an unchecked checkbox with a label, a readout and an info button, in the group 3D export, for %s", async (type) => {
    const html = await renderType(type);
    const tag = box(html);
    expect(tag).toContain('type="checkbox"');
    expect(tag).not.toContain("checked");
    expect(html).toContain(">Export 3D files (.obj)</label>");
    expect(html).toContain('aria-label="About 3D export"');
    expect(html).toContain('data-group="obj-export"');
    expect(html).toContain(">no</output>");
  });

  it.each(["decay", "decay-exp", "polar-chords", "chromatic-decay", "polychord", "energy-graphs", "rhythm-circles"])("is not shown for %s", async (type) => {
    const html = await renderType(type);
    expect(html).not.toContain('id="export-obj"');
    expect(html).not.toContain('data-group="obj-export"');
  });

  it("is disabled only while a job is running", async () => {
    expect(await renderType("contour")).not.toMatch(/<input id="export-obj"[^>]*disabled/);
    expect(box(await renderType("contour", true))).toContain("disabled");
  });

  it("is sent with the settings, true only for the two pictures", () => {
    const at = formSource.indexOf("function onSubmit");
    expect(formSource.slice(at, formSource.indexOf("</script>", at))).toContain("exportObj: usesObjExport(imageType.value) && exportObj.value");
  });
});

describe("the page for Spirograph (feature 046)", () => {
  it("shows Analysis, Colormap, Image type, Spirograph (the three settings), Held notes and Local peaks (Minimum distance), in this order", async () => {
    const groups = groupsOf(await renderType("spirograph"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["spirograph", "Spirograph", ["spirograph-notes", "spirograph-history", "spirograph-fade", "spirograph-loud-inside"]],
      ["held-notes", "Held notes", ["extra-notes"]],
      ["concentric-peaks", "Local peaks", ["peak-distance"]],
      ["glow-trails", "Glow and trails", ["glow", "trail"]], // feature 051
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has the Minimum distance slider of the Local peaks, after the Spirograph settings, with its help", async () => {
    const html = await renderType("spirograph");
    expect(html).toMatch(/<label[^>]*for="peak-distance"[^>]*>Minimum distance<\/label>/);
    expect(html).toContain(peakDistanceHelp);
    expect(html).toContain("Spirograph");
    expect(html.indexOf('id="spirograph-fade"')).toBeLessThan(html.indexOf('for="peak-distance"'));
    expect(html).not.toContain('id="beat-coloring"'); // the checkbox is Contour's
  });

  it("has the two sliders with their limits, defaults, readouts and help", async () => {
    const html = await renderType("spirograph");
    const tag = (id: string) => html.match(new RegExp(`<input id="${id}"[^>]*>`))?.[0] ?? "";
    for (const id of ["spirograph-notes", "spirograph-history"]) {
      expect(tag(id), id).toContain('type="range"');
      expect(tag(id), id).toContain('min="5"');
      expect(tag(id), id).toContain('max="12"');
      expect(tag(id), id).toContain('step="1"');
      expect(tag(id), id).toContain('value="8"');
    }
    expect(html).toMatch(/<label[^>]*for="spirograph-notes"[^>]*>Number of notes<\/label>/);
    expect(html).toMatch(/<label[^>]*for="spirograph-history"[^>]*>History length<\/label>/);
    expect(html).toMatch(/<output[^>]*for="spirograph-notes"[^>]*>8 notes<\/output>/);
    expect(html).toMatch(/<output[^>]*for="spirograph-history"[^>]*>8 frames<\/output>/);
    for (const help of [spirographNotesHelp, spirographHistoryHelp, spirographFadeHelp]) expect(html).toContain(help);
    expect(html.indexOf('id="spirograph-notes"')).toBeLessThan(html.indexOf('id="spirograph-history"'));
    // History fade: a slider from 0.4 to 0.85 in steps of 0.05, default 0.7
    const fade = tag("spirograph-fade");
    for (const piece of ['type="range"', 'min="0.4"', 'max="0.85"', 'step="0.05"', 'value="0.7"']) expect(fade, piece).toContain(piece);
    expect(html).toMatch(/<label[^>]*for="spirograph-fade"[^>]*>History fade<\/label>/);
    expect(html).toMatch(/<output[^>]*for="spirograph-fade"[^>]*>0.7 per frame<\/output>/);
    expect(html.indexOf('id="spirograph-history"')).toBeLessThan(html.indexOf('id="spirograph-fade"'));
    // Loud notes inside: a check box after the fade, off by default, read "outside"
    const inside = tag("spirograph-loud-inside");
    expect(inside).toContain('type="checkbox"');
    expect(inside).not.toContain("checked");
    expect(html).toMatch(/<label[^>]*for="spirograph-loud-inside"[^>]*>Loud notes inside<\/label>/);
    expect(html).toMatch(/<output[^>]*for="spirograph-loud-inside"[^>]*>outside<\/output>/);
    expect(html).toContain(spirographLoudInsideHelp);
    expect(html.indexOf('id="spirograph-fade"')).toBeLessThan(html.indexOf('id="spirograph-loud-inside"'));
    expect(formSource).toContain("spirographLoudInside: spirographLoudInside.value");
  });

  it("has none of the controls of the other types and no Beat coloring, Note layout, 3D export or Image smoothing", async () => {
    const html = await renderType("spirograph");
    for (const id of ["threshold", "chromatic-decay-rate", "decay-rate", "note-layout", "polar-notes", "beat-coloring", "notes", "resolution", "interpolate", "gaussian", "wave-count", "export-obj", "polychord-notes"]) {
      expect(html, id).not.toContain(`id="${id}"`);
    }
    for (const group of ["image-smoothing", "local-peaks", "note-layout", "obj-export"]) expect(html).not.toContain(`data-group="${group}"`);
  });

  it("is not shown for the other types", async () => {
    for (const type of ["contour", "decay", "decay-exp", "polar-chords", "energy-graphs", "chromatic-decay", "rhythm-circles", "chromatic-wireframe", "polychord"]) {
      const html = await renderType(type);
      expect(html, type).not.toContain('id="spirograph-notes"');
      expect(html, type).not.toContain('data-group="spirograph"');
    }
  });

  it("keeps the two values, checks them, blocks Create frames on a wrong one, sends them, and limits k by the notes", () => {
    for (const piece of [
      "const spirographNotes = ref<number>(DEFAULT_SPIROGRAPH_NOTES)",
      "const spirographHistory = ref<number>(DEFAULT_SPIROGRAPH_HISTORY)",
      "const spirographFade = ref<number>(DEFAULT_SPIROGRAPH_FADE)",
      "validateSpirographFade(spirographFade.value)",
      "!spirographFadeError.value",
      'inTypeGroup("spirograph-fade") && !!spirographFadeError.value',
      "spirographFade: spirographFade.value",
      "validateSpirographNotes(spirographNotes.value)",
      "validateSpirographHistory(spirographHistory.value)",
      "!spirographNotesError.value",
      "!spirographHistoryError.value",
      'inTypeGroup("spirograph-notes") && !!spirographNotesError.value',
      'inTypeGroup("spirograph-history") && !!spirographHistoryError.value',
      "spirographNotes: spirographNotes.value",
      "spirographHistory: spirographHistory.value",
      "heldNotesCount(imageType.value, polarNotes.value, polychordNotes.value, spirographNotes.value, ripplesSources.value, membraneSources.value)",
    ]) {
      expect(formSource, piece).toContain(piece);
    }
  });
});

describe("the page for the Harmonograph", () => {
  it("shows Analysis, Colormap, Image type, Harmonograph (Trail buffers, Key half-life, Tone half-life), Local peaks and Background, in this order", async () => {
    const groups = groupsOf(await renderType("harmonograph"));
    expect(groups.map((g) => [g.id, g.controls])).toEqual([
      ["analysis", ["window-size", "frame-rate"]],
      ["colormap", ["colormap"]],
      ["image-type", ["image-type"]],
      ["harmonograph", ["harmonograph-buffers", "key-half-life", "tone-half-life"]],
      ["concentric-peaks", ["peak-distance"]],
      ["background", ["background"]],
    ]);
  });

  it("has the Trail buffers slider from 4 to 8 at 6 and the Tone half-life slider from 1 to 60 at 16, with readouts and info buttons", async () => {
    const html = await renderType("harmonograph");
    const buffers = html.match(/<input id="harmonograph-buffers"[^>]*>/)?.[0] ?? "";
    for (const part of ['type="range"', 'min="4"', 'max="8"', 'step="1"', 'value="6"']) expect(buffers, part).toContain(part);
    const tone = html.match(/<input id="tone-half-life"[^>]*>/)?.[0] ?? "";
    for (const part of ['type="range"', 'min="1"', 'max="60"', 'step="1"', 'value="16"']) expect(tone, part).toContain(part);
    expect(html).toMatch(/<output[^>]*for="harmonograph-buffers"[^>]*>6 buffers<\/output>/);
    expect(html).toMatch(/<output[^>]*for="tone-half-life"[^>]*>16 s<\/output>/);
    expect(html).toContain('aria-label="About trail buffers"');
    expect(html).toContain('aria-label="About tone half-life"');
  });

  it("sends both settings, and an invalid one blocks Create frames and flags the group", () => {
    expect(formSource).toContain("toneHalfLife: toneHalfLife.value,");
    expect(formSource).toContain("harmonographBuffers: harmonographBuffers.value,");
    expect(formSource).toMatch(/!toneHalfLifeError\.value &&\s+!harmonographBuffersError\.value &&/);
    expect(formSource).toContain('(inTypeGroup("tone-half-life") && !!toneHalfLifeError.value)');
    expect(formSource).toContain('(inTypeGroup("harmonograph-buffers") && !!harmonographBuffersError.value)');
  });
});

describe("the page for Energy graphs (feature 048)", () => {
  it("shows Analysis, Colormap, Image type and Energy graphs (the Decay half-life and the Key half-life), in this order", async () => {
    const groups = groupsOf(await renderType("energy-graphs"));
    expect(groups.map((g) => [g.id, g.title, g.controls])).toEqual([
      ["analysis", "Analysis", TOP],
      ["colormap", "Colormap", ["colormap"]],
      ["image-type", "Image type", ["image-type"]],
      ["energy-graphs", "Energy graphs", ["half-life", "key-half-life"]],
      ["background", "Background", ["background"]], // feature 050: last, for every picture but Contour
    ]);
  });

  it("has the Decay half-life slider from 0.25 to 10 in steps of 0.25, starting at 2.5, with its label, readout and help", async () => {
    const html = await renderType("energy-graphs");
    const slider = html.match(/<input id="half-life"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="0.25"');
    expect(slider).toContain('max="10"');
    expect(slider).toContain('step="0.25"');
    expect(slider).toContain('value="2.5"');
    expect(html).toMatch(/<label[^>]*for="half-life"[^>]*>Decay half-life<\/label>/);
    expect(html).toMatch(/<output[^>]*for="half-life"[^>]*>2.5 s<\/output>/);
    expect(html).toContain('aria-label="About decay half-life"');
    expect(html).toContain(halfLifeHelp);
    expect(slider).not.toContain("disabled");
    expect((await renderType("energy-graphs", true)).match(/<input id="half-life"[^>]*>/)?.[0]).toContain("disabled");
  });

  it("keeps the value in a ref, sends it, checks it and lets an error mark the group and block Create frames", () => {
    expect(formSource).toContain("const halfLife = ref<number>(DEFAULT_HALF_LIFE)");
    expect(formSource).toContain("halfLife: halfLife.value");
    expect(formSource).toContain("validateHalfLife(halfLife.value)");
    expect(formSource).toMatch(/!spirographFadeError\.value &&\s+!halfLifeError\.value &&/);
    expect(formSource).toContain('(inTypeGroup("half-life") && !!halfLifeError.value)');
  });

  it("has the Key half-life slider from 1 to 60 in steps of 1, starting at 16, with its label, readout and help (feature 049)", async () => {
    const html = await renderType("energy-graphs");
    const slider = html.match(/<input id="key-half-life"[^>]*>/)?.[0] ?? "";
    expect(slider).toContain('type="range"');
    expect(slider).toContain('min="1"');
    expect(slider).toContain('max="60"');
    expect(slider).toContain('step="1"');
    expect(slider).toContain('value="16"');
    expect(html).toMatch(/<label[^>]*for="key-half-life"[^>]*>Key half-life<\/label>/);
    expect(html).toMatch(/<output[^>]*for="key-half-life"[^>]*>16 s<\/output>/);
    expect(html).toContain('aria-label="About key half-life"');
    expect(html).toContain(keyHalfLifeHelp);
    expect((await renderType("energy-graphs", true)).match(/<input id="key-half-life"[^>]*>/)?.[0]).toContain("disabled");
  });

  it("keeps the Key half-life in a ref, sends it, checks it and lets an error mark the group and block Create frames", () => {
    expect(formSource).toContain("const keyHalfLife = ref<number>(DEFAULT_KEY_HALF_LIFE)");
    expect(formSource).toContain("keyHalfLife: keyHalfLife.value");
    expect(formSource).toContain("validateKeyHalfLife(keyHalfLife.value)");
    expect(formSource).toMatch(/!halfLifeError\.value &&\s+!keyHalfLifeError\.value &&/);
    expect(formSource).toContain('(inTypeGroup("key-half-life") && !!keyHalfLifeError.value)');
  });

  it("is shown for no other type", async () => {
    for (const type of IMAGE_TYPE_VALUES.filter((t) => t !== "energy-graphs")) {
      const html = await renderType(type);
      expect(html, type).not.toContain('id="half-life"');
      if (type !== "harmonograph") expect(html, type).not.toContain('id="key-half-life"');
      expect(html, type).not.toContain('data-group="energy-graphs"');
    }
  });
});

// ---- feature 050: the background color -------------------------------------------------------------------------------------
import { backgroundHelp, glowHelp, trailHelp } from "../utilities/help";

describe("the Background group (feature 050)", () => {
  it("is the last group of every picture but Contour, with the Default background box ticked and no color fields", async () => {
    for (const type of ["decay", "polychord", "energy-graphs", "chromatic-wireframe"]) {
      const html = await renderType(type);
      const groups = groupsOf(html);
      expect(groups[groups.length - 1].id, type).toBe("background");
      const box = html.match(/<input id="background"[^>]*>/)?.[0] ?? "";
      expect(box, type).toContain('type="checkbox"');
      expect(box, type).toContain("checked");
      expect(html, type).not.toContain('id="background-color"'); // the chooser and the text appear only once the box is unticked
      expect(html, type).toContain(backgroundHelp.slice(0, 40));
    }
    const contour = await renderType("contour");
    expect(groupsOf(contour).map((g) => g.id)).not.toContain("background");
    expect(contour).not.toContain('id="background"');
  });

  it("sends default, or the picked color in lowercase, and a bad color blocks Create frames and flags the group", () => {
    expect(formSource).toContain("background: backgroundValue.value");
    expect(formSource).toContain("useDefaultBackground.value || !backgroundApplies.value ? DEFAULT_BACKGROUND : backgroundText.value.toLowerCase()");
    expect(formSource).toMatch(/!colormapError\.value &&\s+!backgroundError\.value &&/);
    expect(formSource).toContain("const backgroundProblem = computed(() => !!backgroundError.value);");
    expect(formSource).toContain('v-if="!useDefaultBackground"');
  });

  it("keeps the picked color in the form while the type and colormap change, and the chooser and the text show the same color", () => {
    expect(formSource).toContain("const useDefaultBackground = ref<boolean>(true);");
    expect(formSource).toContain("const backgroundText = ref<string>(DEFAULT_BACKGROUND_COLOR);");
    expect(formSource).toContain(':value="chooserColor"');
    expect(formSource).toContain('v-model.trim="backgroundText"');
    expect(formSource).toContain("backgroundText.value = (event.target as HTMLInputElement).value;");
  });
});

describe("the Glow and trails group (feature 051)", () => {
  it("is shown for Spirograph and Polychord, before Background, with Glow 50% and a 1 s trail", async () => {
    for (const type of ["spirograph", "polychord"]) {
      const html = await renderType(type);
      const ids = groupsOf(html).map((g) => g.id);
      expect(ids.slice(-2), type).toEqual(["glow-trails", "background"]);
      expect(html.match(/<input id="glow"[^>]*>/)?.[0] ?? "", type).toContain('type="range"');
      expect(html.match(/<input id="trail"[^>]*>/)?.[0] ?? "", type).toContain('type="range"');
      expect(html, type).toContain(">50%</output>");
      expect(html, type).toContain(">1 s</output>");
      expect(html, type).toContain(glowHelp.slice(0, 40));
      expect(html, type).toContain(trailHelp.slice(0, 40));
    }
  });

  it("is hidden for every other picture", async () => {
    for (const type of ["contour", "decay", "energy-graphs", "chromatic-wireframe", "rhythm-circles"]) {
      const html = await renderType(type);
      expect(groupsOf(html).map((g) => g.id), type).not.toContain("glow-trails");
      expect(html, type).not.toContain('id="glow"');
      expect(html, type).not.toContain('id="trail"');
    }
  });

  it("sends both values, and a bad value blocks Create frames and flags the group only for the two pictures", () => {
    expect(formSource).toContain("glow: glow.value,");
    expect(formSource).toContain("trail: trail.value,");
    expect(formSource).toContain("const glow = ref<number>(DEFAULT_GLOW);");
    expect(formSource).toContain("const trail = ref<number>(DEFAULT_TRAIL);");
    expect(formSource).toMatch(/!backgroundError\.value &&\s+!glowError\.value &&\s+!trailError\.value &&/);
    expect(formSource).toContain("const glowError = computed(() => (glowTrailsApply.value ? validateGlow(glow.value) : null));");
    expect(formSource).toContain("const glowTrailsProblem = computed(() => !!(glowError.value || trailError.value));");
  });
});

import { ripplesLifetimeHelp, ripplesSourcesHelp } from "../utilities/help";

describe("the page for Ripples (feature 052)", () => {
  it("has the two sliders in the Ripples group, with their limits, defaults, readouts and help", async () => {
    const html = await renderType("ripples");
    const tag = (id: string) => html.match(new RegExp(`<input id="${id}"[^>]*>`))?.[0] ?? "";
    for (const piece of ['type="range"', 'min="1"', 'max="12"', 'step="1"', 'value="6"']) expect(tag("ripples-sources"), piece).toContain(piece);
    for (const piece of ['type="range"', 'min="1"', 'max="8"', 'step="0.5"', 'value="3"']) expect(tag("ripples-lifetime"), piece).toContain(piece);
    expect(html).toMatch(/<label[^>]*for="ripples-sources"[^>]*>Number of sources<\/label>/);
    expect(html).toMatch(/<label[^>]*for="ripples-lifetime"[^>]*>Ring lifetime<\/label>/);
    expect(html).toMatch(/<output[^>]*for="ripples-sources"[^>]*>6 notes<\/output>/);
    expect(html).toMatch(/<output[^>]*for="ripples-lifetime"[^>]*>3 s<\/output>/);
    for (const help of [ripplesSourcesHelp, ripplesLifetimeHelp]) expect(html).toContain(help);
    expect(html).toContain('data-group="ripples"');
    expect(html).toContain('data-group="held-notes"');
  });

  it("has no Local peaks, Background or Glow and trails, and the sliders are not shown for the other types", async () => {
    const html = await renderType("ripples");
    for (const group of ["concentric-peaks", "local-peaks", "background", "glow-trails", "image-smoothing"]) expect(html, group).not.toContain(`data-group="${group}"`);
    for (const type of ["contour", "spirograph", "polychord"]) expect(await renderType(type), type).not.toContain('id="ripples-sources"');
  });

  it("keeps the two values, checks them, blocks Create frames on a wrong one, sends them, and limits k by the sources", () => {
    for (const piece of [
      "const ripplesSources = ref<number>(DEFAULT_RIPPLES_SOURCES)",
      "const ripplesLifetime = ref<number>(DEFAULT_RIPPLES_LIFETIME)",
      "validateRipplesSources(ripplesSources.value)",
      "validateRipplesLifetime(ripplesLifetime.value)",
      "!ripplesSourcesError.value",
      "!ripplesLifetimeError.value",
      'inTypeGroup("ripples-sources") && !!ripplesSourcesError.value',
      'inTypeGroup("ripples-lifetime") && !!ripplesLifetimeError.value',
      "ripplesSources: ripplesSources.value",
      "ripplesLifetime: ripplesLifetime.value",
    ]) {
      expect(formSource, piece).toContain(piece);
    }
  });
});

import { membraneLifetimeHelp, membraneSourcesHelp, membraneSpreadHelp } from "../utilities/help";

describe("the page for Membrane (feature 053)", () => {
  it("has the three sliders in the Membrane group, with their limits, defaults, readouts and help", async () => {
    const html = await renderType("membrane");
    const tag = (id: string) => html.match(new RegExp(`<input[^>]*id="${id}"[^>]*>`))?.[0] ?? "";
    for (const piece of ['type="range"', 'min="1"', 'max="12"', 'step="1"', 'value="6"']) expect(tag("membrane-sources"), piece).toContain(piece);
    for (const piece of ['type="range"', 'min="1"', 'max="8"', 'step="0.5"', 'value="3"']) expect(tag("membrane-lifetime"), piece).toContain(piece);
    for (const piece of ['type="range"', 'min="0.02"', 'max="0.3"', 'step="0.01"', 'value="0.1"']) expect(tag("membrane-spread"), piece).toContain(piece);
    expect(html).toMatch(/<label[^>]*for="membrane-spread"[^>]*>Spread<\/label>/);
    expect(html).toMatch(/<output[^>]*for="membrane-sources"[^>]*>6 notes<\/output>/);
    expect(html).toMatch(/<output[^>]*for="membrane-lifetime"[^>]*>3 s<\/output>/);
    expect(html).toMatch(/<output[^>]*for="membrane-spread"[^>]*>10%<\/output>/);
    for (const help of [membraneSourcesHelp, membraneLifetimeHelp, membraneSpreadHelp]) expect(html).toContain(help);
    expect(html).toContain('data-group="membrane"');
    expect(html).toContain('data-group="held-notes"');
  });

  it("has no Local peaks, Background or Glow and trails, no Ripples sliders, and its sliders are not shown for the other types", async () => {
    const html = await renderType("membrane");
    for (const group of ["concentric-peaks", "local-peaks", "background", "glow-trails", "image-smoothing", "ripples"]) expect(html, group).not.toContain(`data-group="${group}"`);
    expect(html).not.toContain('id="ripples-sources"');
    for (const type of ["contour", "ripples", "spirograph"]) expect(await renderType(type), type).not.toContain('id="membrane-sources"');
  });

  it("keeps the three values, checks them, blocks Create frames on a wrong one, sends them, and limits k by the sources", () => {
    for (const piece of [
      "const membraneSources = ref<number>(DEFAULT_MEMBRANE_SOURCES)",
      "const membraneLifetime = ref<number>(DEFAULT_MEMBRANE_LIFETIME)",
      "const membraneSpread = ref<number>(DEFAULT_MEMBRANE_SPREAD)",
      "validateMembraneSpread(membraneSpread.value)",
      "!membraneSourcesError.value",
      "!membraneLifetimeError.value",
      "!membraneSpreadError.value",
      'inTypeGroup("membrane-spread") && !!membraneSpreadError.value',
      "membraneSources: membraneSources.value",
      "membraneLifetime: membraneLifetime.value",
      "membraneSpread: membraneSpread.value",
    ]) {
      expect(formSource, piece).toContain(piece);
    }
  });
});

import { musicCharacterResponseHelp } from "../utilities/help";

describe("the page for Music Character (feature 054)", () => {
  it("has the Response time slider in the Music Character group, with its limits, default, readout and help, and the Background group", async () => {
    const html = await renderType("music-character");
    const tag = html.match(/<input[^>]*id="music-character-response"[^>]*>/)?.[0] ?? "";
    for (const piece of ['type="range"', 'min="1"', 'max="15"', 'step="1"', 'value="4"']) expect(tag, piece).toContain(piece);
    expect(html).toMatch(/<label[^>]*for="music-character-response"[^>]*>Response time<\/label>/);
    expect(html).toMatch(/<output[^>]*for="music-character-response"[^>]*>4 s<\/output>/);
    expect(html).toContain(musicCharacterResponseHelp);
    expect(html).toContain('data-group="music-character"');
    expect(html).toContain('data-group="background"');
  });

  it("has no Held notes, Local peaks or Glow and trails, and its slider is not shown for the other types", async () => {
    const html = await renderType("music-character");
    for (const group of ["held-notes", "concentric-peaks", "local-peaks", "glow-trails", "image-smoothing", "membrane"]) expect(html, group).not.toContain(`data-group="${group}"`);
    for (const type of ["contour", "membrane", "rhythm-circles"]) expect(await renderType(type), type).not.toContain('id="music-character-response"');
  });

  it("keeps the value, checks it, blocks Create frames on a wrong one and sends it", () => {
    for (const piece of [
      "const musicCharacterResponse = ref<number>(DEFAULT_MUSIC_CHARACTER_RESPONSE)",
      "validateMusicCharacterResponse(musicCharacterResponse.value)",
      "!musicCharacterResponseError.value",
      'inTypeGroup("music-character-response") && !!musicCharacterResponseError.value',
      "musicCharacterResponse: musicCharacterResponse.value",
    ]) {
      expect(formSource, piece).toContain(piece);
    }
  });
});
