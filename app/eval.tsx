import React, { useEffect, useRef, useState } from "react";
import { StyleSheet, Text, View } from "react-native";
import * as Crypto from "expo-crypto";
import * as FileSystem from "expo-file-system/legacy";
import { useLocalSearchParams } from "expo-router";

import colors from "@/constants/colors";
import type { RecordingSession } from "@/constants/types";
import { createRecordingSessionAsync } from "@/services/recordingDb";
import { getSupportedImportExtension } from "@/services/recordingFiles";
import { processRecordingSessionAsync } from "@/services/sessionProcessing";
import { EVAL_ENABLED, evalLog, evalNow } from "@/src/eval/evalLog";
import { getEvalModel, parseEvalDelegate } from "@/src/eval/evalModel";

// The device harness streams audio into internal storage via `adb run-as`, so
// eval sessions decode it in place instead of going through the import copy.
const EVAL_SOURCE_DIR = `${FileSystem.documentDirectory ?? ""}eval`;

type EvalParams = {
  file?: string;
  delegate?: string;
  noop?: string;
  maxChunks?: string;
  run?: string;
};

async function runEval(params: EvalParams) {
  const start = evalNow();
  const label = params.run ?? "";
  let sessionId: string | null = null;
  let status = "completed";

  try {
    if (!params.file) {
      throw new Error("Missing file parameter.");
    }

    const delegate = parseEvalDelegate(params.delegate);
    const maxChunks = params.maxChunks ? Number(params.maxChunks) : undefined;

    if (maxChunks !== undefined && !(maxChunks > 0)) {
      throw new Error(`Invalid maxChunks "${params.maxChunks}".`);
    }

    getSupportedImportExtension(params.file);
    sessionId = Crypto.randomUUID();
    const createdAt = new Date().toISOString();
    const session: RecordingSession = {
      id: sessionId,
      createdAt,
      audioPath: `${EVAL_SOURCE_DIR}/${params.file}`,
      durationMs: 0,
      status: "ready",
      fileSizeBytes: null,
      title: params.file,
      errorMessage: null,
      updatedAt: createdAt,
    };
    await createRecordingSessionAsync(session);

    await processRecordingSessionAsync({
      sessionId,
      getModel: () => getEvalModel(delegate),
      inferenceOptions: { noop: params.noop === "1", maxChunks },
    });
  } catch (error) {
    status = `failed: ${error instanceof Error ? error.message : String(error)}`;
  }

  evalLog("total", { ms: evalNow() - start });
  evalLog("eval_run_done", { run: label, status, sessionId });
}

export default function EvalScreen() {
  const params = useLocalSearchParams<EvalParams>();
  const startedRef = useRef(false);
  const [message, setMessage] = useState(
    EVAL_ENABLED ? "Running eval..." : "Not available",
  );

  useEffect(() => {
    if (!EVAL_ENABLED || startedRef.current) {
      return;
    }

    startedRef.current = true;
    runEval(params).then(() => setMessage("Eval finished."));
  }, [params]);

  return (
    <View style={styles.container}>
      <Text style={styles.text}>{message}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.bgBase,
  },
  text: {
    color: colors.white50,
    fontFamily: "monospace",
    fontSize: 13,
  },
});
