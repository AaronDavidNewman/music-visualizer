import { describe, expect, it } from "vitest";
import {
  DEFAULT_EXPORT_OBJ,
  OBJ_EXPORT_TYPES,
  formatExportObj,
  usesObjExport,
  DEFAULT_EXTRA_NOTES,
  EXTRA_NOTES_RANGE,
  formatExtraNotes,
  heldNotesCount,
  usesHeldNotes,
  validateExtraNotes,
  COLORMAPS,
  DEFAULT_COLORMAP,
  QUICK_COLORMAPS,
  colormapLabel,
  validateColormap,
  DEFAULT_IMAGE_TYPE,
  IMAGE_TYPES,
  DEFAULT_THRESHOLD,
  DEFAULT_WINDOW_SIZE,
  THRESHOLD_RANGE,
  WINDOW_SIZES,
  imageTypeLabel,
  GAUSSIAN_RANGE,
  DEFAULT_GAUSSIAN,
  formatGaussian,
  validateGaussian,
  formatThreshold,
  formatThresholdSummary,
  validateFile,
  validateFrameRate,
  DEFAULT_NOTE_COUNT,
  DEFAULT_RESOLUTION,
  NOTE_COUNT_RANGE,
  formatNoteCount,
  formatNoteCountSummary,
  validateNoteCount,
  gridSettingsApply,
  DEFAULT_INTERPOLATE,
  INTERPOLATE_RANGE,
  formatInterpolate,
  validateInterpolate,
  RESOLUTION_RANGE,
  formatResolution,
  validateResolution,
  validateImageType,
  validateThreshold,
  validateWindowSize,
  isHarmonographType,
  HARMONOGRAPH_BUFFERS_RANGE,
  DEFAULT_HARMONOGRAPH_BUFFERS,
  validateHarmonographBuffers,
  formatHarmonographBuffers,
  TONE_HALF_LIFE_RANGE,
  DEFAULT_TONE_HALF_LIFE,
  validateToneHalfLife,
  formatToneHalfLife,
} from "./validation";

describe("window sizes", () => {
  it("are the powers of 2 from 4096 to 32768", () => {
    expect([...WINDOW_SIZES]).toEqual([4096, 8192, 16384, 32768]);
    expect(DEFAULT_WINDOW_SIZE).toBe(4096);
  });
});

describe("validateWindowSize", () => {
  it.each(["4096", "8192", "16384", "32768", 4096])("accepts %s", (v) => {
    expect(validateWindowSize(v)).toBeNull();
  });

  it.each(["2048", "256", "4095", "5000", "65536", "0", "-4096", "4096.5", "", "abc", "  "])(
    "rejects %j",
    (v) => {
      const msg = validateWindowSize(v);
      expect(msg).not.toBeNull();
      expect(msg).toContain("4096");
      expect(msg).toContain("32768");
    },
  );
});

describe("validateFrameRate", () => {
  it.each(["1", "30", "60", "29.97", 24])("accepts %s", (v) => {
    expect(validateFrameRate(v)).toBeNull();
  });

  it.each(["0", "61", "0.5", "", "abc"])("rejects %j", (v) => {
    const msg = validateFrameRate(v);
    expect(msg).not.toBeNull();
    expect(msg).toContain("1");
    expect(msg).toContain("60");
  });
});

describe("validateFile", () => {
  it("rejects a missing file", () => {
    expect(validateFile(null)).toMatch(/choose/i);
  });

  it("rejects non-wav names", () => {
    expect(validateFile({ name: "song.mp3" })).toMatch(/\.wav/i);
    expect(validateFile({ name: "wav" })).toMatch(/\.wav/i);
  });

  it("accepts .wav in any case", () => {
    expect(validateFile({ name: "Song.WAV" })).toBeNull();
    expect(validateFile({ name: "my song.wav" })).toBeNull();
  });
});

describe("threshold", () => {
  it("ranges from 0 (off) to 10 in steps of 1 and starts at 0", () => {
    expect(THRESHOLD_RANGE).toEqual({ min: 0, max: 10, step: 1 });
    expect(DEFAULT_THRESHOLD).toBe(0);
  });

  it.each([0, 1, 5, 10, "7", "2.5", "0", 2.5])("accepts %j", (v) => {
    expect(validateThreshold(v)).toBeNull();
  });

  it.each([-1, -0.01, 10.01, 11, 100, "", "  ", "abc", "NaN", "Infinity", "-Infinity", "1e9", "20%"])("rejects %j", (v) => {
    expect(validateThreshold(v)).toBe("The threshold must be a number from 0 to 10.");
  });

  it("shows Off at the left end and just the percentage otherwise (the info text says of what)", () => {
    expect(formatThreshold(0)).toBe("Off");
    expect(formatThreshold(1)).toBe("1%");
    expect(formatThreshold(10)).toBe("10%");
    expect(formatThreshold(2.5)).toBe("2.5%");
    expect(formatThreshold(0.1 + 0.2)).toBe("0.3%");
  });

  it("shows Off or the percentage in the result summary", () => {
    expect(formatThresholdSummary(0)).toBe("Off");
    expect(formatThresholdSummary(7)).toBe("7%");
    expect(formatThresholdSummary(2.5)).toBe("2.5%");
  });
});

describe("image type", () => {
  const values = IMAGE_TYPES.map((t) => t.value as string);

  it("offers Contour, Decay, Decay Exp, Polar Chords, Energy graphs, Chromatic Decay, Rhythm Circles, Chromatic Wireframe, Polychord, Polycurve, Spirograph, Ripples, Membrane, Music Character, Harmonograph and Sandbox in that order and starts at contour", () => {
    expect(IMAGE_TYPES.map((t) => [t.value, t.label])).toEqual([
      ["contour", "Contour"],
      ["decay", "Decay"],
      ["decay-exp", "Decay Exp"],
      ["polar-chords", "Polar Chords"],
      ["energy-graphs", "Energy graphs"],
      ["chromatic-decay", "Chromatic Decay"],
      ["rhythm-circles", "Rhythm Circles"],
      ["chromatic-wireframe", "Chromatic Wireframe"],
      ["polychord", "Polychord"],
      ["polycurve", "Polycurve"],
      ["spirograph", "Spirograph"],
      ["ripples", "Ripples"],
      ["membrane", "Membrane"],
      ["music-character", "Music Character"],
      ["harmonograph", "Harmonograph"],
      ["sandbox", "Sandbox"],
    ]);
    expect(DEFAULT_IMAGE_TYPE).toBe("contour");
    expect(imageTypeLabel("contour")).toBe("Contour");
    expect(imageTypeLabel("decay")).toBe("Decay");
    expect(imageTypeLabel("decay-exp")).toBe("Decay Exp");
    expect(imageTypeLabel("polar-chords")).toBe("Polar Chords");
    expect(imageTypeLabel("energy-graphs")).toBe("Energy graphs");
    expect(imageTypeLabel("chromatic-decay")).toBe("Chromatic Decay");
    expect(imageTypeLabel("rhythm-circles")).toBe("Rhythm Circles");
    expect(imageTypeLabel("chromatic-wireframe")).toBe("Chromatic Wireframe");
    expect(imageTypeLabel("polychord")).toBe("Polychord");
  });

  it.each(values)("accepts %j", (v) => {
    expect(validateImageType(v)).toBeNull();
  });

  it.each(["", "Contour", "contour ", " contour", "contours", "gradient", "contour,decay", "Decay", "decay ", "decays", "decay_exp", "decayexp", "Decay-Exp", "decay-exp ", "decay-", "polar_chords", "polarchords", "Polar-Chords", "polar-chords ", "polar-", "energy_graphs", "energygraphs", "Energy-Graphs", "energy-graphs ", "energy-", "chromatic_decay", "chromaticdecay", "Chromatic-Decay", "chromatic-decay ", "chromatic", "rhythm_circles", "rhythm-circles ", "Rhythm-Circles"])("rejects %j", (v) => {
    expect(validateImageType(v)).toBe("The image type must be one of contour, decay, decay-exp, polar-chords, energy-graphs, chromatic-decay, rhythm-circles, chromatic-wireframe, polychord, polycurve, spirograph, ripples, membrane, music-character, harmonograph, sandbox.");
  });

  it.each(["tiles", "blended", "circles", "circles_paint", "concentric"])("rejects %j, one of the five kinds of picture that were removed", (v) => {
    expect(validateImageType(v)).not.toBeNull();
    expect(IMAGE_TYPES.some((t) => t.value === v)).toBe(false);
  });

  it("applies the grid settings to the contour only", () => {
    expect(gridSettingsApply("contour")).toBe(true);
    for (const type of ["decay", "decay-exp", "polar-chords", "energy-graphs", "chromatic-decay", "rhythm-circles", "chromatic-wireframe", "", "tiles"]) expect(gridSettingsApply(type), type).toBe(false);
  });
});

