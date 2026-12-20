<script setup lang="ts">
import { computed, reactive, ref } from "vue";
import { colormapGradient } from "../utilities/colormapBars";
import {
  COLORMAPS,
  QUICK_COLORMAPS,
  DEFAULT_COLORMAP,
  DEFAULT_BEAT_COLORING,
  DECAY_AMOUNT_RANGE,
  DECAY_LEVELS,
  DEFAULT_DECAY_AMOUNTS,
  DEFAULT_CHROMATIC_RATE,
  DEFAULT_DECAY_RATE,
  DEFAULT_WAVE_COUNT,
  WAVE_COUNT_RANGE,
  DEFAULT_POLAR_NOTES,
  POLAR_NOTES_RANGE,
  DEFAULT_POLYCHORD_MAX_COPIES,
  DEFAULT_POLYCHORD_MIN_COPIES,
  DEFAULT_POLYCHORD_NOTES,
  DEFAULT_POLYCHORD_ROTATION,
  POLYCHORD_COPIES_RANGE,
  POLYCHORD_NOTES_RANGE,
  POLYCHORD_ROTATION_RANGE,
  DEFAULT_SPIROGRAPH_FADE,
  DEFAULT_SPIROGRAPH_LOUD_INSIDE,
  formatSpirographLoudInside,
  DEFAULT_RIPPLES_SOURCES,
  DEFAULT_RIPPLES_LIFETIME,
  RIPPLES_SOURCES_RANGE,
  RIPPLES_LIFETIME_RANGE,
  validateRipplesSources,
  validateRipplesLifetime,
  formatRipplesSources,
  formatRipplesLifetime,
  DEFAULT_MEMBRANE_SOURCES,
  DEFAULT_MEMBRANE_LIFETIME,
  DEFAULT_MEMBRANE_SPREAD,
  MEMBRANE_SOURCES_RANGE,
  MEMBRANE_LIFETIME_RANGE,
  MEMBRANE_SPREAD_RANGE,
  validateMembraneSources,
  validateMembraneLifetime,
  validateMembraneSpread,
  formatMembraneSources,
  formatMembraneLifetime,
  formatMembraneSpread,
  DEFAULT_MUSIC_CHARACTER_RESPONSE,
  MUSIC_CHARACTER_RESPONSE_RANGE,
  validateMusicCharacterResponse,
  formatMusicCharacterResponse,
  DEFAULT_HALF_LIFE,
  HALF_LIFE_RANGE,
  DEFAULT_KEY_HALF_LIFE,
  KEY_HALF_LIFE_RANGE,
  DEFAULT_HARMONOGRAPH_BUFFERS,
  HARMONOGRAPH_BUFFERS_RANGE,
  validateHarmonographBuffers,
  formatHarmonographBuffers,
  DEFAULT_TONE_HALF_LIFE,
  TONE_HALF_LIFE_RANGE,
  validateToneHalfLife,
  formatToneHalfLife,
  DEFAULT_SPIROGRAPH_HISTORY,
  DEFAULT_SPIROGRAPH_NOTES,
  SPIROGRAPH_FADE_RANGE,
  SPIROGRAPH_HISTORY_RANGE,
  SPIROGRAPH_NOTES_RANGE,
  DEFAULT_NOTE_LAYOUT,
  CHROMATIC_RATE_RANGE,
  DECAY_RATE_RANGE,
  NOTE_LAYOUTS,
  DEFAULT_PEAK_DISTANCE,
  PEAK_DISTANCE_RANGE,
  DEFAULT_IMAGE_TYPE,
  DEFAULT_GAUSSIAN,
  DEFAULT_INTERPOLATE,
  DEFAULT_NOTE_COUNT,
  DEFAULT_RESOLUTION,
  DEFAULT_EXTRA_NOTES,
  DEFAULT_THRESHOLD,
  DEFAULT_WINDOW_SIZE,
  EXTRA_NOTES_RANGE,
  IMAGE_TYPES,
  GAUSSIAN_RANGE,
  INTERPOLATE_RANGE,
  NOTE_COUNT_RANGE,
  RESOLUTION_RANGE,
  THRESHOLD_RANGE,
  WINDOW_SIZES,
  formatBeatColoring,
  formatExtraNotes,
  heldNotesCount,
  usesHeldNotes,
  validateExtraNotes,
  DEFAULT_EXPORT_OBJ,
  formatExportObj,
  usesObjExport,
  formatDecayAmount,
  formatChromaticRate,
  formatDecayRate,
  formatPolarNotes,
  formatPolychordCopies,
  formatPolychordNotes,
  formatPolychordRotation,
  formatSpirographFade,
  formatHalfLife,
  formatKeyHalfLife,
  formatSpirographHistory,
  formatSpirographNotes,
  formatWaveCount,
  formatPeakDistance,
  formatGaussian,
  formatInterpolate,
  formatNoteCount,
  formatResolution,
  formatThreshold,
  validatePeakDistance,
  validateDecayAmount,
  validateChromaticRate,
  validateDecayRate,
  validatePolarNotes,
  validatePolychordMaxCopies,
  validatePolychordMinCopies,
  validatePolychordNotes,
  validatePolychordRotation,
  validateSpirographFade,
  validateHalfLife,
  validateKeyHalfLife,
  validateSpirographHistory,
  validateSpirographNotes,
  validateWaveCount,
  validateNoteLayout,
  isChromaticType,
  noteLayoutApplies,
  validateColormap,
  validateBackground,
  hasBackground,
  DEFAULT_BACKGROUND,
  DEFAULT_BACKGROUND_COLOR,
  GLOW_RANGE,
  TRAIL_RANGE,
  DEFAULT_GLOW,
  DEFAULT_TRAIL,
  hasGlowTrails,
  validateGlow,
  validateTrail,
  formatGlow,
  formatTrail,
  validateFile,
  validateFrameRate,
  validateImageType,
  validateGaussian,
  validateInterpolate,
  validateNoteCount,
  validateResolution,
  validateThreshold,
  validateWindowSize,
} from "../utilities/validation";
import {
  colormapHelp,
  backgroundHelp,
  glowHelp,
  trailHelp,
  frameRateHelp,
  imageTypeHelp,
  gaussianHelp,
  beatColoringHelp,
  decayAmountHelp,
  decayExpRateHelp,
  chromaticRateHelp,
  decayRateHelp,
  extraNotesHelp,
  exportObjHelp,
  polarNotesHelp,
  polychordMaxCopiesHelp,
  polychordMinCopiesHelp,
  polychordNotesHelp,
  polychordRotationHelp,
  spirographFadeHelp,
  spirographLoudInsideHelp,
  ripplesSourcesHelp,
  ripplesLifetimeHelp,
  membraneSourcesHelp,
  membraneLifetimeHelp,
  membraneSpreadHelp,
  musicCharacterResponseHelp,
  halfLifeHelp,
  keyHalfLifeHelp,
  toneHalfLifeHelp,
  harmonographBuffersHelp,
  spirographHistoryHelp,
  spirographNotesHelp,
  waveCountHelp,
  noteLayoutHelp,
  peakDistanceHelp,
  interpolateHelp,
  noteCountHelp,
  resolutionHelp,
  thresholdHelp,
  windowSizeHelp,
} from "../utilities/help";
import InfoPopover from "./InfoPopover.vue";
import SettingsGroup from "./SettingsGroup.vue";
import { controlsIn, groupTitle, groupsFor, isOpen, setOpen, type OpenState } from "../utilities/groups";
import type { JobSettings } from "../api";

