export interface JobResult {
  job_id: string;
  file_name: string;
  sample_rate: number;
  duration_seconds: number;
  /** The seconds the server took to make the frames, from reading the saved file to the last frame written (the upload is not counted). */
  render_seconds: number;
  window_size: number;
  frame_rate: number;
  frame_count: number;
  /** Percent of the loudest note value below which a note is drawn black (0 is off). */
  threshold: number;
  /** One of the names in IMAGE_TYPES (utilities/validation.ts), such as "contour". */
  image_type: string;
  /** The colormap used: one of the names in COLORMAPS (utilities/validation.ts). */
  colormap: string;
  /** How many times finer than the original 12 \u00d7 7 grid the picture is drawn (1 to 5). */
  resolution: number;
  /** How many of the 84 drawn notes make up the picture: the ones with the most energy (12 to 84). */
  note_count: number;
  /** Only every n-th frame is drawn (1 to 5); the frames between are made from their neighbors. */
  interpolate: number;
  gaussian: number;
  /** Contour: the beat wave is on (feature 028). */
  beat_coloring: boolean;
  peak_distance: number;
  /** Decay, Decay Exp and Polar Chords: which note is in which cell of the grid, rows or spiral (feature 026). */
  note_layout: string;
  /** Decay: the number of frames between two decay steps (feature 027). */
  decay_rate: number;
  /** Contour: the waves of the beat wave (feature 028). */
  wave_count: number;
  /** Polar Chords: how many of the loudest notes get a bar (feature 032). */
  polar_notes: number;
  /** Polychord: the links in a figure, the fewest and the most copies of it, and the rotation in degrees a second (feature 042). */
  polychord_notes: number;
  polychord_min_copies: number;
  polychord_max_copies: number;
  polychord_rotation: number;
  /** Spirograph: the notes tracked in each frame and the history length (frames) of a picture, 5 to 12 each (feature 046); sent and echoed for every picture. */
  spirograph_notes: number;
  spirograph_history: number;
  spirograph_fade: number;
  /** Spirograph: Loud notes inside (the size rule turned round); echoed for every picture. */
  spirograph_loud_inside: boolean;
  /** Ripples (feature 052): the notes with a steady wave (1 to 12) and the ring lifetime in seconds (1 to 8); echoed for every picture. */
  ripples_sources: number;
  ripples_lifetime: number;
  /** Membrane (feature 053): the notes with a steady wave (1 to 12), the ring lifetime in seconds (1 to 8) and the spread (0.02 to 0.3); echoed for every picture. */
  membrane_sources: number;
  membrane_lifetime: number;
  membrane_spread: number;
  /** Music Character (feature 054): the response time in seconds (1 to 15); echoed for every picture. */
  music_character_response: number;
  /** Energy graphs: the decay half-life of the recent notes in seconds, 0.25 to 10 (feature 048); sent and echoed for every picture. */
  half_life: number;
  /** Energy graphs: the key half-life of the key votes in seconds, 1 to 60 (feature 049); sent and echoed for every picture. */
  key_half_life: number;
  /** Harmonograph: the tone half-life of the energy votes in seconds, 1 to 60; sent and echoed for every picture. */
  tone_half_life: number;
  /** Harmonograph: the trail buffers, 4 to 8; sent and echoed for every picture. */
  harmonograph_buffers: number;
  /** The background (feature 050): "default" or the picked color as lowercase #rrggbb; echoed for every picture, not used by Contour. */
  background: string;
  /** Spirograph and Polychord (feature 051): the glow in percent (0 to 100) and the trail length in seconds (0 to 4); echoed for every picture. */
  glow: number;
  trail: number;
  /** Decay, Decay Exp, Polar Chords, Chromatic Decay, Chromatic Wireframe, Polychord, Spirograph and Rhythm Circles: the extra notes k, 1 to the number of notes of the picture (feature 044); sent and echoed for every picture. */
  extra_notes: number;
  /** Contour and Chromatic Wireframe: one .obj file for each frame was made besides the pictures (feature 045); false for the other pictures. */
  export_obj: boolean;
  /** The address of the ZIP of the .obj files, or null when there is no export. */
  obj_url: string | null;
  /** Decay: the points a circle gives to each neighbour per frame at the low, medium, high and saturated levels (0.5 to 3 each). */
  decay_low: number;
  decay_medium: number;
  decay_high: number;
  decay_saturated: number;
  /** The distance between the starts of two frequency buffers in samples: always 60 ms of the file's sample rate (feature 043). */
  step_samples: number;
  /** How many frequency buffers the file was measured in. */
  window_count: number;
  frame_url_template: string;
}