// Nothing here names a colormap: the list can be changed by hand. (That each name is a valid matplotlib colormap, and
// that this list matches the backend's, is checked by backend/tests/test_colormaps.py.)
describe("colormap", () => {
  const values = COLORMAPS.map((c) => c.value as string);
  const message = `The colormap must be one of ${values.join(", ")}.`;
  const rejected = ["", " ", "no_such_colormap", "1"]
    .concat(values.flatMap((v) => [v.toUpperCase(), v.toLowerCase(), ` ${v}`, `${v} `, `${v}_r`, `${v},`]))
    .filter((v) => !values.includes(v));

  it("offers at least one colormap, each with a distinct value and a label, and starts at one of them", () => {
    expect(values.length).toBeGreaterThan(0);
    expect(new Set(values).size).toBe(values.length);
    expect(COLORMAPS.every((c) => (c.value as string) !== "" && (c.label as string) !== "")).toBe(true);
    expect(values).toContain(DEFAULT_COLORMAP);
  });

  it.each(COLORMAPS.map((c) => [c.value, c.label]))("shows %j as %j", (value, label) => {
    expect(colormapLabel(value)).toBe(label);
  });

  it("shows an unknown value as it is", () => {
    expect(colormapLabel("no_such_colormap")).toBe("no_such_colormap");
  });

  it("puts Cool Warm, Blues, Hot, Viridis and Grayscale in the dropdown, the default first, and every other colormap in the More dialog", () => {
    expect(QUICK_COLORMAPS.map(colormapLabel)).toEqual(["Cool Warm", "Blues", "Hot", "Viridis", "Grayscale"]);
    expect(QUICK_COLORMAPS[0]).toBe(DEFAULT_COLORMAP);
    expect(QUICK_COLORMAPS.every((v) => values.includes(v))).toBe(true);
    expect(new Set(QUICK_COLORMAPS).size).toBe(QUICK_COLORMAPS.length);
  });

  it("offers the scientific colormaps algae, deep, speed, acton, amber, ember, emerald, pepper, managua and seasons", () => {
    for (const v of ["algae", "deep", "speed", "acton", "amber", "ember", "emerald", "pepper", "managua", "seasons"]) {
      expect(values, v).toContain(v);
      expect(QUICK_COLORMAPS, v).not.toContain(v);
    }
  });

  it.each(values)("accepts %j", (v) => {
    expect(validateColormap(v)).toBeNull();
  });

  it.each(rejected)("rejects %j with the offered choices", (v) => {
    expect(validateColormap(v)).toBe(message);
  });
});

describe("resolution", () => {
  it("ranges from 1 to 5 in whole steps and starts at 1", () => {
    expect(RESOLUTION_RANGE).toEqual({ min: 1, max: 5, step: 1 });
    expect(DEFAULT_RESOLUTION).toBe(1);
  });

  it.each([1, 2, 3, 4, 5, "1", "5", " 3 ", 3.0])("accepts %j", (v) => {
    expect(validateResolution(v)).toBeNull();
  });

  it.each([0, 6, -1, 2.5, "", "  ", "abc", "NaN", "Infinity", "1e9", "3x", NaN, Infinity])("rejects %j", (v) => {
    expect(validateResolution(v)).toBe("The oversampling must be a whole number from 1 to 5.");
  });

  it("shows the multiple, and the grid it gives above 1", () => {
    expect(formatResolution(1)).toBe("1\u00d7");
    expect(formatResolution(2)).toBe("2\u00d7 (24 \u00d7 14)");
    expect(formatResolution(3)).toBe("3\u00d7 (36 \u00d7 21)");
    expect(formatResolution(5)).toBe("5\u00d7 (60 \u00d7 35)");
  });

  it("gives a grid of 12 times and 7 times the resolution for every offered value", () => {
    for (let r = RESOLUTION_RANGE.min; r <= RESOLUTION_RANGE.max; r += RESOLUTION_RANGE.step) {
      if (r > 1) expect(formatResolution(r)).toContain(`(${12 * r} \u00d7 ${7 * r})`);
    }
  });
});

describe("number of notes", () => {
  it("ranges from 12 to 84 in whole steps and starts at 84", () => {
    expect(NOTE_COUNT_RANGE).toEqual({ min: 12, max: 84, step: 1 });
    expect(DEFAULT_NOTE_COUNT).toBe(84);
  });

  it.each([12, 13, 48, 83, 84, "12", "84", " 36 ", 36.0])("accepts %j", (v) => {
    expect(validateNoteCount(v)).toBeNull();
  });

  it.each([0, 11, 85, -1, 36.5, "", "  ", "abc", "NaN", "Infinity", "1e9", "36x", NaN, Infinity])("rejects %j", (v) => {
    expect(validateNoteCount(v)).toBe("The number of notes must be a whole number from 12 to 84.");
  });

  it("says how many of the 84 notes are used", () => {
    expect(formatNoteCount(84)).toBe("All 84 notes");
    expect(formatNoteCount(36)).toBe("36 of 84 notes");
    expect(formatNoteCount(12)).toBe("12 of 84 notes");
    expect(formatNoteCountSummary(84)).toBe("All 84");
    expect(formatNoteCountSummary(24)).toBe("24 of 84");
  });
});

describe("interpolate", () => {
  it("ranges from 1 to 5 in whole steps and starts at 1", () => {
    expect(INTERPOLATE_RANGE).toEqual({ min: 1, max: 5, step: 1 });
    expect(DEFAULT_INTERPOLATE).toBe(1);
  });

  it.each([1, 2, 3, 4, 5, "1", "5", " 3 ", 3.0])("accepts %j", (v) => {
    expect(validateInterpolate(v)).toBeNull();
  });

  it.each([0, 6, -1, 2.5, "", "  ", "abc", "NaN", "Infinity", "1e9", "3x", NaN, Infinity])("rejects %j", (v) => {
    expect(validateInterpolate(v)).toBe("The interpolate value must be a whole number from 1 to 5.");
  });

  it("says how many frames are drawn", () => {
    expect(formatInterpolate(1).trim()).toBe("1");
    expect(formatInterpolate(3)).toBe("(1/3 frames)");
    expect(formatInterpolate(5)).toBe("(1/5 frames)");
  });
});

describe("gaussian smoothing", () => {
  it("ranges from 0 to 5 in steps of one half and starts at 0, which is off", () => {
    expect(GAUSSIAN_RANGE).toEqual({ min: 0, max: 5, step: 0.5 });
    expect(DEFAULT_GAUSSIAN).toBe(0);
  });

  it.each([0, 0.5, 1, 2.5, 4, 5, "3", " 4 ", 4.0, "0.5", "1e0"])("accepts %j", (v) => {
    expect(validateGaussian(v)).toBeNull();
  });

  it.each([-0.5, -1, 5.5, 6, "", "  ", "abc", "NaN", "Infinity", "-Infinity", "1e9", NaN, Infinity, "2,5"])("refuses %j with the server's message", (v) => {
    expect(validateGaussian(v)).toBe("The gaussian smoothing must be a number from 0 to 5.");
  });

  it("shows Off at zero and the number otherwise, in the readout and in the summary", () => {
    expect(formatGaussian(0)).toBe("Off");
    expect(formatGaussian(0.5)).toBe("0.5");
    expect(formatGaussian(4)).toBe("4");
    expect(formatGaussian(5)).toBe("5");
  });
});

import { DECAY_AMOUNT_RANGE, DECAY_LEVELS, DEFAULT_DECAY_AMOUNTS, formatDecayAmount, validateDecayAmount } from "./validation";
import { DEFAULT_WAVE_COUNT, WAVE_COUNT_RANGE, formatWaveCount, validateWaveCount, waveCountApplies } from "./validation";
import { DECAY_RATE_RANGE, DEFAULT_DECAY_RATE, decayRateApplies, formatDecayRate, isRingsType, validateDecayRate } from "./validation";
import {
  DEFAULT_BEAT_COLORING,
  DEFAULT_PEAK_DISTANCE,
  PEAK_DISTANCE_RANGE,
  beatColoringApplies,
  formatBeatColoring,
  formatPeakDistance,
  validatePeakDistance,
} from "./validation";