const props = defineProps<{ busy: boolean; file: File | null; initialImageType?: string }>();
const emit = defineEmits<{ submit: [file: File, settings: JobSettings] }>();

const windowSize = ref<number>(DEFAULT_WINDOW_SIZE);
const frameRateText = ref("30");
const colormap = ref<string>(DEFAULT_COLORMAP);
// the dropdown has the quick colormaps, and the chosen one as well when it was picked in the More dialog, which has a
// color bar for every other colormap
const quickColormaps = QUICK_COLORMAPS.map((value) => COLORMAPS.find((c) => c.value === value)!);
const moreColormaps = COLORMAPS.filter((c) => !QUICK_COLORMAPS.includes(c.value));
const shownColormaps = computed(() => {
  const chosen = moreColormaps.find((c) => c.value === colormap.value);
  return chosen ? [...quickColormaps, chosen] : quickColormaps;
});
const colormapDialog = ref<HTMLDialogElement | null>(null);
function openColormapDialog() {
  colormapDialog.value?.showModal();
}
function closeColormapDialog() {
  colormapDialog.value?.close();
}
function pickColormap(value: string) {
  colormap.value = value;
  closeColormapDialog();
}
// a click on the dimmed page around the dialog (the dialog itself has no padding, so only the backdrop is the dialog)
function onColormapDialogClick(event: MouseEvent) {
  if (event.target === colormapDialog.value) closeColormapDialog();
}
// the Background (feature 050): the default box, and the picked color kept as typed (the chooser and the text field show the same color)
const useDefaultBackground = ref<boolean>(true);
const backgroundText = ref<string>(DEFAULT_BACKGROUND_COLOR);
// the Glow and the Trail length (feature 051) of Spirograph and Polychord: on by default
const glow = ref<number>(DEFAULT_GLOW);
const trail = ref<number>(DEFAULT_TRAIL);
const threshold = ref<number>(DEFAULT_THRESHOLD);
const imageType = ref<string>(props.initialImageType ?? DEFAULT_IMAGE_TYPE);
const resolution = ref<number>(DEFAULT_RESOLUTION);
const noteCount = ref<number>(DEFAULT_NOTE_COUNT);
const interpolate = ref<number>(DEFAULT_INTERPOLATE);
const gaussian = ref<number>(DEFAULT_GAUSSIAN);
const noteLayout = ref<string>(DEFAULT_NOTE_LAYOUT);
const decayRate = ref<number>(DEFAULT_DECAY_RATE);
const chromaticRate = ref<number>(DEFAULT_CHROMATIC_RATE); // the decay rate of Chromatic Decay (1 to 10): its own value, so each type keeps its own
const decayAmounts = ref<number[]>([...DEFAULT_DECAY_AMOUNTS]); // low, medium, high, saturated
const waveCount = ref<number>(DEFAULT_WAVE_COUNT);
const polarNotes = ref<number>(DEFAULT_POLAR_NOTES);
const polychordNotes = ref<number>(DEFAULT_POLYCHORD_NOTES);
const polychordMinCopies = ref<number>(DEFAULT_POLYCHORD_MIN_COPIES);
const polychordMaxCopies = ref<number>(DEFAULT_POLYCHORD_MAX_COPIES);
const polychordRotation = ref<number>(DEFAULT_POLYCHORD_ROTATION);
const spirographNotes = ref<number>(DEFAULT_SPIROGRAPH_NOTES);
const spirographHistory = ref<number>(DEFAULT_SPIROGRAPH_HISTORY);
const spirographFade = ref<number>(DEFAULT_SPIROGRAPH_FADE);
const spirographLoudInside = ref<boolean>(DEFAULT_SPIROGRAPH_LOUD_INSIDE); // the size rule of Spirograph turned round: the loudest curves smallest
const ripplesSources = ref<number>(DEFAULT_RIPPLES_SOURCES); // the notes with a steady wave of Ripples (feature 052)
const ripplesLifetime = ref<number>(DEFAULT_RIPPLES_LIFETIME); // how long a ring of Ripples lives, in seconds
const membraneSources = ref<number>(DEFAULT_MEMBRANE_SOURCES); // the notes with a steady wave of Membrane (feature 053)
const membraneLifetime = ref<number>(DEFAULT_MEMBRANE_LIFETIME); // how long a train of crests of Membrane lives, in seconds
const membraneSpread = ref<number>(DEFAULT_MEMBRANE_SPREAD); // how fast a train of crests widens
const musicCharacterResponse = ref<number>(DEFAULT_MUSIC_CHARACTER_RESPONSE); // the seconds the bars of Music Character look back over (feature 054)
const halfLife = ref<number>(DEFAULT_HALF_LIFE); // the decay half-life of the recent notes of Energy graphs, in seconds (feature 048)
const toneHalfLife = ref<number>(DEFAULT_TONE_HALF_LIFE); // the half-life of the energy votes of the Harmonograph, in seconds
const harmonographBuffers = ref<number>(DEFAULT_HARMONOGRAPH_BUFFERS); // the trail buffers of the Harmonograph
const keyHalfLife = ref<number>(DEFAULT_KEY_HALF_LIFE); // the half-life of the key votes of Energy graphs, in seconds (feature 049)
const extraNotes = ref<number>(DEFAULT_EXTRA_NOTES); // the Extra notes k of the seven pictures that take the n loudest notes (feature 044)
const exportObj = ref<boolean>(DEFAULT_EXPORT_OBJ); // the export of 3D files of Contour and Chromatic Wireframe (feature 045)
const beatColoring = ref<boolean>(DEFAULT_BEAT_COLORING);
const peakDistance = ref<number>(DEFAULT_PEAK_DISTANCE);
const fileError = computed(() => validateFile(props.file));
const windowError = computed(() => validateWindowSize(windowSize.value));
const frameRateError = computed(() => validateFrameRate(frameRateText.value));
const thresholdError = computed(() => validateThreshold(threshold.value));
const imageTypeError = computed(() => validateImageType(imageType.value));
const colormapError = computed(() => validateColormap(colormap.value));
const backgroundApplies = computed(() => hasBackground(imageType.value)); // every picture but Contour
// the color only counts when it is used: not with the default box ticked, and not for Contour
const backgroundError = computed(() => (useDefaultBackground.value || !backgroundApplies.value ? null : validateBackground(backgroundText.value)));
const backgroundValue = computed(() => (useDefaultBackground.value || !backgroundApplies.value ? DEFAULT_BACKGROUND : backgroundText.value.toLowerCase()));
// the chooser only takes a valid color: while the text is being typed it keeps the last valid one
const chooserColor = computed(() => (validateBackground(backgroundText.value) === null && backgroundText.value !== DEFAULT_BACKGROUND ? backgroundText.value.toLowerCase() : DEFAULT_BACKGROUND_COLOR));
// the glow and the trail only count for Spirograph and Polychord
const glowTrailsApply = computed(() => hasGlowTrails(imageType.value));
const glowError = computed(() => (glowTrailsApply.value ? validateGlow(glow.value) : null));
const trailError = computed(() => (glowTrailsApply.value ? validateTrail(trail.value) : null));
function onChooseColor(event: Event) {
  backgroundText.value = (event.target as HTMLInputElement).value;
}
const resolutionError = computed(() => validateResolution(resolution.value));
const noteCountError = computed(() => validateNoteCount(noteCount.value));
const interpolateError = computed(() => validateInterpolate(interpolate.value));
const gaussianError = computed(() => validateGaussian(gaussian.value));
const noteLayoutError = computed(() => validateNoteLayout(noteLayout.value));
const decayRateError = computed(() => validateDecayRate(decayRate.value));
const chromaticRateError = computed(() => validateChromaticRate(chromaticRate.value));
const decayAmountErrors = computed(() => DECAY_LEVELS.map((level, index) => validateDecayAmount(decayAmounts.value[index], level.name)));
const waveCountError = computed(() => validateWaveCount(waveCount.value));
const polarNotesError = computed(() => validatePolarNotes(polarNotes.value));
const polychordNotesError = computed(() => validatePolychordNotes(polychordNotes.value));
const polychordMinCopiesError = computed(() => validatePolychordMinCopies(polychordMinCopies.value));
const polychordMaxCopiesError = computed(() => validatePolychordMaxCopies(polychordMaxCopies.value, polychordMinCopies.value));
const polychordRotationError = computed(() => validatePolychordRotation(polychordRotation.value));
const spirographNotesError = computed(() => validateSpirographNotes(spirographNotes.value));
const spirographHistoryError = computed(() => validateSpirographHistory(spirographHistory.value));
const spirographFadeError = computed(() => validateSpirographFade(spirographFade.value));
const ripplesSourcesError = computed(() => validateRipplesSources(ripplesSources.value));
const ripplesLifetimeError = computed(() => validateRipplesLifetime(ripplesLifetime.value));
const membraneSourcesError = computed(() => validateMembraneSources(membraneSources.value));
const membraneLifetimeError = computed(() => validateMembraneLifetime(membraneLifetime.value));
const membraneSpreadError = computed(() => validateMembraneSpread(membraneSpread.value));
const musicCharacterResponseError = computed(() => validateMusicCharacterResponse(musicCharacterResponse.value));
const halfLifeError = computed(() => validateHalfLife(halfLife.value));
const keyHalfLifeError = computed(() => validateKeyHalfLife(keyHalfLife.value));
const toneHalfLifeError = computed(() => validateToneHalfLife(toneHalfLife.value));
const harmonographBuffersError = computed(() => validateHarmonographBuffers(harmonographBuffers.value));
// n, the number of notes of the chosen picture, limits k; the error only counts for the pictures that use the setting
const heldCount = computed(() => heldNotesCount(imageType.value, polarNotes.value, polychordNotes.value, spirographNotes.value, ripplesSources.value, membraneSources.value));
const extraNotesError = computed(() => (usesHeldNotes(imageType.value) ? validateExtraNotes(extraNotes.value, heldCount.value) : null));
const peakDistanceError = computed(() => validatePeakDistance(peakDistance.value));
const canSubmit = computed(
  () =>
    !fileError.value &&
    !windowError.value &&
    !frameRateError.value &&
    !thresholdError.value &&
    !imageTypeError.value &&
    !colormapError.value &&
    !backgroundError.value &&
    !glowError.value &&
    !trailError.value &&
    !resolutionError.value &&
    !noteCountError.value &&
    !interpolateError.value &&
    !gaussianError.value &&
    !noteLayoutError.value &&
    !decayRateError.value &&
    !chromaticRateError.value &&
    decayAmountErrors.value.every((e) => !e) &&
    !waveCountError.value &&
    !polarNotesError.value &&
    !polychordNotesError.value &&
    !polychordMinCopiesError.value &&
    !polychordMaxCopiesError.value &&
    !polychordRotationError.value &&
    !spirographNotesError.value &&
    !spirographHistoryError.value &&
    !spirographFadeError.value &&
    !halfLifeError.value &&
    !keyHalfLifeError.value &&
    !toneHalfLifeError.value &&
    !harmonographBuffersError.value &&
    !extraNotesError.value &&
    !ripplesSourcesError.value &&
    !ripplesLifetimeError.value &&
    !membraneSourcesError.value &&
    !membraneLifetimeError.value &&
    !membraneSpreadError.value &&
    !musicCharacterResponseError.value &&
    !peakDistanceError.value,
);

