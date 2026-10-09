import {
  getIndicatorRowsForSession,
  saveChunkIndicators,
  saveSessionIndicators,
} from "@/src/db/indicatorRepository";
import { EVAL_ENABLED, evalLog, evalNow } from "@/src/eval/evalLog";
import { buildSessionIndicators } from "@/src/ml/aggregation";
import { extractionTimings } from "@/src/ml/indicatorExtractor";
import type { TFLiteModel } from "@/src/ml/modelLoader";
import type {
  ChunkIndicators,
  IndicatorExtractionCallback,
  SessionInferenceResult,
} from "@/src/types/indicators";

const EXPECTED_CHUNK_LENGTH = 160000;
const CHUNK_DURATION_MS = 10000;
const EXPECTED_EMBEDDING_LENGTH = 500 * 768;

export type InferenceOptions = {
  noop?: boolean;
  maxChunks?: number;
};

function getTrueChunkDurationMs(chunkIndex: number, totalDurationMs: number) {
  const remainingDurationMs = totalDurationMs - chunkIndex * CHUNK_DURATION_MS;
  return Math.max(0, Math.min(CHUNK_DURATION_MS, remainingDurationMs));
}

function toExactArrayBuffer(chunk: Float32Array): ArrayBuffer {
  const start = chunk.byteOffset;
  const end = start + chunk.byteLength;

  if (chunk.buffer instanceof ArrayBuffer) {
    return chunk.buffer.slice(start, end);
  }

  const bytes = new Uint8Array(chunk.byteLength);
  bytes.set(new Uint8Array(chunk.buffer, start, chunk.byteLength));
  return bytes.buffer;
}

export async function runSessionInference(
  model: TFLiteModel,
  chunks: Float32Array[],
  sessionId: string,
  totalDurationMs: number,
  extractionCallback: IndicatorExtractionCallback,
  onProgress?: (chunkIndex: number, total: number) => void,
  { noop = false, maxChunks }: InferenceOptions = {},
): Promise<SessionInferenceResult> {
  if (maxChunks !== undefined) {
    chunks = chunks.slice(0, maxChunks);
  }

  const chunkIndicators: ChunkIndicators[] = [];
  const inferenceTimes: number[] = [];

  for (let index = 0; index < chunks.length; index += 1) {
    const chunk = chunks[index];

    if (chunk.length !== EXPECTED_CHUNK_LENGTH) {
      throw new Error(
        `Invalid chunk ${index}: expected ${EXPECTED_CHUNK_LENGTH} samples, received ${chunk.length}.`,
      );
    }

    const startTime = Date.now();
    const inferenceStart = evalNow();
    const outputs = noop
      ? [new Float32Array(EXPECTED_EMBEDDING_LENGTH).buffer]
      : await model.run([toExactArrayBuffer(chunk)]);
    const inferenceMs = evalNow() - inferenceStart;
    const endTime = Date.now();
    const inferenceTimeMs = endTime - startTime;
    const output = outputs[0];

    if (!output) {
      throw new Error(`Model did not return an output for chunk ${index}.`);
    }

    const embeddings = new Float32Array(output);

    if (embeddings.length !== EXPECTED_EMBEDDING_LENGTH) {
      throw new Error(
        `Model returned ${embeddings.length} embedding values for chunk ${index}; expected ${EXPECTED_EMBEDDING_LENGTH}.`,
      );
    }

    const preview = Array.from(embeddings.slice(0, 3)).join(", ");
    console.log(
      `[Cadence] Chunk ${index}/${chunks.length}: inference=${inferenceTimeMs}ms | output[0..2]=[${preview}]`,
    );

    const trueChunkDurationMs = getTrueChunkDurationMs(index, totalDurationMs);
    const extractionStart = evalNow();
    const indicators = extractionCallback(
      index,
      chunk,
      embeddings,
      trueChunkDurationMs,
    );
    const extractionMs = evalNow() - extractionStart;
    const dbStart = evalNow();
    await saveChunkIndicators(sessionId, indicators);
    evalLog("chunk", {
      index,
      trueDurationMs: trueChunkDurationMs,
      inferenceMs,
      pcmIndicatorsMs: extractionMs - extractionTimings.embeddingStdMs,
      embeddingStdMs: extractionTimings.embeddingStdMs,
      dbWriteMs: evalNow() - dbStart,
      speechRatio: indicators.speechActivity.chunkSpeechRatio,
      pauseCount: indicators.pause.pauseCount,
      meanRms: indicators.energy.meanRms,
      embeddingStd: indicators.pitch?.embeddingStd ?? null,
      noiseFloor: indicators.diagnostics?.noiseFloor ?? null,
      silenceThreshold: indicators.diagnostics?.silenceThreshold ?? null,
    });
    chunkIndicators.push(indicators);
    inferenceTimes.push(inferenceTimeMs);
    onProgress?.(index + 1, chunks.length);
  }

  const totalInferenceTimeMs = inferenceTimes.reduce(
    (total, value) => total + value,
    0,
  );
  const averageChunkTimeMs =
    inferenceTimes.length > 0
      ? totalInferenceTimeMs / inferenceTimes.length
      : 0;
  if (chunkIndicators.length === 0) {
    throw new Error("Inference completed without producing chunk indicators.");
  }

  const aggregateStart = evalNow();
  const sessionIndicators = buildSessionIndicators(sessionId, chunkIndicators);
  await saveSessionIndicators(sessionIndicators);
  const aggregateMs = evalNow() - aggregateStart;

  if (EVAL_ENABLED) {
    const rows = await getIndicatorRowsForSession(sessionId);
    evalLog("session_aggregate", {
      ms: aggregateMs,
      persisted: rows.sessionIndicators,
    });
  }

  console.log(
    `[Cadence] Stream-and-discard complete: ${chunkIndicators.length} chunks | indicators accumulated | peak embedding memory ~1.5MB`,
  );

  return {
    sessionId,
    totalChunks: chunks.length,
    totalInferenceTimeMs,
    averageChunkTimeMs,
    sessionIndicators,
  };
}

export { CHUNK_DURATION_MS };