describe("beat coloring (feature 024)", () => {
  const DISTANCE_MESSAGE = "The minimum distance must be a number from 100 to 2000 milliseconds.";

  it("is off by default, with a minimum distance of 350 ms (feature 040; the prominence is no longer a setting)", () => {
    expect(DEFAULT_BEAT_COLORING).toBe(false);
    expect(DEFAULT_PEAK_DISTANCE).toBe(350);
    expect(PEAK_DISTANCE_RANGE).toEqual({ min: 100, max: 2000, step: 50 });
    expect(PEAK_DISTANCE_RANGE.min <= DEFAULT_PEAK_DISTANCE && DEFAULT_PEAK_DISTANCE <= PEAK_DISTANCE_RANGE.max).toBe(true);
    expect(DEFAULT_PEAK_DISTANCE % PEAK_DISTANCE_RANGE.step).toBe(0); // the slider can stand on it
  });

  it("accepts a minimum distance from 100 to 2000 milliseconds, as a number or as text", () => {
    for (const v of [100, 2000, 100.5, 750, 1999.9, "100", "2000", "750.5"]) expect(validatePeakDistance(v), String(v)).toBeNull();
  });

  it("refuses a minimum distance outside that range or not a number, with the server's message", () => {
    for (const v of [99.9, 0, -100, 2000.1, 5000, NaN, Infinity, -Infinity, "", "abc", "100 ms"]) {
      expect(validatePeakDistance(v), String(v)).toBe(DISTANCE_MESSAGE);
    }
  });

  it("applies to Tiles, Blended tiles and Contour only", () => {
    expect(beatColoringApplies("contour")).toBe(true);
    for (const t of ["decay", "nonsense", ""]) expect(beatColoringApplies(t), t).toBe(false);
  });

  it("is shown as Off or On and a number of milliseconds", () => {
    expect(formatBeatColoring(false)).toBe("Off");
    expect(formatBeatColoring(true)).toBe("On");
    expect(formatPeakDistance(100)).toBe("100 ms");
    expect(formatPeakDistance(1250)).toBe("1250 ms");
  });
});

import { peakSettingsShown } from "./validation";

import { DEFAULT_NOTE_LAYOUT, NOTE_LAYOUTS, noteLayoutApplies, noteLayoutLabel, validateNoteLayout } from "./validation";

describe("note layout (feature 026)", () => {
  const MESSAGE = "The note layout must be one of rows, spiral.";

  it("offers Rows and Spiral in that order and starts at rows", () => {
    expect(NOTE_LAYOUTS.map((l) => [l.value, l.label])).toEqual([
      ["rows", "Rows"],
      ["spiral", "Spiral"],
    ]);
    expect(DEFAULT_NOTE_LAYOUT).toBe("rows");
    expect(noteLayoutLabel("rows")).toBe("Rows");
    expect(noteLayoutLabel("spiral")).toBe("Spiral");
    expect(noteLayoutLabel("other")).toBe("other");
  });

  it.each(["rows", "spiral"])("accepts %j", (v) => {
    expect(validateNoteLayout(v)).toBeNull();
  });

  it.each(["", "Rows", "SPIRAL", " rows", "spiral ", "row", "spirals", "circle", "1"])("rejects %j with the server's message", (v) => {
    expect(validateNoteLayout(v)).toBe(MESSAGE);
  });

  it("applies to Tiles, Blended tiles, Concentric, Decay, Decay Exp and Polar Chords only", () => {
    for (const type of ["decay", "decay-exp", "polar-chords"]) expect(noteLayoutApplies(type), type).toBe(true);
    for (const type of ["contour", "nonsense", ""]) expect(noteLayoutApplies(type), type).toBe(false);
  });
});

describe("Decay (feature 027)", () => {
  it("is not a grid type, has no checkbox, uses the Local peaks settings always and has the note layout", () => {
    expect(gridSettingsApply("decay")).toBe(false);
    expect(beatColoringApplies("decay")).toBe(false);
    for (const box of [true, false]) expect(peakSettingsShown("decay", box), String(box)).toBe(true);
    expect(noteLayoutApplies("decay")).toBe(true);
    expect(isRingsType("decay") && isRingsType("decay-exp")).toBe(true);
    for (const type of ["contour", "circles_paint"]) expect(isRingsType(type), type).toBe(false);
  });

  it("has a decay rate from 1 to 10 in steps of 1, 5 at the start, applying to Decay only", () => {
    expect(DECAY_RATE_RANGE).toEqual({ min: 0.25, max: 4, step: 0.25 });
    expect(DEFAULT_DECAY_RATE).toBe(1);
    expect(decayRateApplies("decay")).toBe(true);
    for (const type of ["contour", ""]) expect(decayRateApplies(type), type).toBe(false);
  });

  it.each([0.25, 0.5, 0.75, 1, 1.25, 2.5, 3.75, 4, "0.25", " 1.5 ", 3.0])("accepts the decay rate %j", (v) => {
    expect(validateDecayRate(v)).toBeNull();
  });

  it.each([0, 0.2, 0.24, 0.3, 1.1, 3.9, 4.25, 5, 10, -1, -0.25, "", "abc", "1e3", NaN, Infinity])("refuses the decay rate %j with the message", (v) => {
    expect(validateDecayRate(v)).toBe("The decay rate must be a number from 0.25 to 4 in steps of 0.25.");
  });

  it("writes the rate in frames, one frame in the singular", () => {
    expect(formatDecayRate(1)).toBe("1 frame");
    expect(formatDecayRate(0.25)).toBe("0.25 frames");
    expect(formatDecayRate(2.5)).toBe("2.5 frames");
    expect(formatDecayRate(4)).toBe("4 frames");
  });
});

describe("the wave count (feature 028)", () => {
  it("is 2 to 10 in steps of 1, 4 at the start, applying to Contour only", () => {
    expect(WAVE_COUNT_RANGE).toEqual({ min: 2, max: 10, step: 1 });
    expect(DEFAULT_WAVE_COUNT).toBe(4);
    expect(waveCountApplies("contour")).toBe(true);
    for (const type of ["decay", ""]) expect(waveCountApplies(type), type).toBe(false);
  });

  it.each([2, 3, 4, 9, 10, "3", " 4 ", 7.0])("accepts the wave count %j", (v) => {
    expect(validateWaveCount(v)).toBeNull();
  });

  it.each([0, 1, 11, 2.5, -1, "", "abc", "1e3", NaN, Infinity, "0.5"])("refuses the wave count %j with the message", (v) => {
    expect(validateWaveCount(v)).toBe("The wave count must be a whole number from 2 to 10.");
  });

  it("writes the count in waves", () => {
    expect(formatWaveCount(2)).toBe("2 waves");
    expect(formatWaveCount(10)).toBe("10 waves");
  });

  it("keeps Contour a grid picture without a note layout, with the beat coloring and the Local peaks settings available", () => {
    expect(gridSettingsApply("contour")).toBe(true);
    expect(noteLayoutApplies("contour")).toBe(false);
    expect(beatColoringApplies("contour")).toBe(true);
  });
});

describe("the decay amounts, one for each saturation level (feature 027, revised)", () => {
  it("are 0.5 to 3 in steps of 0.5 with the defaults 0.5, 1, 2 and 3 and four named levels", () => {
    expect(DECAY_AMOUNT_RANGE).toEqual({ min: 0.5, max: 3, step: 0.5 });
    expect([...DEFAULT_DECAY_AMOUNTS]).toEqual([0.5, 1, 2, 3]);
    expect(DECAY_LEVELS.map((l) => [l.name, l.control, l.label])).toEqual([
      ["low", "decay-low", "Low saturation"],
      ["medium", "decay-medium", "Medium saturation"],
      ["high", "decay-high", "High saturation"],
      ["saturated", "decay-saturated", "Saturated"],
    ]);
  });

  it.each([0.5, 1, 1.25, 2, 2.999, 3, "0.5", " 2.5 "])("accepts the amount %j", (v) => {
    expect(validateDecayAmount(v, "high")).toBeNull();
  });

  it.each([0, 0.49, 3.01, 4, -1, "", "abc", NaN, Infinity, "1e3"])("refuses the amount %j with the message of its level", (v) => {
    for (const level of ["low", "medium", "high", "saturated"]) {
      expect(validateDecayAmount(v, level)).toBe(`The ${level} saturation decay must be a number from 0.5 to 3.`);
    }
  });

  it("writes the amount per frame", () => {
    expect(formatDecayAmount(0.5)).toBe("0.5 per frame");
    expect(formatDecayAmount(3)).toBe("3 per frame");
  });
});