// The groups (feature 020). The group of the chosen image type follows the Image type group; a control the type does not use is not
// shown. Every value stays in its ref, so it is kept when a group is folded or the type is changed, and is still sent.
const TYPE_GROUP_IDS = ["contour", "decay", "decay-exp", "polar-chords", "energy-graphs", "chromatic-decay", "chromatic-wireframe", "polychord", "spirograph", "ripples", "membrane", "music-character", "harmonograph"];
const shownGroups = computed(() => groupsFor(imageType.value));
const typeGroup = computed(() => shownGroups.value.find((id) => TYPE_GROUP_IDS.includes(id)));
const showImageSmoothing = computed(() => shownGroups.value.includes("image-smoothing"));
const showHeldNotes = computed(() => shownGroups.value.includes("held-notes"));
const showObjExport = computed(() => shownGroups.value.includes("obj-export"));
const showBackground = computed(() => shownGroups.value.includes("background")); // feature 050
const showGlowTrails = computed(() => shownGroups.value.includes("glow-trails")); // feature 051
// the Local peaks group has one of two ids: local-peaks (Contour: with the checkbox) or concentric-peaks (Decay, Decay Exp, Polar Chords, Chromatic Decay, Chromatic Wireframe and Polychord: without; the id is from the first picture that had it)
const showNoteLayout = computed(() => noteLayoutApplies(imageType.value));
const peaksGroup = computed(() => shownGroups.value.find((id) => id === "local-peaks" || id === "concentric-peaks") ?? "");
function inTypeGroup(control: string): boolean {
  return typeGroup.value !== undefined && controlsIn(typeGroup.value).includes(control);
}

// Which groups are open: every group starts open; the state is only kept in memory.
const openState = reactive<Record<string, boolean>>({});
function onToggle(id: string, open: boolean) {
  Object.assign(openState, setOpen(openState as OpenState, id, open));
}

// A group is flagged "needs attention" when one of its controls has a value that is not allowed (the same errors that disable Create frames).
const analysisProblem = computed(() => !!(windowError.value || frameRateError.value));
const colormapProblem = computed(() => !!colormapError.value);
const backgroundProblem = computed(() => !!backgroundError.value);
const glowTrailsProblem = computed(() => !!(glowError.value || trailError.value));
const imageTypeProblem = computed(() => !!imageTypeError.value);
const typeGroupProblem = computed(
  () =>
    (inTypeGroup("threshold") && !!thresholdError.value) ||
    (inTypeGroup("notes") && !!noteCountError.value) ||
    (inTypeGroup("decay-rate") && !!decayRateError.value) ||
    (inTypeGroup("chromatic-decay-rate") && !!chromaticRateError.value) ||
    (inTypeGroup("decay-low") && decayAmountErrors.value.some((e) => !!e)) ||
    (inTypeGroup("polar-notes") && !!polarNotesError.value) ||
    (inTypeGroup("polychord-notes") && !!polychordNotesError.value) ||
    (inTypeGroup("polychord-min-copies") && !!polychordMinCopiesError.value) ||
    (inTypeGroup("polychord-max-copies") && !!polychordMaxCopiesError.value) ||
    (inTypeGroup("polychord-rotation") && !!polychordRotationError.value) ||
    (inTypeGroup("spirograph-notes") && !!spirographNotesError.value) ||
    (inTypeGroup("spirograph-history") && !!spirographHistoryError.value) ||
    (inTypeGroup("spirograph-fade") && !!spirographFadeError.value) ||
    (inTypeGroup("ripples-sources") && !!ripplesSourcesError.value) ||
    (inTypeGroup("ripples-lifetime") && !!ripplesLifetimeError.value) ||
    (inTypeGroup("membrane-sources") && !!membraneSourcesError.value) ||
    (inTypeGroup("membrane-lifetime") && !!membraneLifetimeError.value) ||
    (inTypeGroup("membrane-spread") && !!membraneSpreadError.value) ||
    (inTypeGroup("music-character-response") && !!musicCharacterResponseError.value) ||
    (inTypeGroup("half-life") && !!halfLifeError.value) ||
    (inTypeGroup("key-half-life") && !!keyHalfLifeError.value) ||
    (inTypeGroup("tone-half-life") && !!toneHalfLifeError.value) ||
    (inTypeGroup("harmonograph-buffers") && !!harmonographBuffersError.value) ||
    (inTypeGroup("wave-count") && !!waveCountError.value),
);
const noteLayoutProblem = computed(() => !!noteLayoutError.value);
const heldNotesProblem = computed(() => !!extraNotesError.value);
const localPeaksProblem = computed(() => !!peakDistanceError.value);
const imageSmoothingProblem = computed(() => !!(resolutionError.value || interpolateError.value || gaussianError.value));