/** What the user chooses besides the file. */
export interface JobSettings {
  windowSize: number;
  frameRate: number;
  /** 0 (off) to 10, percent of the loudest note value. */
  threshold: number;
  /** One of the names in IMAGE_TYPES (utilities/validation.ts), such as "contour". */
  imageType: string;
  /** One of the names in COLORMAPS (utilities/validation.ts). */
  colormap: string;
  /** 1 to 5: a whole number. */
  resolution: number;
  /** 12 to 84: a whole number. */
  noteCount: number;
  /** 1 to 5: a whole number. */
  interpolate: number;
  gaussian: number;
  /** Beat coloring on or off; the minimum distance in milliseconds (100 to 2000). The prominence of the peaks is fixed at 20 percent (feature 040). */
  beatColoring: boolean;
  peakDistance: number;
  /** "rows" (the default) or "spiral". */
  noteLayout: string;
  decayRate: number;
  waveCount: number;
  polarNotes: number;
  /** Polychord (feature 042): 5 to 8 links, 1 to 12 copies (the minimum not above the maximum), -360 to 360 degrees a second. */
  polychordNotes: number;
  polychordMinCopies: number;
  polychordMaxCopies: number;
  polychordRotation: number;
  /** Spirograph (feature 046): 5 to 12 notes and a history of 5 to 12 frames. */
  spirographNotes: number;
  spirographHistory: number;
  spirographFade: number;
  /** Spirograph: Loud notes inside on (the loudest curves smallest) or off (the default: the loudest biggest). */
  spirographLoudInside: boolean;
  /** Ripples (feature 052): 1 to 12 sources and a ring lifetime of 1 to 8 seconds. */
  ripplesSources: number;
  ripplesLifetime: number;
  /** Membrane (feature 053): 1 to 12 sources, a ring lifetime of 1 to 8 seconds and a spread of 0.02 to 0.3. */
  membraneSources: number;
  membraneLifetime: number;
  membraneSpread: number;
  /** Music Character (feature 054): the response time, 1 to 15 seconds. */
  musicCharacterResponse: number;
  /** Energy graphs (feature 048): the decay half-life in seconds, 0.25 to 10 in steps of 0.25. */
  halfLife: number;
  /** Energy graphs (feature 049): the key half-life in seconds, a whole number from 1 to 60. */
  keyHalfLife: number;
  /** Harmonograph: the tone half-life in seconds, a whole number from 1 to 60. */
  toneHalfLife: number;
  /** Harmonograph: the trail buffers, a whole number from 4 to 8. */
  harmonographBuffers: number;
  /** Background (feature 050): "default" (each picture's own) or a color as #rrggbb. */
  background: string;
  /** Glow and trails (feature 051): the glow, 0 to 100 percent, and the trail length, 0 to 4 seconds; used by Spirograph and Polychord. */
  glow: number;
  trail: number;
  /** 1 to n, the number of notes of the picture (5, or Notes shown / Number of notes); 1 to 8 for the pictures that do not use it (feature 044). */
  extraNotes: number;
  /** Export 3D files (.obj) on or off (feature 045); sent for every picture, true only for Contour and Chromatic Wireframe. */
  exportObj: boolean;
  decayLow: number;
  decayMedium: number;
  decayHigh: number;
  decaySaturated: number;
}