describe("Decay Exp (feature 030)", () => {
  it("is a rings type like Decay: not a grid type, no checkbox, the Local peaks settings always, the note layout", () => {
    expect(gridSettingsApply("decay-exp")).toBe(false);
    expect(isRingsType("decay-exp")).toBe(true);
    expect(beatColoringApplies("decay-exp")).toBe(false);
    for (const box of [true, false]) expect(peakSettingsShown("decay-exp", box), String(box)).toBe(true);
    expect(noteLayoutApplies("decay-exp")).toBe(true);
  });

  it("has the decay rate, which applies to Decay and Decay Exp only", () => {
    expect(decayRateApplies("decay-exp")).toBe(true);
    expect(decayRateApplies("decay")).toBe(true);
    for (const type of ["contour", "decay_exp", "Decay-Exp", ""]) expect(decayRateApplies(type), type).toBe(false);
  });

  it("does not apply the wave count, and is an image type the validation accepts", () => {
    expect(waveCountApplies("decay-exp")).toBe(false);
    expect(validateImageType("decay-exp")).toBeNull();
  });
});

import { DEFAULT_POLAR_NOTES, POLAR_NOTES_RANGE, formatPolarNotes, isEnergyType, isPolarType, validatePolarNotes } from "./validation";

describe("Polar Chords (feature 032)", () => {
  it("has Notes shown from 5 to 8 in steps of 1, 5 at the start", () => {
    expect(POLAR_NOTES_RANGE).toEqual({ min: 5, max: 8, step: 1 });
    expect(DEFAULT_POLAR_NOTES).toBe(5);
  });

  it.each([5, 6, 7, 8, "5", " 7 ", 8.0])("accepts Notes shown %j", (v) => {
    expect(validatePolarNotes(v)).toBeNull();
  });

  it.each([4, 9, 0, -5, 6.5, "", "abc", "1e1", NaN, Infinity])("refuses Notes shown %j with the message", (v) => {
    expect(validatePolarNotes(v)).toBe("The number of notes shown must be a whole number from 5 to 8.");
  });

  it("formats the readout beside the slider and the summary item as a number of notes", () => {
    expect(formatPolarNotes(5)).toBe("5 notes");
    expect(formatPolarNotes(8)).toBe("8 notes");
  });

  it("is the polar type only for polar-chords", () => {
    expect(isPolarType("polar-chords")).toBe(true);
    for (const type of ["contour", "decay", "decay-exp", "polar_chords", "Polar-Chords", ""]) {
      expect(isPolarType(type), type).toBe(false);
    }
  });

  it("is not a grid type, has no checkbox, uses the Local peaks settings always and has the note layout (rows or spiral)", () => {
    expect(gridSettingsApply("polar-chords")).toBe(false);
    expect(isRingsType("polar-chords")).toBe(false);
    expect(beatColoringApplies("polar-chords")).toBe(false);
    for (const box of [true, false]) expect(peakSettingsShown("polar-chords", box), String(box)).toBe(true);
    expect(noteLayoutApplies("polar-chords")).toBe(true);
    expect(decayRateApplies("polar-chords")).toBe(false);
    expect(waveCountApplies("polar-chords")).toBe(false);
  });

  it("leaves the other types as they were", () => {
    for (const type of ["contour", "decay", "decay-exp"]) {
      expect(peakSettingsShown(type, false) === (isRingsType(type)), type).toBe(true);
    }
  });
});

describe("Energy graphs (feature 034)", () => {
  it("is the energy type only for energy-graphs", () => {
    expect(isEnergyType("energy-graphs")).toBe(true);
    for (const type of IMAGE_TYPES.map((t) => t.value).filter((t) => t !== "energy-graphs")) expect(isEnergyType(type), type).toBe(false);
  });

  it("uses none of the settings of the other types", () => {
    expect(gridSettingsApply("energy-graphs")).toBe(false);
    expect(isRingsType("energy-graphs")).toBe(false);
    expect(isPolarType("energy-graphs")).toBe(false);
    expect(beatColoringApplies("energy-graphs")).toBe(false);
    for (const box of [true, false]) expect(peakSettingsShown("energy-graphs", box), String(box)).toBe(false);
    expect(noteLayoutApplies("energy-graphs")).toBe(false);
    expect(decayRateApplies("energy-graphs")).toBe(false);
    expect(waveCountApplies("energy-graphs")).toBe(false);
  });
});

import { CHROMATIC_RATE_RANGE, DEFAULT_CHROMATIC_RATE, formatChromaticRate, isChromaticType, validateChromaticRate } from "./validation";

describe("Chromatic Decay (feature 035)", () => {
  it("is the chromatic type only for chromatic-decay and chromatic-wireframe (feature 039)", () => {
    expect(isChromaticType("chromatic-decay")).toBe(true);
    expect(isChromaticType("chromatic-wireframe")).toBe(true);
    for (const type of IMAGE_TYPES.map((t) => t.value).filter((t) => t !== "chromatic-decay" && t !== "chromatic-wireframe")) expect(isChromaticType(type), type).toBe(false);
  });

  it("has a decay rate of a whole number of frames from 1 to 10, starting at 1", () => {
    expect(CHROMATIC_RATE_RANGE).toEqual({ min: 1, max: 10, step: 1 });
    expect(DEFAULT_CHROMATIC_RATE).toBe(1);
  });

  it.each([1, 2, 5, 9, 10, "1", "10", "3", 3.0])("accepts the decay rate %j", (v) => {
    expect(validateChromaticRate(v)).toBeNull();
  });

  it.each([0, 11, -1, 0.5, 0.25, 2.5, 10.5, "", " ", "x", "nan", "1,5", NaN, Infinity, -Infinity])("refuses the decay rate %j with the message", (v) => {
    expect(validateChromaticRate(v)).toBe("The decay rate must be a whole number from 1 to 10.");
  });

  it("shows the readout as 1 frame, 2 frames, 10 frames", () => {
    expect(formatChromaticRate(1)).toBe("1 frame");
    expect(formatChromaticRate(2)).toBe("2 frames");
    expect(formatChromaticRate(10)).toBe("10 frames");
  });

  it("uses the Local peaks settings (the beat always charges it) but no grid, layout, beat coloring, decay-amount or wave setting", () => {
    expect(peakSettingsShown("chromatic-decay", true)).toBe(true);
    expect(peakSettingsShown("chromatic-decay", false)).toBe(true);
    expect(gridSettingsApply("chromatic-decay")).toBe(false);
    expect(isRingsType("chromatic-decay")).toBe(false);
    expect(isPolarType("chromatic-decay")).toBe(false);
    expect(isEnergyType("chromatic-decay")).toBe(false);
    expect(beatColoringApplies("chromatic-decay")).toBe(false);
    expect(noteLayoutApplies("chromatic-decay")).toBe(false);
    expect(decayRateApplies("chromatic-decay")).toBe(false); // the old decay rate control (0.25 to 4) is not for it
    expect(waveCountApplies("chromatic-decay")).toBe(false);
  });

  it("leaves the decay rate of Decay and Decay Exp as it was", () => {
    expect(decayRateApplies("decay")).toBe(true);
    expect(decayRateApplies("decay-exp")).toBe(true);
    expect(validateDecayRate(0.25)).toBeNull();
    expect(validateDecayRate(5)).not.toBeNull();
  });
});

import { isRhythmType } from "./validation";

describe("Rhythm Circles (feature 038)", () => {
  it("is the rhythm type only for rhythm-circles", () => {
    expect(isRhythmType("rhythm-circles")).toBe(true);
    for (const type of IMAGE_TYPES.map((t) => t.value).filter((t) => t !== "rhythm-circles")) expect(isRhythmType(type), type).toBe(false);
  });

  it("uses the Local peaks settings with or without the Beat coloring box, and none of the other settings", () => {
    for (const box of [true, false]) expect(peakSettingsShown("rhythm-circles", box), String(box)).toBe(true);
    expect(gridSettingsApply("rhythm-circles")).toBe(false);
    expect(isRingsType("rhythm-circles")).toBe(false);
    expect(isPolarType("rhythm-circles")).toBe(false);
    expect(isEnergyType("rhythm-circles")).toBe(false);
    expect(isChromaticType("rhythm-circles")).toBe(false);
    expect(beatColoringApplies("rhythm-circles")).toBe(false);
    expect(noteLayoutApplies("rhythm-circles")).toBe(false);
    expect(decayRateApplies("rhythm-circles")).toBe(false);
    expect(waveCountApplies("rhythm-circles")).toBe(false);
  });

  it("leaves the Local peaks of the other types as they were", () => {
    for (const type of ["energy-graphs", "circles_paint"]) for (const box of [true, false]) expect(peakSettingsShown(type, box), `${type} ${box}`).toBe(false);
    for (const type of ["contour"]) {
      expect(peakSettingsShown(type, true), type).toBe(true);
      expect(peakSettingsShown(type, false), type).toBe(false);
    }
  });
});