function onSubmit() {
  if (!canSubmit.value || !props.file) return;
  emit("submit", props.file, {
    windowSize: windowSize.value,
    frameRate: Number(frameRateText.value),
    threshold: threshold.value,
    imageType: imageType.value,
    colormap: colormap.value,
    resolution: resolution.value,
    noteCount: noteCount.value,
    interpolate: interpolate.value,
    gaussian: gaussian.value,
    noteLayout: noteLayout.value,
    decayRate: isChromaticType(imageType.value) ? chromaticRate.value : decayRate.value,
    decayLow: decayAmounts.value[0],
    decayMedium: decayAmounts.value[1],
    decayHigh: decayAmounts.value[2],
    decaySaturated: decayAmounts.value[3],
    waveCount: waveCount.value,
    polarNotes: polarNotes.value,
    polychordNotes: polychordNotes.value,
    polychordMinCopies: polychordMinCopies.value,
    polychordMaxCopies: polychordMaxCopies.value,
    polychordRotation: polychordRotation.value,
    spirographNotes: spirographNotes.value,
    spirographHistory: spirographHistory.value,
    spirographFade: spirographFade.value,
    spirographLoudInside: spirographLoudInside.value,
    ripplesSources: ripplesSources.value,
    ripplesLifetime: ripplesLifetime.value,
    membraneSources: membraneSources.value,
    membraneLifetime: membraneLifetime.value,
    membraneSpread: membraneSpread.value,
    musicCharacterResponse: musicCharacterResponse.value,
    halfLife: halfLife.value,
    keyHalfLife: keyHalfLife.value,
    toneHalfLife: toneHalfLife.value,
    harmonographBuffers: harmonographBuffers.value,
    background: backgroundValue.value,
    glow: glow.value,
    trail: trail.value,
    extraNotes: extraNotes.value,
    exportObj: usesObjExport(imageType.value) && exportObj.value, // a stale check is never sent as true for a picture without the export
    beatColoring: beatColoring.value,
    peakDistance: peakDistance.value,
  });
}
</script>

