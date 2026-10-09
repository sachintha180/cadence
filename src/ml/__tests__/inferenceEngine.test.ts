jest.mock("expo-constants", () => ({
  __esModule: true,
  default: { expoConfig: { extra: { cadenceEval: false } } },
}));
jest.mock("@/src/db/indicatorRepository", () => ({
  getIndicatorRowsForSession: jest.fn(),
  saveChunkIndicators: jest.fn().mockResolvedValue(undefined),
  saveSessionIndicators: jest.fn().mockResolvedValue(undefined),
}));

import { indicatorExtractionCallback } from "@/src/ml/indicatorExtractor";
import { runSessionInference } from "@/src/ml/inferenceEngine";
import type { TFLiteModel } from "@/src/ml/modelLoader";

beforeEach(() => {
  jest.spyOn(console, "log").mockImplementation(() => {});
});

afterEach(() => {
  jest.restoreAllMocks();
});

describe("runSessionInference noop", () => {
  it("skips model.run and yields zero embeddingStd", async () => {
    const run = jest.fn();
    const model = { run } as unknown as TFLiteModel;
    const chunks = [new Float32Array(160000), new Float32Array(160000)];

    const result = await runSessionInference(
      model,
      chunks,
      "session-1",
      20000,
      indicatorExtractionCallback,
      undefined,
      { noop: true },
    );

    expect(run).not.toHaveBeenCalled();
    expect(result.sessionIndicators.chunkIndicators).toHaveLength(2);
    for (const chunk of result.sessionIndicators.chunkIndicators) {
      expect(chunk.pitch?.embeddingStd).toBe(0);
    }
  });

  it("limits chunks with maxChunks", async () => {
    const model = { run: jest.fn() } as unknown as TFLiteModel;
    const chunks = [new Float32Array(160000), new Float32Array(160000)];

    const result = await runSessionInference(
      model,
      chunks,
      "session-2",
      20000,
      indicatorExtractionCallback,
      undefined,
      { noop: true, maxChunks: 1 },
    );

    expect(result.totalChunks).toBe(1);
  });
});