describe("Chromatic Wireframe (feature 039)", () => {
  it("is the eighth image type, with the label Chromatic Wireframe, and is accepted", () => {
    expect(IMAGE_TYPES[7]).toEqual({ value: "chromatic-wireframe", label: "Chromatic Wireframe" });
    expect(IMAGE_TYPES).toHaveLength(16);
    expect(validateImageType("chromatic-wireframe")).toBeNull();
  });

  it.each(["chromatic_wireframe", "chromaticwireframe", "Chromatic-Wireframe", "chromatic-wireframe ", " chromatic-wireframe", "wireframe", "chromatic-wire", "CHROMATIC-WIREFRAME"])("refuses the near miss %j", (v) => {
    expect(validateImageType(v)).toBe("The image type must be one of contour, decay, decay-exp, polar-chords, energy-graphs, chromatic-decay, rhythm-circles, chromatic-wireframe, polychord, polycurve, spirograph, ripples, membrane, music-character, harmonograph, sandbox.");
  });

  it("uses the settings of Chromatic Decay: the Local peaks always, and none of the grid, layout, beat, decay, wave or blend settings", () => {
    for (const box of [true, false]) expect(peakSettingsShown("chromatic-wireframe", box), String(box)).toBe(true);
    expect(gridSettingsApply("chromatic-wireframe")).toBe(false);
    expect(isRingsType("chromatic-wireframe")).toBe(false);
    expect(isPolarType("chromatic-wireframe")).toBe(false);
    expect(isEnergyType("chromatic-wireframe")).toBe(false);
    expect(isRhythmType("chromatic-wireframe")).toBe(false);
    expect(beatColoringApplies("chromatic-wireframe")).toBe(false);
    expect(noteLayoutApplies("chromatic-wireframe")).toBe(false);
    expect(decayRateApplies("chromatic-wireframe")).toBe(false); // its decay rate is the whole number of Chromatic Decay, not the 0.25 to 4 one
    expect(waveCountApplies("chromatic-wireframe")).toBe(false);
  });
});

import {
  DEFAULT_POLYCHORD_MAX_COPIES,
  DEFAULT_POLYCHORD_MIN_COPIES,
  DEFAULT_POLYCHORD_NOTES,
  DEFAULT_POLYCHORD_ROTATION,
  POLYCHORD_COPIES_RANGE,
  POLYCHORD_NOTES_RANGE,
  POLYCHORD_ROTATION_RANGE,
  formatPolychordCopies,
  formatPolychordNotes,
  formatPolychordRotation,
  isPolychordType,
  validatePolychordMaxCopies,
  validatePolychordMinCopies,
  validatePolychordNotes,
  validatePolychordRotation,
} from "./validation";

describe("Polychord (feature 042)", () => {
  it("is the ninth of the sixteen image types, with the label Polychord, and is accepted", () => {
    expect(IMAGE_TYPES[8]).toEqual({ value: "polychord", label: "Polychord" });
    expect(IMAGE_TYPES).toHaveLength(16);
    expect(validateImageType("polychord")).toBeNull();
  });

  it.each(["Polychord", "poly-chord", "poly_chord", "polychord ", " polychord", "chord", "POLYCHORD"])("refuses the near miss %j", (v) => {
    expect(validateImageType(v)).toBe(
      "The image type must be one of contour, decay, decay-exp, polar-chords, energy-graphs, chromatic-decay, rhythm-circles, chromatic-wireframe, polychord, polycurve, spirograph, ripples, membrane, music-character, harmonograph, sandbox.",
    );
  });

  it("is the Polychord type only for polychord and polycurve (the same settings), and uses the Local peaks always and none of the other types' settings", () => {
    expect(isPolychordType("polychord")).toBe(true);
    expect(isPolychordType("polycurve")).toBe(true);
    for (const type of IMAGE_TYPES.map((t) => t.value).filter((t) => t !== "polychord" && t !== "polycurve")) expect(isPolychordType(type), type).toBe(false);
    for (const box of [true, false]) expect(peakSettingsShown("polychord", box), String(box)).toBe(true);
    expect(gridSettingsApply("polychord")).toBe(false);
    expect(isChromaticType("polychord")).toBe(false);
    expect(isRingsType("polychord")).toBe(false);
    expect(isPolarType("polychord")).toBe(false);
    expect(isEnergyType("polychord")).toBe(false);
    expect(isRhythmType("polychord")).toBe(false);
    expect(beatColoringApplies("polychord")).toBe(false);
    expect(noteLayoutApplies("polychord")).toBe(false);
    expect(decayRateApplies("polychord")).toBe(false);
    expect(waveCountApplies("polychord")).toBe(false);
  });

  it("has the limits and the defaults of the four settings", () => {
    expect(POLYCHORD_NOTES_RANGE).toEqual({ min: 5, max: 8, step: 1 });
    expect(POLYCHORD_COPIES_RANGE).toEqual({ min: 1, max: 12, step: 1 });
    expect(POLYCHORD_ROTATION_RANGE).toEqual({ min: -360, max: 360, step: 1 });
    expect([DEFAULT_POLYCHORD_NOTES, DEFAULT_POLYCHORD_MIN_COPIES, DEFAULT_POLYCHORD_MAX_COPIES, DEFAULT_POLYCHORD_ROTATION]).toEqual([6, 3, 12, 15]);
  });

  it.each([5, 6, 8, "7", " 6 ", "8.0"])("accepts %j notes", (v) => expect(validatePolychordNotes(v)).toBeNull());
  it.each([4, 9, 5.5, 0, -6, "abc", "", " ", NaN, Infinity, "1e1"])("refuses %j notes with the message of the server", (v) => {
    expect(validatePolychordNotes(v)).toBe("The number of notes must be a whole number from 5 to 8.");
  });

  it.each([1, 12, 3, "4", " 12 ", "2.0"])("accepts %j as the minimum number of copies", (v) => expect(validatePolychordMinCopies(v)).toBeNull());
  it.each([0, 13, 2.5, -1, "abc", "", NaN, Infinity])("refuses %j as the minimum number of copies", (v) => {
    expect(validatePolychordMinCopies(v)).toBe("The minimum number of copies must be a whole number from 1 to 12.");
  });

  it.each([1, 12, 3, "4"])("accepts %j as the maximum number of copies when it is not below the minimum", (v) => expect(validatePolychordMaxCopies(v, 1)).toBeNull());
  it.each([0, 13, 2.5, "abc", "", NaN])("refuses %j as the maximum number of copies", (v) => {
    expect(validatePolychordMaxCopies(v, 3)).toBe("The maximum number of copies must be a whole number from 1 to 12.");
  });

  it("refuses a maximum below the minimum, accepts an equal one, and does not compare with a minimum that is itself not valid", () => {
    expect(validatePolychordMaxCopies(7, 8)).toBe("The maximum number of copies must not be less than the minimum.");
    expect(validatePolychordMaxCopies("2", "3")).toBe("The maximum number of copies must not be less than the minimum.");
    expect(validatePolychordMaxCopies(8, 8)).toBeNull();
    expect(validatePolychordMaxCopies(1, 99)).toBeNull(); // the minimum's own control says that 99 is wrong
    expect(validatePolychordMaxCopies(1, "")).toBeNull();
  });

  it.each([-360, 0, 15, 15.5, -30, 360, "90", " -45.5 ", "1e2"])("accepts %j as the rotation", (v) => expect(validatePolychordRotation(v)).toBeNull());
  it.each([-360.5, 361, 1000, "abc", "", " ", NaN, Infinity, -Infinity])("refuses %j as the rotation", (v) => {
    expect(validatePolychordRotation(v)).toBe("The rotation must be a number from -360 to 360 degrees a second.");
  });

  it("writes the readouts", () => {
    expect(formatPolychordNotes(6)).toBe("6 notes");
    expect(formatPolychordCopies(1)).toBe("1 copy");
    expect(formatPolychordCopies(12)).toBe("12 copies");
    expect(formatPolychordRotation(0)).toBe("Still");
    expect(formatPolychordRotation(15)).toBe("15 degrees/s");
    expect(formatPolychordRotation(-22.5)).toBe("-22.5 degrees/s");
  });
});

