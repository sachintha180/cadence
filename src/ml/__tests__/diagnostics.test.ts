import {
  buildSessionIndicators,
  MIN_AGGREGATE_CHUNK_MS,
} from "@/src/ml/aggregation";
import { indicatorExtractionCallback } from "@/src/ml/indicatorExtractor";
import {
  interpretEnergyConsistency,
  interpretPauseFrequency,
  interpretProsody,
  interpretSpeechActivity,
  generateSessionSummary,
} from "@/src/utils/indicatorInterpreter";
import type { ChunkIndicators } from "@/src/types/indicators";

beforeEach(() => {
  jest.spyOn(console, "log").mockImplementation(() => {});
  jest.spyOn(console, "warn").mockImplementation(() => {});
});

afterEach(() => {
  jest.restoreAllMocks();
});

function fakeChunk(
  chunkIndex: number,
  chunkDurationMs: number,
  meanRms: number,
  pauseCount: number,
): ChunkIndicators {
  return {
    chunkIndex,
    chunkStartMs: chunkIndex * 10000,
    chunkDurationMs,
    pause: {
      pauseCount,
      totalPauseDurationMs: pauseCount * 300,
      longestPauseMs: pauseCount * 300,
      speechRatio: 0.5,
    },
    energy: { meanRms, stdRms: 0, minRms: meanRms, maxRms: meanRms },
    pitch: null,
    speechActivity: {
      speechFrameCount: 1,
      silenceFrameCount: 1,
      chunkSpeechRatio: 0.5,
    },
    diagnostics: { noiseFloor: 0, silenceThreshold: 0.001 },
  };
}

describe("chunk diagnostics", () => {
  it("returns noiseFloor and silenceThreshold from the documented formula", () => {
    const chunk = new Float32Array(160000);
    chunk.fill(0.01, 0, 100 * 512);
    chunk.fill(0.1, 100 * 512);

    const result = indicatorExtractionCallback(0, chunk, null, 10000);

    expect(result.diagnostics.noiseFloor).toBeCloseTo(0.01, 6);
    expect(result.diagnostics.silenceThreshold).toBeCloseTo(0.025, 6);
  });

  it("applies the minimum silence threshold of 0.001", () => {
    const result = indicatorExtractionCallback(
      0,
      new Float32Array(160000),
      null,
      10000,
    );

    expect(result.diagnostics.noiseFloor).toBe(0);
    expect(result.diagnostics.silenceThreshold).toBe(0.001);
  });
});

describe("session aggregation", () => {
  it("excludes a 48 ms tail chunk from mean RMS and pauses per chunk", () => {
    const chunks = [
      fakeChunk(0, 10000, 0.1, 2),
      fakeChunk(1, 10000, 0.3, 4),
      fakeChunk(2, 48, 0.9, 10),
    ];

    const session = buildSessionIndicators("s", chunks);

    expect(MIN_AGGREGATE_CHUNK_MS).toBe(8000);
    expect(session.energy.meanRms).toBeCloseTo(0.2, 9);
    expect(session.pause.totalPauses).toBe(6);
    expect(session.totalChunks).toBe(3);
    expect(session.chunkIndicators).toHaveLength(3);
  });

  it("aggregates over all chunks when every chunk is short", () => {
    const session = buildSessionIndicators("s", [
      fakeChunk(0, 5000, 0.1, 1),
      fakeChunk(1, 48, 0.3, 1),
    ]);

    expect(session.energy.meanRms).toBeCloseTo(0.2, 9);
  });
});

describe("interpreter wording", () => {
  it("avoids normative words in every sentence", () => {
    const sentences = [
      ...[0.9, 0.5, 0.1].map(interpretSpeechActivity),
      ...[0.001, 0.01, 0.05].map(interpretEnergyConsistency),
      ...[0.5, 2, 6].map(interpretPauseFrequency),
      ...[0.05, 0.1, 0.2].map(interpretProsody),
      ...[0.9, 0.5, 0.1].flatMap((speechRatio) =>
        [0.001, 0.01, 0.05].flatMap((stdRms) =>
          [0.5, 2, 6].flatMap((meanPausesPerChunk) =>
            [null, 0.05, 0.1, 0.2].map((embeddingStd) =>
              generateSessionSummary({
                speechRatio,
                stdRms,
                meanPausesPerChunk,
                embeddingStd,
              }),
            ),
          ),
        ),
      ),
    ];

    for (const sentence of sentences) {
      expect(sentence).not.toMatch(/should|consider|supports|comprehension/i);
    }
  });
});