<template>
  <form class="settings" @submit.prevent="onSubmit">
    <SettingsGroup
      id="analysis"
      :title="groupTitle('analysis')"
      :open="isOpen(openState, 'analysis')"
      :problem="analysisProblem"
      @toggle="onToggle('analysis', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="window-size">FFT Window size</label>
          <InfoPopover label="window size" :text="windowSizeHelp" />
        </div>
        <select id="window-size" v-model.number="windowSize" :disabled="busy">
          <option v-for="size in WINDOW_SIZES" :key="size" :value="size">{{ size }}</option>
        </select>
        <small v-if="windowError" class="error">{{ windowError }}</small>
      </div>

      <div class="field">
        <div class="field-head">
          <label for="frame-rate">Frame rate (FPS)</label>
          <InfoPopover label="frame rate" :text="frameRateHelp" />
        </div>
        <input id="frame-rate" v-model="frameRateText" type="number" step="any" inputmode="decimal" :disabled="busy" />
        <small v-if="frameRateError" class="error">{{ frameRateError }}</small>
      </div>
    </SettingsGroup>

    <SettingsGroup
      id="colormap"
      :title="groupTitle('colormap')"
      :open="isOpen(openState, 'colormap')"
      :problem="colormapProblem"
      @toggle="onToggle('colormap', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="colormap">Colormap</label>
          <InfoPopover label="colormap" :text="colormapHelp" />
        </div>
        <div class="colormap-pick">
          <select id="colormap" v-model="colormap" :disabled="busy">
            <option v-for="map in shownColormaps" :key="map.value" :value="map.value">{{ map.label }}</option>
          </select>
          <button type="button" class="colormap-more" aria-haspopup="dialog" :disabled="busy" @click="openColormapDialog">More…</button>
        </div>
        <span class="colormap-bar" :style="{ background: colormapGradient(colormap) }" aria-hidden="true"></span>
        <small v-if="colormapError" class="error">{{ colormapError }}</small>
        <dialog ref="colormapDialog" class="colormap-dialog" aria-labelledby="colormap-dialog-title" @click="onColormapDialogClick">
          <div class="colormap-dialog-body">
            <h3 id="colormap-dialog-title">More colormaps</h3>
            <div class="colormap-choices">
              <button
                v-for="map in moreColormaps"
                :key="map.value"
                type="button"
                class="colormap-choice"
                :class="{ chosen: map.value === colormap }"
                :aria-pressed="map.value === colormap"
                :data-colormap="map.value"
                @click="pickColormap(map.value)"
              >
                <span class="colormap-name">{{ map.label }}</span>
                <span class="colormap-bar" :style="{ background: colormapGradient(map.value) }" aria-hidden="true"></span>
              </button>
            </div>
            <button type="button" class="colormap-close" @click="closeColormapDialog">Close</button>
          </div>
        </dialog>
      </div>
    </SettingsGroup>

    <SettingsGroup
      id="image-type"
      :title="groupTitle('image-type')"
      :open="isOpen(openState, 'image-type')"
      :problem="imageTypeProblem"
      @toggle="onToggle('image-type', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="image-type">Image type</label>
          <InfoPopover label="image type" :text="imageTypeHelp" />
        </div>
        <select id="image-type" v-model="imageType" :disabled="busy">
          <option v-for="type in IMAGE_TYPES" :key="type.value" :value="type.value">{{ type.label }}</option>
        </select>
        <small v-if="imageTypeError" class="error">{{ imageTypeError }}</small>
      </div>
    </SettingsGroup>

    <!-- the group of the chosen image type (Contour, Decay, ...); a control that the type does not use is not shown -->
    <SettingsGroup
      v-if="typeGroup"
      :id="typeGroup"
      :title="groupTitle(typeGroup)"
      :open="isOpen(openState, typeGroup)"
      :problem="typeGroupProblem"
      @toggle="onToggle(typeGroup, $event)"
    >
      <div v-if="inTypeGroup('threshold')" class="field">
        <div class="field-head">
          <label for="threshold">Threshold</label>
          <InfoPopover label="threshold" :text="thresholdHelp" />
          <output class="slider-value" for="threshold">{{ formatThreshold(threshold) }}</output>
        </div>
        <input
          id="threshold"
          v-model.number="threshold"
          type="range"
          :min="THRESHOLD_RANGE.min"
          :max="THRESHOLD_RANGE.max"
          :step="THRESHOLD_RANGE.step"
          :disabled="busy"
        />
        <small v-if="thresholdError" class="error">{{ thresholdError }}</small>
      </div>

      <div v-if="inTypeGroup('notes')" class="field">
        <div class="field-head">
          <label for="notes">Notes</label>
          <InfoPopover label="notes" :text="noteCountHelp" />
          <output class="slider-value" for="notes">{{ formatNoteCount(noteCount) }}</output>
        </div>
        <input
          id="notes"
          v-model.number="noteCount"
          type="range"
          :min="NOTE_COUNT_RANGE.min"
          :max="NOTE_COUNT_RANGE.max"
          :step="NOTE_COUNT_RANGE.step"
          :disabled="busy"
        />
        <small v-if="noteCountError" class="error">{{ noteCountError }}</small>
      </div>

      <div v-if="inTypeGroup('polar-notes')" class="field">
        <div class="field-head">
          <label for="polar-notes">Notes shown</label>
          <InfoPopover label="notes shown" :text="polarNotesHelp" />
          <output class="slider-value" for="polar-notes">{{ formatPolarNotes(polarNotes) }}</output>
        </div>
        <input
          id="polar-notes"
          v-model.number="polarNotes"
          type="range"
          :min="POLAR_NOTES_RANGE.min"
          :max="POLAR_NOTES_RANGE.max"
          :step="POLAR_NOTES_RANGE.step"
          :disabled="busy"
        />
        <small v-if="polarNotesError" class="error">{{ polarNotesError }}</small>
      </div>

      <div v-if="inTypeGroup('polychord-notes')" class="field">
        <div class="field-head">
          <label for="polychord-notes">Number of notes</label>
          <InfoPopover label="number of notes" :text="polychordNotesHelp" />
          <output class="slider-value" for="polychord-notes">{{ formatPolychordNotes(polychordNotes) }}</output>
        </div>
        <input
          id="polychord-notes"
          v-model.number="polychordNotes"
          type="range"
          :min="POLYCHORD_NOTES_RANGE.min"
          :max="POLYCHORD_NOTES_RANGE.max"
          :step="POLYCHORD_NOTES_RANGE.step"
          :disabled="busy"
        />
        <small v-if="polychordNotesError" class="error">{{ polychordNotesError }}</small>
      </div>

      <div v-if="inTypeGroup('polychord-min-copies')" class="field">
        <div class="field-head">
          <label for="polychord-min-copies">Copies (minimum)</label>
          <InfoPopover label="minimum copies" :text="polychordMinCopiesHelp" />
          <output class="slider-value" for="polychord-min-copies">{{ formatPolychordCopies(polychordMinCopies) }}</output>
        </div>
        <input
          id="polychord-min-copies"
          v-model.number="polychordMinCopies"
          type="range"
          :min="POLYCHORD_COPIES_RANGE.min"
          :max="POLYCHORD_COPIES_RANGE.max"
          :step="POLYCHORD_COPIES_RANGE.step"
          :disabled="busy"
        />
        <small v-if="polychordMinCopiesError" class="error">{{ polychordMinCopiesError }}</small>
      </div>

      <div v-if="inTypeGroup('polychord-max-copies')" class="field">
        <div class="field-head">
          <label for="polychord-max-copies">Copies (maximum)</label>
          <InfoPopover label="maximum copies" :text="polychordMaxCopiesHelp" />
          <output class="slider-value" for="polychord-max-copies">{{ formatPolychordCopies(polychordMaxCopies) }}</output>
        </div>
        <input
          id="polychord-max-copies"
          v-model.number="polychordMaxCopies"
          type="range"
          :min="POLYCHORD_COPIES_RANGE.min"
          :max="POLYCHORD_COPIES_RANGE.max"
          :step="POLYCHORD_COPIES_RANGE.step"
          :disabled="busy"
        />
        <small v-if="polychordMaxCopiesError" class="error">{{ polychordMaxCopiesError }}</small>
      </div>

      <div v-if="inTypeGroup('polychord-rotation')" class="field">
        <div class="field-head">
          <label for="polychord-rotation">Rotation</label>
          <InfoPopover label="rotation" :text="polychordRotationHelp" />
          <output class="slider-value" for="polychord-rotation">{{ formatPolychordRotation(polychordRotation) }}</output>
        </div>
        <input
          id="polychord-rotation"
          v-model.number="polychordRotation"
          type="range"
          :min="POLYCHORD_ROTATION_RANGE.min"
          :max="POLYCHORD_ROTATION_RANGE.max"
          :step="POLYCHORD_ROTATION_RANGE.step"
          :disabled="busy"
        />
        <small v-if="polychordRotationError" class="error">{{ polychordRotationError }}</small>
      </div>

      <div v-if="inTypeGroup('spirograph-notes')" class="field">
        <div class="field-head">
          <label for="spirograph-notes">Number of notes</label>
          <InfoPopover label="number of notes" :text="spirographNotesHelp" />
          <output class="slider-value" for="spirograph-notes">{{ formatSpirographNotes(spirographNotes) }}</output>
        </div>
        <input
          id="spirograph-notes"
          v-model.number="spirographNotes"
          type="range"
          :min="SPIROGRAPH_NOTES_RANGE.min"
          :max="SPIROGRAPH_NOTES_RANGE.max"
          :step="SPIROGRAPH_NOTES_RANGE.step"
          :disabled="busy"
        />
        <small v-if="spirographNotesError" class="error">{{ spirographNotesError }}</small>
      </div>

      <div v-if="inTypeGroup('spirograph-history')" class="field">
        <div class="field-head">
          <label for="spirograph-history">History length</label>
          <InfoPopover label="history length" :text="spirographHistoryHelp" />
          <output class="slider-value" for="spirograph-history">{{ formatSpirographHistory(spirographHistory) }}</output>
        </div>
        <input
          id="spirograph-history"
          v-model.number="spirographHistory"
          type="range"
          :min="SPIROGRAPH_HISTORY_RANGE.min"
          :max="SPIROGRAPH_HISTORY_RANGE.max"
          :step="SPIROGRAPH_HISTORY_RANGE.step"
          :disabled="busy"
        />
        <small v-if="spirographHistoryError" class="error">{{ spirographHistoryError }}</small>
      </div>

      <div v-if="inTypeGroup('spirograph-fade')" class="field">
        <div class="field-head">
          <label for="spirograph-fade">History fade</label>
          <InfoPopover label="history fade" :text="spirographFadeHelp" />
          <output class="slider-value" for="spirograph-fade">{{ formatSpirographFade(spirographFade) }}</output>
        </div>
        <input
          id="spirograph-fade"
          v-model.number="spirographFade"
          type="range"
          :min="SPIROGRAPH_FADE_RANGE.min"
          :max="SPIROGRAPH_FADE_RANGE.max"
          :step="SPIROGRAPH_FADE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="spirographFadeError" class="error">{{ spirographFadeError }}</small>
      </div>
      <div v-if="inTypeGroup('spirograph-loud-inside')" class="field">
        <div class="field-head">
          <label for="spirograph-loud-inside">Loud notes inside</label>
          <InfoPopover label="loud notes inside" :text="spirographLoudInsideHelp" />
          <output class="slider-value" for="spirograph-loud-inside">{{ formatSpirographLoudInside(spirographLoudInside) }}</output>
        </div>
        <input id="spirograph-loud-inside" v-model="spirographLoudInside" type="checkbox" :disabled="busy" />
      </div>
      <div v-if="inTypeGroup('ripples-sources')" class="field">
        <div class="field-head">
          <label for="ripples-sources">Number of sources</label>
          <InfoPopover label="number of sources" :text="ripplesSourcesHelp" />
          <output class="slider-value" for="ripples-sources">{{ formatRipplesSources(ripplesSources) }}</output>
        </div>
        <input
          id="ripples-sources"
          v-model.number="ripplesSources"
          type="range"
          :min="RIPPLES_SOURCES_RANGE.min"
          :max="RIPPLES_SOURCES_RANGE.max"
          :step="RIPPLES_SOURCES_RANGE.step"
          :disabled="busy"
        />
        <small v-if="ripplesSourcesError" class="error">{{ ripplesSourcesError }}</small>
      </div>
      <div v-if="inTypeGroup('ripples-lifetime')" class="field">
        <div class="field-head">
          <label for="ripples-lifetime">Ring lifetime</label>
          <InfoPopover label="ring lifetime" :text="ripplesLifetimeHelp" />
          <output class="slider-value" for="ripples-lifetime">{{ formatRipplesLifetime(ripplesLifetime) }}</output>
        </div>
        <input
          id="ripples-lifetime"
          v-model.number="ripplesLifetime"
          type="range"
          :min="RIPPLES_LIFETIME_RANGE.min"
          :max="RIPPLES_LIFETIME_RANGE.max"
          :step="RIPPLES_LIFETIME_RANGE.step"
          :disabled="busy"
        />
        <small v-if="ripplesLifetimeError" class="error">{{ ripplesLifetimeError }}</small>
      </div>
      <div v-if="inTypeGroup('membrane-sources')" class="field">
        <div class="field-head">
          <label for="membrane-sources">Number of sources</label>
          <InfoPopover label="number of sources" :text="membraneSourcesHelp" />
          <output class="slider-value" for="membrane-sources">{{ formatMembraneSources(membraneSources) }}</output>
        </div>
        <input
          id="membrane-sources"
          v-model.number="membraneSources"
          type="range"
          :min="MEMBRANE_SOURCES_RANGE.min"
          :max="MEMBRANE_SOURCES_RANGE.max"
          :step="MEMBRANE_SOURCES_RANGE.step"
          :disabled="busy"
        />
        <small v-if="membraneSourcesError" class="error">{{ membraneSourcesError }}</small>
      </div>
      <div v-if="inTypeGroup('membrane-lifetime')" class="field">
        <div class="field-head">
          <label for="membrane-lifetime">Ring lifetime</label>
          <InfoPopover label="ring lifetime" :text="membraneLifetimeHelp" />
          <output class="slider-value" for="membrane-lifetime">{{ formatMembraneLifetime(membraneLifetime) }}</output>
        </div>
        <input
          id="membrane-lifetime"
          v-model.number="membraneLifetime"
          type="range"
          :min="MEMBRANE_LIFETIME_RANGE.min"
          :max="MEMBRANE_LIFETIME_RANGE.max"
          :step="MEMBRANE_LIFETIME_RANGE.step"
          :disabled="busy"
        />
        <small v-if="membraneLifetimeError" class="error">{{ membraneLifetimeError }}</small>
      </div>
      <div v-if="inTypeGroup('membrane-spread')" class="field">
        <div class="field-head">
          <label for="membrane-spread">Spread</label>
          <InfoPopover label="spread" :text="membraneSpreadHelp" />
          <output class="slider-value" for="membrane-spread">{{ formatMembraneSpread(membraneSpread) }}</output>
        </div>
        <input
          id="membrane-spread"
          v-model.number="membraneSpread"
          type="range"
          :min="MEMBRANE_SPREAD_RANGE.min"
          :max="MEMBRANE_SPREAD_RANGE.max"
          :step="MEMBRANE_SPREAD_RANGE.step"
          :disabled="busy"
        />
        <small v-if="membraneSpreadError" class="error">{{ membraneSpreadError }}</small>
      </div>
      <div v-if="inTypeGroup('music-character-response')" class="field">
        <div class="field-head">
          <label for="music-character-response">Response time</label>
          <InfoPopover label="response time" :text="musicCharacterResponseHelp" />
          <output class="slider-value" for="music-character-response">{{ formatMusicCharacterResponse(musicCharacterResponse) }}</output>
        </div>
        <input
          id="music-character-response"
          v-model.number="musicCharacterResponse"
          type="range"
          :min="MUSIC_CHARACTER_RESPONSE_RANGE.min"
          :max="MUSIC_CHARACTER_RESPONSE_RANGE.max"
          :step="MUSIC_CHARACTER_RESPONSE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="musicCharacterResponseError" class="error">{{ musicCharacterResponseError }}</small>
      </div>

      <div v-if="inTypeGroup('harmonograph-buffers')" class="field">
        <div class="field-head">
          <label for="harmonograph-buffers">Trail buffers</label>
          <InfoPopover label="trail buffers" :text="harmonographBuffersHelp" />
          <output class="slider-value" for="harmonograph-buffers">{{ formatHarmonographBuffers(harmonographBuffers) }}</output>
        </div>
        <input
          id="harmonograph-buffers"
          v-model.number="harmonographBuffers"
          type="range"
          :min="HARMONOGRAPH_BUFFERS_RANGE.min"
          :max="HARMONOGRAPH_BUFFERS_RANGE.max"
          :step="HARMONOGRAPH_BUFFERS_RANGE.step"
          :disabled="busy"
        />
        <small v-if="harmonographBuffersError" class="error">{{ harmonographBuffersError }}</small>
      </div>

      <div v-if="inTypeGroup('half-life')" class="field">
        <div class="field-head">
          <label for="half-life">Decay half-life</label>
          <InfoPopover label="decay half-life" :text="halfLifeHelp" />
          <output class="slider-value" for="half-life">{{ formatHalfLife(halfLife) }}</output>
        </div>
        <input
          id="half-life"
          v-model.number="halfLife"
          type="range"
          :min="HALF_LIFE_RANGE.min"
          :max="HALF_LIFE_RANGE.max"
          :step="HALF_LIFE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="halfLifeError" class="error">{{ halfLifeError }}</small>
      </div>

      <div v-if="inTypeGroup('key-half-life')" class="field">
        <div class="field-head">
          <label for="key-half-life">Key half-life</label>
          <InfoPopover label="key half-life" :text="keyHalfLifeHelp" />
          <output class="slider-value" for="key-half-life">{{ formatKeyHalfLife(keyHalfLife) }}</output>
        </div>
        <input
          id="key-half-life"
          v-model.number="keyHalfLife"
          type="range"
          :min="KEY_HALF_LIFE_RANGE.min"
          :max="KEY_HALF_LIFE_RANGE.max"
          :step="KEY_HALF_LIFE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="keyHalfLifeError" class="error">{{ keyHalfLifeError }}</small>
      </div>

      <div v-if="inTypeGroup('tone-half-life')" class="field">
        <div class="field-head">
          <label for="tone-half-life">Tone half-life</label>
          <InfoPopover label="tone half-life" :text="toneHalfLifeHelp" />
          <output class="slider-value" for="tone-half-life">{{ formatToneHalfLife(toneHalfLife) }}</output>
        </div>
        <input
          id="tone-half-life"
          v-model.number="toneHalfLife"
          type="range"
          :min="TONE_HALF_LIFE_RANGE.min"
          :max="TONE_HALF_LIFE_RANGE.max"
          :step="TONE_HALF_LIFE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="toneHalfLifeError" class="error">{{ toneHalfLifeError }}</small>
      </div>

      <div v-if="inTypeGroup('decay-rate')" class="field">
        <div class="field-head">
          <label for="decay-rate">Decay rate</label>
          <InfoPopover label="decay rate" :text="imageType === 'decay-exp' ? decayExpRateHelp : decayRateHelp" />
          <output class="slider-value" for="decay-rate">{{ formatDecayRate(decayRate) }}</output>
        </div>
        <input
          id="decay-rate"
          v-model.number="decayRate"
          type="range"
          :min="DECAY_RATE_RANGE.min"
          :max="DECAY_RATE_RANGE.max"
          :step="DECAY_RATE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="decayRateError" class="error">{{ decayRateError }}</small>
      </div>

      <div v-if="inTypeGroup('chromatic-decay-rate')" class="field">
        <div class="field-head">
          <label for="chromatic-decay-rate">Decay rate</label>
          <InfoPopover label="decay rate" :text="chromaticRateHelp" />
          <output class="slider-value" for="chromatic-decay-rate">{{ formatChromaticRate(chromaticRate) }}</output>
        </div>
        <input
          id="chromatic-decay-rate"
          v-model.number="chromaticRate"
          type="range"
          :min="CHROMATIC_RATE_RANGE.min"
          :max="CHROMATIC_RATE_RANGE.max"
          :step="CHROMATIC_RATE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="chromaticRateError" class="error">{{ chromaticRateError }}</small>
      </div>

      <template v-for="(level, index) in DECAY_LEVELS" :key="level.control">
        <div v-if="inTypeGroup(level.control)" class="field">
          <div class="field-head">
            <label :for="level.control">{{ level.label }}</label>
            <InfoPopover :label="level.label.toLowerCase() + ' decay'" :text="decayAmountHelp[level.name]" />
            <output class="slider-value" :for="level.control">{{ formatDecayAmount(decayAmounts[index]) }}</output>
          </div>
          <input
            :id="level.control"
            v-model.number="decayAmounts[index]"
            type="range"
            :min="DECAY_AMOUNT_RANGE.min"
            :max="DECAY_AMOUNT_RANGE.max"
            :step="DECAY_AMOUNT_RANGE.step"
            :disabled="busy"
          />
          <small v-if="decayAmountErrors[index]" class="error">{{ decayAmountErrors[index] }}</small>
        </div>
      </template>

      <div v-if="inTypeGroup('wave-count')" class="field">
        <div class="field-head">
          <label for="wave-count">Wave count</label>
          <InfoPopover label="wave count" :text="waveCountHelp" />
          <output class="slider-value" for="wave-count">{{ formatWaveCount(waveCount) }}</output>
        </div>
        <input
          id="wave-count"
          v-model.number="waveCount"
          type="range"
          :min="WAVE_COUNT_RANGE.min"
          :max="WAVE_COUNT_RANGE.max"
          :step="WAVE_COUNT_RANGE.step"
          :disabled="busy"
        />
        <small v-if="waveCountError" class="error">{{ waveCountError }}</small>
      </div>
    </SettingsGroup>

    <SettingsGroup
      v-if="showHeldNotes"
      id="held-notes"
      :title="groupTitle('held-notes')"
      :open="isOpen(openState, 'held-notes')"
      :problem="heldNotesProblem"
      @toggle="onToggle('held-notes', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="extra-notes">Extra notes (k)</label>
          <InfoPopover label="extra notes" :text="extraNotesHelp" />
          <output class="slider-value" for="extra-notes">{{ formatExtraNotes(extraNotes) }}</output>
        </div>
        <input
          id="extra-notes"
          v-model.number="extraNotes"
          type="range"
          :min="EXTRA_NOTES_RANGE.min"
          :max="heldCount"
          :step="EXTRA_NOTES_RANGE.step"
          :disabled="busy"
        />
        <small v-if="extraNotesError" class="error">{{ extraNotesError }}</small>
      </div>
    </SettingsGroup>

    <SettingsGroup
      v-if="showObjExport"
      id="obj-export"
      :title="groupTitle('obj-export')"
      :open="isOpen(openState, 'obj-export')"
      :problem="false"
      @toggle="onToggle('obj-export', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="export-obj">Export 3D files (.obj)</label>
          <InfoPopover label="3D export" :text="exportObjHelp" />
          <output class="slider-value" for="export-obj">{{ formatExportObj(exportObj) }}</output>
        </div>
        <input id="export-obj" v-model="exportObj" type="checkbox" :disabled="busy" />
      </div>
    </SettingsGroup>

    <SettingsGroup
      v-if="showNoteLayout"
      id="note-layout"
      :title="groupTitle('note-layout')"
      :open="isOpen(openState, 'note-layout')"
      :problem="noteLayoutProblem"
      @toggle="onToggle('note-layout', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="note-layout">Note layout</label>
          <InfoPopover label="note layout" :text="noteLayoutHelp" />
        </div>
        <select id="note-layout" v-model="noteLayout" :disabled="busy">
          <option v-for="layout in NOTE_LAYOUTS" :key="layout.value" :value="layout.value">{{ layout.label }}</option>
        </select>
        <small v-if="noteLayoutError" class="error">{{ noteLayoutError }}</small>
      </div>
    </SettingsGroup>

    <SettingsGroup
      v-if="peaksGroup"
      :id="peaksGroup"
      :title="groupTitle(peaksGroup)"
      :open="isOpen(openState, peaksGroup)"
      :problem="localPeaksProblem"
      @toggle="onToggle(peaksGroup, $event)"
    >
      <div v-if="peaksGroup === 'local-peaks'" class="field">
        <div class="field-head">
          <label for="beat-coloring">Beat coloring</label>
          <InfoPopover label="beat coloring" :text="beatColoringHelp" />
          <output class="slider-value" for="beat-coloring">{{ formatBeatColoring(beatColoring) }}</output>
        </div>
        <input id="beat-coloring" v-model="beatColoring" type="checkbox" :disabled="busy" />
      </div>

      <div class="field">
        <div class="field-head">
          <label for="peak-distance">Minimum distance</label>
          <InfoPopover label="minimum distance" :text="peakDistanceHelp" />
          <output class="slider-value" for="peak-distance">{{ formatPeakDistance(peakDistance) }}</output>
        </div>
        <input
          id="peak-distance"
          v-model.number="peakDistance"
          type="range"
          :min="PEAK_DISTANCE_RANGE.min"
          :max="PEAK_DISTANCE_RANGE.max"
          :step="PEAK_DISTANCE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="peakDistanceError" class="error">{{ peakDistanceError }}</small>
      </div>
    </SettingsGroup>

    <SettingsGroup
      v-if="showImageSmoothing"
      id="image-smoothing"
      :title="groupTitle('image-smoothing')"
      :open="isOpen(openState, 'image-smoothing')"
      :problem="imageSmoothingProblem"
      @toggle="onToggle('image-smoothing', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="resolution">Oversampling</label>
          <InfoPopover label="oversampling" :text="resolutionHelp" />
          <output class="slider-value" for="resolution">{{ formatResolution(resolution) }}</output>
        </div>
        <input
          id="resolution"
          v-model.number="resolution"
          type="range"
          :min="RESOLUTION_RANGE.min"
          :max="RESOLUTION_RANGE.max"
          :step="RESOLUTION_RANGE.step"
          :disabled="busy"
        />
        <small v-if="resolutionError" class="error">{{ resolutionError }}</small>
      </div>

      <div class="field">
        <div class="field-head">
          <label for="interpolate">Interpolate</label>
          <InfoPopover label="interpolate" :text="interpolateHelp" />
          <output class="slider-value" for="interpolate">{{ formatInterpolate(interpolate) }}</output>
        </div>
        <input
          id="interpolate"
          v-model.number="interpolate"
          type="range"
          :min="INTERPOLATE_RANGE.min"
          :max="INTERPOLATE_RANGE.max"
          :step="INTERPOLATE_RANGE.step"
          :disabled="busy"
        />
        <small v-if="interpolateError" class="error">{{ interpolateError }}</small>
      </div>

      <div class="field">
        <div class="field-head">
          <label for="gaussian">Gaussian smoothing</label>
          <InfoPopover label="gaussian smoothing" :text="gaussianHelp" />
          <output class="slider-value" for="gaussian">{{ formatGaussian(gaussian) }}</output>
        </div>
        <input
          id="gaussian"
          v-model.number="gaussian"
          type="range"
          :min="GAUSSIAN_RANGE.min"
          :max="GAUSSIAN_RANGE.max"
          :step="GAUSSIAN_RANGE.step"
          :disabled="busy"
        />
        <small v-if="gaussianError" class="error">{{ gaussianError }}</small>
      </div>
    </SettingsGroup>


    <SettingsGroup
      v-if="showGlowTrails"
      id="glow-trails"
      :title="groupTitle('glow-trails')"
      :open="isOpen(openState, 'glow-trails')"
      :problem="glowTrailsProblem"
      @toggle="onToggle('glow-trails', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="glow">Glow</label>
          <InfoPopover label="glow" :text="glowHelp" />
          <output class="slider-value" for="glow">{{ formatGlow(glow) }}</output>
        </div>
        <input id="glow" v-model.number="glow" type="range" :min="GLOW_RANGE.min" :max="GLOW_RANGE.max" :step="GLOW_RANGE.step" :disabled="busy" />
        <small v-if="glowError" class="error">{{ glowError }}</small>
      </div>

      <div class="field">
        <div class="field-head">
          <label for="trail">Trail length</label>
          <InfoPopover label="trail length" :text="trailHelp" />
          <output class="slider-value" for="trail">{{ formatTrail(trail) }}</output>
        </div>
        <input id="trail" v-model.number="trail" type="range" :min="TRAIL_RANGE.min" :max="TRAIL_RANGE.max" :step="TRAIL_RANGE.step" :disabled="busy" />
        <small v-if="trailError" class="error">{{ trailError }}</small>
      </div>
    </SettingsGroup>

    <SettingsGroup
      v-if="showBackground"
      id="background"
      :title="groupTitle('background')"
      :open="isOpen(openState, 'background')"
      :problem="backgroundProblem"
      @toggle="onToggle('background', $event)"
    >
      <div class="field">
        <div class="field-head">
          <label for="background">Default background</label>
          <InfoPopover label="background" :text="backgroundHelp" />
        </div>
        <input id="background" v-model="useDefaultBackground" type="checkbox" :disabled="busy" />
        <div v-if="!useDefaultBackground" class="background-pick">
          <input id="background-color" type="color" aria-label="Background color" :value="chooserColor" :disabled="busy" @input="onChooseColor" />
          <input
            id="background-text"
            v-model.trim="backgroundText"
            type="text"
            aria-label="Background color as hex"
            maxlength="7"
            spellcheck="false"
            :disabled="busy"
          />
        </div>
        <small v-if="backgroundError" class="error">{{ backgroundError }}</small>
      </div>
    </SettingsGroup>
    <button type="submit" :disabled="!canSubmit || busy">{{ busy ? "Working…" : "Create frames" }}</button>
  </form>