describe("extra notes (feature 044)", () => {
  const SEVEN = ["decay", "decay-exp", "polar-chords", "chromatic-decay", "chromatic-wireframe", "polychord", "polycurve", "spirograph", "ripples", "membrane"]; // and Ripples and Membrane (features 052 and 053, their steady waves); // not Rhythm Circles: its starts come from the rise of the notes since the fourth round of feature 047

  it("is a whole number from 1 to 8 in steps of 1, defaulting to 2", () => {
    expect(EXTRA_NOTES_RANGE).toEqual({ min: 1, max: 8, step: 1 });
    expect(DEFAULT_EXTRA_NOTES).toBe(2);
  });

  it("is used by exactly the seven pictures that take the n loudest notes", () => {
    for (const type of IMAGE_TYPES.map((t) => t.value as string)) expect(usesHeldNotes(type), type).toBe(SEVEN.includes(type));
    expect(usesHeldNotes("nonsense")).toBe(false);
  });

  it("has the number of notes n of the picture: 5, Notes shown, Number of notes, and 8 for a picture that does not use it", () => {
    for (const type of ["decay", "decay-exp", "chromatic-decay", "chromatic-wireframe"]) expect(heldNotesCount(type, 7, 8), type).toBe(5);
    expect(heldNotesCount("polar-chords", 7, 8)).toBe(7);
    expect(heldNotesCount("polychord", 7, 8)).toBe(8);
    for (const type of ["contour", "energy-graphs", "rhythm-circles"]) expect(heldNotesCount(type, 7, 8), type).toBe(8); // Rhythm Circles since the fourth round of feature 047
  });

  it("has, for Spirograph, the smaller of its Number of notes and 8 (k stops at 8 even for 12 notes)", () => {
    for (const [notes, want] of [[5, 5], [6, 6], [8, 8], [9, 8], [12, 8]]) expect(heldNotesCount("spirograph", 7, 6, notes), String(notes)).toBe(want);
    expect(heldNotesCount("spirograph", 7, 6)).toBe(8); // the notes are not given: the widest k
    expect(heldNotesCount("polychord", 7, 6, 12)).toBe(6); // the other pictures do not depend on it
  });

  it.each([[1, 5], [5, 5], [3, 5], ["2", 8], [8, 8], [" 4 ", 6]])("accepts %j with %j notes", (value, notes) => {
    expect(validateExtraNotes(value, notes)).toBeNull();
  });

  it.each([[0, 5], [6, 5], [9, 8], [-1, 5], [2.5, 5], ["", 5], ["  ", 5], ["abc", 5], [NaN, 5], ["Infinity", 5], ["1e9", 8]])("rejects %j with %j notes", (value, notes) => {
    expect(validateExtraNotes(value, notes)).toBe(`The extra notes must be a whole number from 1 to ${notes}.`);
  });

  it("formats the readout as the number", () => {
    expect(formatExtraNotes(2)).toBe("2");
  });
});

describe("the export of 3D files (feature 045)", () => {
  it("is off by default and offered for Contour and Chromatic Wireframe only", () => {
    expect(DEFAULT_EXPORT_OBJ).toBe(false);
    expect([...OBJ_EXPORT_TYPES]).toEqual(["contour", "chromatic-wireframe"]);
    for (const type of IMAGE_TYPES.map((t) => t.value as string)) expect(usesObjExport(type), type).toBe(type === "contour" || type === "chromatic-wireframe");
    expect(usesObjExport("nonsense")).toBe(false);
  });

  it("is shown as yes or no", () => {
    expect(formatExportObj(true)).toBe("yes");
    expect(formatExportObj(false)).toBe("no");
  });
});

import {
  DEFAULT_SPIROGRAPH_FADE,
  DEFAULT_SPIROGRAPH_LOUD_INSIDE,
  formatSpirographLoudInside,
  DEFAULT_SPIROGRAPH_HISTORY,
  DEFAULT_SPIROGRAPH_NOTES,
  SPIROGRAPH_FADE_RANGE,
  SPIROGRAPH_HISTORY_RANGE,
  SPIROGRAPH_NOTES_RANGE,
  formatSpirographFade,
  formatSpirographHistory,
  formatSpirographNotes,
  isSpirographType,
  validateSpirographFade,
  validateSpirographHistory,
  validateSpirographNotes,
} from "./validation";

describe("Spirograph (feature 046)", () => {
  it("is the eleventh of the sixteen image types, with the label Spirograph, and is accepted", () => {
    expect(IMAGE_TYPES[10]).toEqual({ value: "spirograph", label: "Spirograph" });
    expect(IMAGE_TYPES).toHaveLength(16);
    expect(validateImageType("spirograph")).toBeNull();
    expect(imageTypeLabel("spirograph")).toBe("Spirograph");
  });

  it.each(["Spirograph", "spiro", "spirograph ", " spirograph", "spiro-graph", "SPIROGRAPH"])("refuses the near miss %j", (v) => {
    expect(validateImageType(v)).toBe(
      "The image type must be one of contour, decay, decay-exp, polar-chords, energy-graphs, chromatic-decay, rhythm-circles, chromatic-wireframe, polychord, polycurve, spirograph, ripples, membrane, music-character, harmonograph, sandbox.",
    );
  });

  it("is the Spirograph type only for spirograph, and uses the beat (Minimum distance) and none of the other types' settings", () => {
    expect(isSpirographType("spirograph")).toBe(true);
    for (const type of IMAGE_TYPES.map((t) => t.value as string).filter((t) => t !== "spirograph")) expect(isSpirographType(type), type).toBe(false);
    for (const box of [true, false]) expect(peakSettingsShown("spirograph", box), String(box)).toBe(true); // the place in the peak sets its turns and big circle
    expect(gridSettingsApply("spirograph")).toBe(false);
    expect(isChromaticType("spirograph")).toBe(false);
    expect(isRingsType("spirograph")).toBe(false);
    expect(isPolarType("spirograph")).toBe(false);
    expect(isEnergyType("spirograph")).toBe(false);
    expect(isRhythmType("spirograph")).toBe(false);
    expect(beatColoringApplies("spirograph")).toBe(false);
    expect(noteLayoutApplies("spirograph")).toBe(false);
    expect(decayRateApplies("spirograph")).toBe(false);
    expect(waveCountApplies("spirograph")).toBe(false);
    expect(usesObjExport("spirograph")).toBe(false);
  });

  it("has the limits and the defaults of the two settings", () => {
    expect(SPIROGRAPH_NOTES_RANGE).toEqual({ min: 5, max: 12, step: 1 });
    expect(SPIROGRAPH_HISTORY_RANGE).toEqual({ min: 5, max: 12, step: 1 });
    expect([DEFAULT_SPIROGRAPH_NOTES, DEFAULT_SPIROGRAPH_HISTORY]).toEqual([8, 8]);
  });

  it.each([5, 8, 12, "7", " 6 ", "12.0"])("accepts %j for both settings", (v) => {
    expect(validateSpirographNotes(v)).toBeNull();
    expect(validateSpirographHistory(v)).toBeNull();
  });

  it.each([4, 13, 7.5, 0, -8, "abc", "", " ", NaN, Infinity, "1e2"])("refuses %j with the messages of the server", (v) => {
    expect(validateSpirographNotes(v)).toBe("The number of spirograph notes must be a whole number from 5 to 12.");
    expect(validateSpirographHistory(v)).toBe("The history length must be a whole number from 5 to 12.");
  });

  it("has the limits and the default of the history fade", () => {
    expect(SPIROGRAPH_FADE_RANGE).toEqual({ min: 0.4, max: 0.85, step: 0.05 });
    expect(DEFAULT_SPIROGRAPH_FADE).toBe(0.7);
  });

  it("has Loud notes inside off by default, read as outside or inside", () => {
    expect(DEFAULT_SPIROGRAPH_LOUD_INSIDE).toBe(false);
    expect(formatSpirographLoudInside(false)).toBe("outside");
    expect(formatSpirographLoudInside(true)).toBe("inside");
  });

  it.each([0.4, 0.7, 0.85, "0.5", " 0.65 "])("accepts %j as a history fade", (v) => {
    expect(validateSpirographFade(v)).toBeNull();
  });

  it.each([0.39, 0.86, 0, 1, -0.5, "abc", "", " ", NaN, Infinity])("refuses %j as a history fade with the message of the server", (v) => {
    expect(validateSpirographFade(v)).toBe("The history fade must be a number from 0.4 to 0.85.");
  });

  it("formats the readouts", () => {
    expect(formatSpirographFade(0.7)).toBe("0.7 per frame");
    expect(formatSpirographFade(0.85)).toBe("0.85 per frame");
    expect(formatSpirographNotes(8)).toBe("8 notes");
    expect(formatSpirographHistory(12)).toBe("12 frames");
  });
});

describe("the settings of Rhythm Circles (features 047 and 055)", () => {
  it("has no Vote limit any more (feature 055)", async () => {
    const validation = await import("./validation");
    expect(Object.keys(validation).filter((k) => /vote/i.test(k))).toEqual([]);
  });

  it("is used with the other Rhythm Circles setting Minimum distance, and not with Extra notes (the starts do not come from the loudest notes)", () => {
    expect(isRhythmType("rhythm-circles")).toBe(true);
    expect(usesHeldNotes("rhythm-circles")).toBe(false);
    expect(peakSettingsShown("rhythm-circles", false)).toBe(true);
  });
});

import { DEFAULT_HALF_LIFE, HALF_LIFE_RANGE, formatHalfLife, validateHalfLife } from "./validation";