/** Uploads the file and waits for the frames to be created. Rejects with a message fit to show the user. */
export async function submitJob(file: File, settings: JobSettings): Promise<JobResult> {
  const body = new FormData();
  body.append("file", file);
  body.append("window_size", String(settings.windowSize));
  body.append("frame_rate", String(settings.frameRate));
  body.append("threshold", String(settings.threshold));
  body.append("image_type", settings.imageType);
  body.append("colormap", settings.colormap);
  body.append("resolution", String(settings.resolution));
  body.append("note_count", String(settings.noteCount));
  body.append("interpolate", String(settings.interpolate));
  body.append("gaussian", String(settings.gaussian));
  body.append("beat_coloring", String(settings.beatColoring));
  body.append("peak_distance", String(settings.peakDistance));
  body.append("note_layout", settings.noteLayout);
  body.append("decay_rate", String(settings.decayRate));
  body.append("wave_count", String(settings.waveCount));
  body.append("polar_notes", String(settings.polarNotes));
  body.append("polychord_notes", String(settings.polychordNotes));
  body.append("polychord_min_copies", String(settings.polychordMinCopies));
  body.append("polychord_max_copies", String(settings.polychordMaxCopies));
  body.append("polychord_rotation", String(settings.polychordRotation));
  body.append("spirograph_notes", String(settings.spirographNotes));
  body.append("spirograph_history", String(settings.spirographHistory));
  body.append("spirograph_fade", String(settings.spirographFade));
  body.append("spirograph_loud_inside", String(settings.spirographLoudInside));
  body.append("ripples_sources", String(settings.ripplesSources));
  body.append("ripples_lifetime", String(settings.ripplesLifetime));
  body.append("membrane_sources", String(settings.membraneSources));
  body.append("membrane_lifetime", String(settings.membraneLifetime));
  body.append("membrane_spread", String(settings.membraneSpread));
  body.append("music_character_response", String(settings.musicCharacterResponse));
  body.append("half_life", String(settings.halfLife));
  body.append("key_half_life", String(settings.keyHalfLife));
  body.append("tone_half_life", String(settings.toneHalfLife));
  body.append("harmonograph_buffers", String(settings.harmonographBuffers));
  body.append("background", settings.background);
  body.append("glow", String(settings.glow));
  body.append("trail", String(settings.trail));
  body.append("extra_notes", String(settings.extraNotes));
  body.append("export_obj", String(settings.exportObj));
  body.append("decay_low", String(settings.decayLow));
  body.append("decay_medium", String(settings.decayMedium));
  body.append("decay_high", String(settings.decayHigh));
  body.append("decay_saturated", String(settings.decaySaturated));

  const res = await send("/api/jobs", { method: "POST", body });
  return (await res.json()) as JobResult;
}

/** Sends the request; rejects with a message fit to show the user when the server cannot be reached or answers with an error. */
async function send(url: string, init: RequestInit): Promise<Response> {
  let res: Response;
  try {
    res = await fetch(url, init);
  } catch {
    throw new Error("Could not reach the server. Check that it is running and try again.");
  }

  if (!res.ok) {
    let detail = `The server returned an error (${res.status}).`;
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") detail = data.detail;
    } catch {
      // keep the generic message
    }
    throw new Error(detail);
  }
  return res;
}

export function frameUrl(job: JobResult, index: number): string {
  return job.frame_url_template.replace("{index}", String(index));
}

/** The silent MP4 made from a render's frames (feature 029). */
export interface VideoResult {
  job_id: string;
  file_name: string;
  /** Where the file was saved on the machine that runs the server. */
  path: string;
  size_bytes: number;
  frame_count: number;
  frame_rate: number;
  duration_seconds: number;
  /** Where the file can be downloaded from. */
  url: string;
}

/** Asks the server to join the render's frames into a silent MP4 and waits for it. Rejects with a message fit to show the user. */
export async function createVideo(job: JobResult): Promise<VideoResult> {
  const res = await send(`/api/jobs/${job.job_id}/video`, { method: "POST" });
  return (await res.json()) as VideoResult;
}

export function videoUrl(job: JobResult): string {
  return `/api/jobs/${job.job_id}/video`;
}
