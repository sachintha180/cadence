import { VAD_CONFIG } from "@/src/constants/vadConfig";
import type {
  ChunkIndicators,
  SessionEnergyAggregates,
  SessionIndicators,
  SessionPauseAggregates,
  SessionPitchAggregates,
  SessionSpeechActivityAggregates,
} from "@/src/types/indicators";

// Matches the offline evaluation rule, which drops chunks shorter than 8 s.
export const MIN_AGGREGATE_CHUNK_MS = 8000;

export function selectAggregateChunks(chunkIndicators: ChunkIndicators[]) {
  const kept = chunkIndicators.filter(
    (chunk) => chunk.chunkDurationMs >= MIN_AGGREGATE_CHUNK_MS,
  );
  return kept.length > 0 ? kept : chunkIndicators;
}

function mean(values: number[]) {
  if (values.length === 0) {
    return 0;
  }

  return values.reduce((total, value) => total + value, 0) / values.length;
}

function standardDeviation(values: number[]) {
  if (values.length === 0) {
    return 0;
  }

  const average = mean(values);
  const variance =
    values.reduce((total, value) => total + (value - average) ** 2, 0) /
    values.length;
  return Math.sqrt(variance);
}

function buildPauseAggregates(
  chunkIndicators: ChunkIndicators[],
  sessionDurationMs: number,
): SessionPauseAggregates {
  const totalPauses = chunkIndicators.reduce(
    (total, chunk) => total + chunk.pause.pauseCount,
    0,
  );
  const totalPauseDurationMs = chunkIndicators.reduce(
    (total, chunk) => total + chunk.pause.totalPauseDurationMs,
    0,
  );

  return {
    totalPauses,
    totalPauseDurationMs,
    pausesPerMinute:
      sessionDurationMs > 0 ? totalPauses / (sessionDurationMs / 60000) : 0,
    averagePauseDurationMs:
      totalPauses > 0 ? totalPauseDurationMs / totalPauses : 0,
    longestPauseMs: Math.max(
      0,
      ...chunkIndicators.map((chunk) => chunk.pause.longestPauseMs),
    ),
    speechRatioTimeline: chunkIndicators.map(
      (chunk) => chunk.pause.speechRatio,
    ),
  };
}

function buildEnergyAggregates(
  chunkIndicators: ChunkIndicators[],
): SessionEnergyAggregates {
  const rmsTimeline = chunkIndicators.map((chunk) => chunk.energy.meanRms);
  const meanRms = mean(rmsTimeline);
  const rmsStd = standardDeviation(rmsTimeline);

  return {
    meanRms,
    rmsCoeffVariation: meanRms > 0 ? rmsStd / meanRms : 0,
    rmsTimeline,
    energyDropEvents: rmsTimeline.filter(
      (value) => value < meanRms * VAD_CONFIG.ENERGY_DROP_THRESHOLD_RATIO,
    ).length,
  };
}

function buildPitchAggregates(
  chunkIndicators: ChunkIndicators[],
): SessionPitchAggregates | null {
  const pitchValues = chunkIndicators
    .map((chunk) => chunk.pitch?.embeddingStd)
    .filter((value): value is number => typeof value === "number");

  if (pitchValues.length === 0) {
    return null;
  }

  return {
    pitchEmbeddingStdTimeline: pitchValues,
    meanPitchEmbeddingStd: mean(pitchValues),
    pitchEmbeddingStdStd: standardDeviation(pitchValues),
    pitchEmbeddingStdMin: Math.min(...pitchValues),
    pitchEmbeddingStdMax: Math.max(...pitchValues),
  };
}

function buildSpeechActivityAggregates(
  chunkIndicators: ChunkIndicators[],
  sessionDurationMs: number,
): SessionSpeechActivityAggregates {
  const totalSpeechMs = chunkIndicators.reduce((total, chunk) => {
    return (
      total + chunk.chunkDurationMs * chunk.speechActivity.chunkSpeechRatio
    );
  }, 0);
  const totalSilenceMs = Math.max(0, sessionDurationMs - totalSpeechMs);

  return {
    totalSpeechMs,
    totalSilenceMs,
    teacherSpeechActivityRatio:
      sessionDurationMs > 0 ? totalSpeechMs / sessionDurationMs : 0,
  };
}

export function buildSessionIndicators(
  sessionId: string,
  chunkIndicators: ChunkIndicators[],
): SessionIndicators {
  const sessionDurationMs = chunkIndicators.reduce(
    (total, chunk) => total + chunk.chunkDurationMs,
    0,
  );
  const aggregateChunks = selectAggregateChunks(chunkIndicators);
  const aggregateDurationMs = aggregateChunks.reduce(
    (total, chunk) => total + chunk.chunkDurationMs,
    0,
  );

  return {
    sessionId,
    sessionDurationMs,
    totalChunks: chunkIndicators.length,
    computedAtMs: Date.now(),
    pause: buildPauseAggregates(aggregateChunks, aggregateDurationMs),
    energy: buildEnergyAggregates(aggregateChunks),
    pitch: buildPitchAggregates(aggregateChunks),
    speechActivity: buildSpeechActivityAggregates(
      aggregateChunks,
      aggregateDurationMs,
    ),
    chunkIndicators,
  };
}