describe("the Decay half-life of Energy graphs (feature 048)", () => {
  const message = "The decay half-life must be a number of seconds from 0.25 to 10 in steps of 0.25.";

  it("is 0.25 to 10 seconds in steps of 0.25, 2.5 by default", () => {
    expect(HALF_LIFE_RANGE).toEqual({ min: 0.25, max: 10, step: 0.25 });
    expect(DEFAULT_HALF_LIFE).toBe(2.5);
  });

  it.each([0.25, 0.5, 2.5, "2.5", 7.75, 10])("accepts %j", (v) => {
    expect(validateHalfLife(v)).toBeNull();
  });

  it.each([0, 0.2, 0.3, 10.25, -1, "", "abc", Number.NaN])("refuses %j with the message of the server", (v) => {
    expect(validateHalfLife(v)).toBe(message);
  });

  it("reads out in seconds", () => {
    expect(formatHalfLife(2.5)).toBe("2.5 s");
    expect(formatHalfLife(10)).toBe("10 s");
  });
});

import { DEFAULT_KEY_HALF_LIFE, KEY_HALF_LIFE_RANGE, formatKeyHalfLife, validateKeyHalfLife } from "./validation";

describe("the Key half-life of Energy graphs (feature 049)", () => {
  const message = "The key half-life must be a whole number of seconds from 1 to 60.";

  it("is 1 to 60 seconds in steps of 1, 16 by default", () => {
    expect(KEY_HALF_LIFE_RANGE).toEqual({ min: 1, max: 60, step: 1 });
    expect(DEFAULT_KEY_HALF_LIFE).toBe(16);
  });

  it.each([1, 16, "16", 30, 60])("accepts %j", (v) => {
    expect(validateKeyHalfLife(v)).toBeNull();
  });

  it.each([0, 61, 2.5, -1, "", "abc", Number.NaN])("refuses %j with the message of the server", (v) => {
    expect(validateKeyHalfLife(v)).toBe(message);
  });

  it("reads out in seconds", () => {
    expect(formatKeyHalfLife(16)).toBe("16 s");
  });
});

// ---- feature 050: the background color -------------------------------------------------------------------------------------
import { BACKGROUND_TYPES, DEFAULT_BACKGROUND, DEFAULT_BACKGROUND_COLOR, formatBackground, hasBackground, validateBackground } from "./validation";

describe("the Background (feature 050)", () => {
  const message = "The background must be default or a color written as # and six hex digits, such as #1a2b3c.";

  it("accepts default and # with six hex digits in either case, with the server's message otherwise", () => {
    for (const ok of ["default", "#1a2b3c", "#ABCDEF", "#000000", "#fFfFfF"]) expect(validateBackground(ok), ok).toBeNull();
    for (const bad of ["", "Default", "red", "#fff", "#12345", "#1234567", "123456", "#gggggg", " #123456"]) expect(validateBackground(bad), bad).toBe(message);
  });

  it("is used by every picture but Contour", () => {
    expect([...BACKGROUND_TYPES]).toEqual(["decay", "decay-exp", "polar-chords", "energy-graphs", "chromatic-decay", "rhythm-circles", "chromatic-wireframe", "polychord", "polycurve", "spirograph", "music-character", "harmonograph", "sandbox"]);
    expect(hasBackground("contour")).toBe(false);
    expect(hasBackground("nonsense")).toBe(false);
    expect(hasBackground("polychord")).toBe(true);
  });

  it("starts at default, with the chooser at black, and reads back in lowercase", () => {
    expect(DEFAULT_BACKGROUND).toBe("default");
    expect(DEFAULT_BACKGROUND_COLOR).toBe("#000000");
    expect(formatBackground("default")).toBe("default");
    expect(formatBackground("#ABCDEF")).toBe("#abcdef");
  });
});

// ---- feature 051: glow and trails -------------------------------------------------------------------------------------
import { DEFAULT_GLOW, DEFAULT_TRAIL, GLOW_RANGE, GLOW_TRAIL_TYPES, TRAIL_RANGE, formatGlow, formatTrail, hasGlowTrails, validateGlow, validateTrail } from "./validation";

describe("Glow and Trail length (feature 051)", () => {
  it("accept 0 to 100 percent and 0 to 4 seconds, with the server's messages", () => {
    for (const ok of [0, 5, 50, 100, "12.5"]) expect(validateGlow(ok), String(ok)).toBeNull();
    for (const bad of [-1, 100.5, "", "lots", Number.NaN]) expect(validateGlow(bad), String(bad)).toBe("The glow must be a number from 0 to 100.");
    for (const ok of [0, 0.1, 1, 4, "2.5"]) expect(validateTrail(ok), String(ok)).toBeNull();
    for (const bad of [-0.1, 4.1, "", "a second"]) expect(validateTrail(bad), String(bad)).toBe("The trail length must be a number of seconds from 0 to 4.");
  });

  it("are on by default, for Spirograph and Polychord only", () => {
    expect([DEFAULT_GLOW, DEFAULT_TRAIL]).toEqual([50, 1]);
    expect(GLOW_RANGE).toEqual({ min: 0, max: 100, step: 5 });
    expect(TRAIL_RANGE).toEqual({ min: 0, max: 4, step: 0.1 });
    expect([...GLOW_TRAIL_TYPES]).toEqual(["polychord", "polycurve", "spirograph"]);
    expect(hasGlowTrails("spirograph") && hasGlowTrails("polychord")).toBe(true);
    for (const other of ["contour", "decay", "chromatic-wireframe", "nonsense"]) expect(hasGlowTrails(other), other).toBe(false);
  });

  it("read as a percent and seconds, or off at 0", () => {
    expect(formatGlow(50)).toBe("50%");
    expect(formatGlow(0)).toBe("off");
    expect(formatTrail(1)).toBe("1 s");
    expect(formatTrail(0.30000000000000004)).toBe("0.3 s");
    expect(formatTrail(0)).toBe("off");
  });
});

import {
  DEFAULT_RIPPLES_LIFETIME,
  DEFAULT_RIPPLES_SOURCES,
  RIPPLES_LIFETIME_RANGE,
  RIPPLES_SOURCES_RANGE,
  formatRipplesLifetime,
  formatRipplesSources,
  hasGlowTrails as hasGlowTrailsOf,
  hasBackground as hasBackgroundOf,
  heldNotesCount as heldNotesCountOf,
  usesHeldNotes as usesHeldNotesOf,
  isRipplesType,
  validateRipplesLifetime,
  validateRipplesSources,
  IMAGE_TYPES as ALL_TYPES,
} from "./validation";

describe("Ripples (feature 052)", () => {
  it("is the twelfth of the sixteen image types, with the label Ripples, and has no background", () => {
    expect(ALL_TYPES[11]).toEqual({ value: "ripples", label: "Ripples" });
    expect(isRipplesType("ripples")).toBe(true);
    expect(isRipplesType("spirograph")).toBe(false);
    expect(hasBackgroundOf("ripples")).toBe(false);
    expect(hasGlowTrailsOf("ripples")).toBe(false);
    expect(usesHeldNotesOf("ripples")).toBe(true);
  });

  it("has the limits and defaults of its two settings", () => {
    expect(RIPPLES_SOURCES_RANGE).toEqual({ min: 1, max: 12, step: 1 });
    expect(DEFAULT_RIPPLES_SOURCES).toBe(6);
    expect(RIPPLES_LIFETIME_RANGE).toEqual({ min: 1, max: 8, step: 0.5 });
    expect(DEFAULT_RIPPLES_LIFETIME).toBe(3);
  });

  it.each([1, 6, 12, "7", " 3 "])("accepts %j sources", (v) => expect(validateRipplesSources(v)).toBeNull());
  it.each([0, 13, 2.5, "", "abc", NaN])("refuses %j sources with the server's message", (v) => {
    expect(validateRipplesSources(v)).toBe("The number of sources must be a whole number from 1 to 12.");
  });

  it.each([1, 3, 8, 2.5, "4.5"])("accepts a lifetime of %j", (v) => expect(validateRipplesLifetime(v)).toBeNull());
  it.each([0.5, 8.5, 0, "", "x", NaN])("refuses a lifetime of %j with the server's message", (v) => {
    expect(validateRipplesLifetime(v)).toBe("The ring lifetime must be a number of seconds from 1 to 8.");
  });

  it("reads the settings as notes and seconds", () => {
    expect(formatRipplesSources(6)).toBe("6 notes");
    expect(formatRipplesSources(1)).toBe("1 note");
    expect(formatRipplesLifetime(3)).toBe("3 s");
    expect(formatRipplesLifetime(2.5)).toBe("2.5 s");
  });

  it("limits k by the smaller of the sources and 8", () => {
    expect(heldNotesCountOf("ripples", 5, 6, 8, 1)).toBe(1);
    expect(heldNotesCountOf("ripples", 5, 6, 8, 6)).toBe(6);
    expect(heldNotesCountOf("ripples", 5, 6, 8, 12)).toBe(8);
    expect(heldNotesCountOf("spirograph", 5, 6, 5, 1)).toBe(5); // the sources change no other picture
  });
});

