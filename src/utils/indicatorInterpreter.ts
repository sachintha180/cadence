export const SPEECH_HIGH = 0.7;
export const SPEECH_MODERATE = 0.45;

export const ENERGY_CONSISTENT = 0.008;
export const ENERGY_VARIABLE = 0.015;

export const PAUSE_LOW = 1.5;
export const PAUSE_HIGH = 4;

export const PROSODY_FLAT = 0.09;
export const PROSODY_VARIED = 0.12;

export type SessionSummaryInput = {
  speechRatio: number;
  stdRms: number;
  meanPausesPerChunk: number;
  embeddingStd: number | null;
};

export function interpretSpeechActivity(ratio: number) {
  if (ratio >= SPEECH_HIGH) {
    return "Detected speech activity was in the upper band for this corpus";
  }

  if (ratio >= SPEECH_MODERATE) {
    return "Detected speech activity was in the middle band for this corpus";
  }

  return "Detected speech activity was in the lower band for this corpus";
}

export function interpretEnergyConsistency(stdRms: number) {
  if (stdRms <= ENERGY_CONSISTENT) {
    return "Energy variation across chunks was in the lowest band for this corpus";
  }

  if (stdRms <= ENERGY_VARIABLE) {
    return "Energy variation across chunks was in the middle band for this corpus";
  }

  return "Energy variation across chunks was in the highest band for this corpus";
}

export function interpretPauseFrequency(meanPausesPerChunk: number) {
  if (meanPausesPerChunk < PAUSE_LOW) {
    return "Pause frequency was in the lower band for this corpus";
  }

  if (meanPausesPerChunk <= PAUSE_HIGH) {
    return "Pause frequency was in the middle band for this corpus";
  }

  return "Pause frequency was in the upper band for this corpus";
}

export function interpretProsody(embeddingStd: number) {
  if (embeddingStd < PROSODY_FLAT) {
    return "Acoustic variability was in the lower band for this corpus";
  }

  if (embeddingStd < PROSODY_VARIED) {
    return "Acoustic variability was in the middle band for this corpus";
  }

  return "Acoustic variability was in the upper band for this corpus";
}

export function generateSessionSummary({
  speechRatio,
  stdRms,
  meanPausesPerChunk,
  embeddingStd,
}: SessionSummaryInput) {
  const speech =
    speechRatio >= SPEECH_HIGH
      ? "High speech activity"
      : speechRatio >= SPEECH_MODERATE
        ? "Middle speech activity"
        : "Low speech activity";

  const energy =
    stdRms <= ENERGY_CONSISTENT
      ? "with low energy variation"
      : stdRms <= ENERGY_VARIABLE
        ? "with middle energy variation"
        : "with high energy variation";

  const pause =
    meanPausesPerChunk < PAUSE_LOW
      ? "and low pause frequency"
      : meanPausesPerChunk <= PAUSE_HIGH
        ? "and middle pause frequency"
        : "and high pause frequency";

  const prosody =
    embeddingStd === null
      ? ""
      : embeddingStd < PROSODY_FLAT
        ? ", low acoustic variability"
        : embeddingStd < PROSODY_VARIED
          ? ", middle acoustic variability"
          : ", high acoustic variability";

  return `${speech} ${energy} ${pause}${prosody}.`;
}