</template>

<style scoped>
.settings {
  display: grid;
  gap: 0.75rem;
}
.field {
  display: grid;
  gap: 0.25rem;
  align-content: start;
  min-width: 0;
}
.field-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 0.2rem 0.35rem;
}
.field-head label {
  font-family: var(--label-font);
  font-size: var(--label-size);
}
.field input:not([type="range"]):not([type="checkbox"]),
.field select {
  width: 100%;
  box-sizing: border-box;
}
.field input[type="range"] {
  width: 100%;
  box-sizing: border-box;
  margin: 0;
}
.field input[type="checkbox"] {
  justify-self: start;
}
/* the Background (feature 050): the color chooser and its hex text side by side */
.background-pick {
  display: flex;
  gap: 0.35rem;
  align-items: center;
}
.field .background-pick input[type="color"] {
  width: 2.5rem;
  height: 1.8rem;
  padding: 0;
  flex: none;
}
.field .background-pick input[type="text"] {
  width: 6rem;
  font-variant-numeric: tabular-nums;
}
/* the colormap: the dropdown and the More button side by side, the color bar of the chosen colormap under them, and the
   More dialog with a color bar to click for every other colormap */
.colormap-pick {
  display: flex;
  gap: 0.35rem;
  align-items: center;
}
.field .colormap-pick select {
  flex: 1 1 auto;
  width: auto;
  min-width: 0;
}
button.colormap-more {
  flex: none;
  padding: 0.2rem 0.6rem;
  font-size: 0.9rem;
}
.colormap-bar {
  display: block;
  height: 0.6rem;
  border: 1px solid rgba(0, 0, 0, 0.25);
  border-radius: 2px;
}
.colormap-dialog {
  width: min(34rem, calc(100vw - 2rem));
  padding: 0;
  border: 1px solid #999;
  border-radius: 6px;
}
.colormap-dialog::backdrop {
  background: rgba(0, 0, 0, 0.4);
}
.colormap-dialog-body {
  display: grid;
  gap: 0.75rem;
  padding: 1rem;
}
.colormap-dialog h3 {
  margin: 0;
  font-size: 1.1rem;
}
.colormap-choices {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(11rem, 1fr));
  gap: 0.5rem;
  max-height: 60vh;
  overflow-y: auto;
}
button.colormap-choice {
  display: grid;
  gap: 0.3rem;
  padding: 0.4rem 0.5rem;
  border: 1px solid #ccc;
  border-radius: 4px;
  background: #fff;
  font-size: 0.9rem;
  text-align: left;
  cursor: pointer;
}
button.colormap-choice:hover {
  border-color: #667;
  background: #f4f7ff;
}
button.colormap-choice.chosen {
  border-color: #2a5bd7;
  box-shadow: 0 0 0 2px rgba(42, 91, 215, 0.35);
}
button.colormap-choice .colormap-bar {
  height: 1rem;
}
button.colormap-close {
  justify-self: end;
  padding: 0.3rem 0.9rem;
  font-size: 0.95rem;
}
small {
  color: #555;
}
/* the readout of a slider sits in the label row, at the right, so that a half-width cell has all its width for the slider */
.slider-value {
  margin-left: auto;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
  text-align: right;
}
small.error {
  color: #b00020;
}
button {
  padding: 0.5rem 1rem;
  font-size: 1rem;
}
</style>