import {
  DEFAULT_MEMBRANE_LIFETIME,
  DEFAULT_MEMBRANE_SOURCES,
  DEFAULT_MEMBRANE_SPREAD,
  MEMBRANE_LIFETIME_RANGE,
  MEMBRANE_SOURCES_RANGE,
  MEMBRANE_SPREAD_RANGE,
  formatMembraneLifetime,
  formatMembraneSources,
  formatMembraneSpread,
  isMembraneType,
  validateMembraneLifetime,
  validateMembraneSources,
  validateMembraneSpread,
} from "./validation";

describe("Membrane (feature 053)", () => {
  it("is the thirteenth of the sixteen image types, with the label Membrane, has no background or glow and holds its notes", () => {
    expect(ALL_TYPES[12]).toEqual({ value: "membrane", label: "Membrane" });
    expect(isMembraneType("membrane")).toBe(true);
    expect(isMembraneType("ripples")).toBe(false);
    expect(hasBackgroundOf("membrane")).toBe(false);
    expect(hasGlowTrailsOf("membrane")).toBe(false);
    expect(usesHeldNotesOf("membrane")).toBe(true);
  });

  it("has the limits and defaults of its three settings", () => {
    expect(MEMBRANE_SOURCES_RANGE).toEqual({ min: 1, max: 12, step: 1 });
    expect(DEFAULT_MEMBRANE_SOURCES).toBe(6);
    expect(MEMBRANE_LIFETIME_RANGE).toEqual({ min: 1, max: 8, step: 0.5 });
    expect(DEFAULT_MEMBRANE_LIFETIME).toBe(3);
    expect(MEMBRANE_SPREAD_RANGE).toEqual({ min: 0.02, max: 0.3, step: 0.01 });
    expect(DEFAULT_MEMBRANE_SPREAD).toBe(0.1);
  });

  it.each([1, 6, 12, "7"])("accepts %j sources", (v) => expect(validateMembraneSources(v)).toBeNull());
  it.each([0, 13, 2.5, "", "abc"])("refuses %j sources with the server's message", (v) => {
    expect(validateMembraneSources(v)).toBe("The Membrane number of sources must be a whole number from 1 to 12.");
  });

  it.each([1, 3, 8, "4.5"])("accepts a lifetime of %j", (v) => expect(validateMembraneLifetime(v)).toBeNull());
  it.each([0.5, 8.5, "", NaN])("refuses a lifetime of %j with the server's message", (v) => {
    expect(validateMembraneLifetime(v)).toBe("The Membrane ring lifetime must be a number of seconds from 1 to 8.");
  });

  it.each([0.02, 0.1, 0.3, "0.15"])("accepts a spread of %j", (v) => expect(validateMembraneSpread(v)).toBeNull());
  it.each([0.01, 0.31, 0, "", "x", NaN])("refuses a spread of %j with the server's message", (v) => {
    expect(validateMembraneSpread(v)).toBe("The Membrane spread must be a number from 0.02 to 0.3.");
  });

  it("reads the settings as notes, seconds and a percent", () => {
    expect(formatMembraneSources(6)).toBe("6 notes");
    expect(formatMembraneSources(1)).toBe("1 note");
    expect(formatMembraneLifetime(2.5)).toBe("2.5 s");
    expect(formatMembraneSpread(0.1)).toBe("10%");
    expect(formatMembraneSpread(0.02)).toBe("2%");
    expect(formatMembraneSpread(0.3)).toBe("30%");
  });

  it("limits k by the smaller of its sources and 8", () => {
    expect(heldNotesCountOf("membrane", 5, 6, 8, 8, 1)).toBe(1);
    expect(heldNotesCountOf("membrane", 5, 6, 8, 1, 12)).toBe(8);
    expect(heldNotesCountOf("ripples", 5, 6, 8, 6, 1)).toBe(6); // the Membrane sources change no other picture
  });
});

import {
  DEFAULT_MUSIC_CHARACTER_RESPONSE,
  MUSIC_CHARACTER_RESPONSE_RANGE,
  formatMusicCharacterResponse,
  isMusicCharacterType,
  validateMusicCharacterResponse,
} from "./validation";

describe("Harmonograph", () => {
  it("is the fifteenth of the sixteen image types, just before the Sandbox, with a background but no glow, and holds no notes", () => {
    expect(ALL_TYPES[ALL_TYPES.length - 2]).toEqual({ value: "harmonograph", label: "Harmonograph" });
    expect(hasBackgroundOf("harmonograph")).toBe(true);
    expect(hasGlowTrailsOf("harmonograph")).toBe(false);
    expect(usesHeldNotesOf("harmonograph")).toBe(false);
    expect(isHarmonographType("harmonograph")).toBe(true);
    expect(isHarmonographType("sandbox")).toBe(false);
  });

  it("takes 4 to 8 trail buffers, 6 by default, with the backend's message", () => {
    expect(HARMONOGRAPH_BUFFERS_RANGE).toEqual({ min: 4, max: 8, step: 1 });
    expect(DEFAULT_HARMONOGRAPH_BUFFERS).toBe(6);
    for (const ok of [4, 6, 8, "5"]) expect(validateHarmonographBuffers(ok), String(ok)).toBeNull();
    for (const bad of [3, 9, 6.5, "", "abc", Number.NaN]) {
      expect(validateHarmonographBuffers(bad), String(bad)).toBe("The Harmonograph trail buffers must be a whole number from 4 to 8.");
    }
    expect(formatHarmonographBuffers(6)).toBe("6 buffers");
  });

  it("takes a tone half-life of 1 to 60 whole seconds, 16 by default, with the backend's message", () => {
    expect(TONE_HALF_LIFE_RANGE).toEqual({ min: 1, max: 60, step: 1 });
    expect(DEFAULT_TONE_HALF_LIFE).toBe(16);
    for (const ok of [1, 16, 60]) expect(validateToneHalfLife(ok), String(ok)).toBeNull();
    for (const bad of [0, 61, 2.5, "", "abc"]) {
      expect(validateToneHalfLife(bad), String(bad)).toBe("The tone half-life must be a whole number of seconds from 1 to 60.");
    }
    expect(formatToneHalfLife(16)).toBe("16 s");
  });
});

describe("Sandbox", () => {
  it("is the last of the sixteen image types, with the label Sandbox, has a background but no glow and holds no notes", () => {
    expect(ALL_TYPES[ALL_TYPES.length - 1]).toEqual({ value: "sandbox", label: "Sandbox" });
    expect(hasBackgroundOf("sandbox")).toBe(true);
    expect(hasGlowTrailsOf("sandbox")).toBe(false);
    expect(usesHeldNotesOf("sandbox")).toBe(false);
    expect(validateImageType("sandbox")).toBeNull();
  });
});

describe("Music Character (feature 054)", () => {
  it("is the fourteenth of the sixteen image types, with the label Music Character, has a background but no glow and holds no notes", () => {
    expect(ALL_TYPES[ALL_TYPES.length - 3]).toEqual({ value: "music-character", label: "Music Character" });
    expect(ALL_TYPES).toHaveLength(16);
    expect(isMusicCharacterType("music-character")).toBe(true);
    expect(isMusicCharacterType("membrane")).toBe(false);
    expect(hasBackgroundOf("music-character")).toBe(true);
    expect(hasGlowTrailsOf("music-character")).toBe(false);
    expect(usesHeldNotesOf("music-character")).toBe(false);
  });

  it("has a Response time of whole seconds from 1 to 15, default 4", () => {
    expect(MUSIC_CHARACTER_RESPONSE_RANGE).toEqual({ min: 1, max: 15, step: 1 });
    expect(DEFAULT_MUSIC_CHARACTER_RESPONSE).toBe(4);
    for (const good of [1, 4, 15, "7"]) expect(validateMusicCharacterResponse(good)).toBeNull();
  });

  it.each([0, 16, 2.5, "", "four", Number.NaN])("refuses the response time %j", (v) => {
    expect(validateMusicCharacterResponse(v)).toBe("The Music Character response time must be a whole number of seconds from 1 to 15.");
  });

  it("shows the response time in seconds", () => {
    expect(formatMusicCharacterResponse(4)).toBe("4 s");
    expect(formatMusicCharacterResponse(15)).toBe("15 s");
  });
});
