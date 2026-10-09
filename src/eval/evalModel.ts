import type { TensorflowModelDelegate } from "react-native-fast-tflite";

import { evalLog, evalNow } from "@/src/eval/evalLog";
import { loadModel, type TFLiteModel } from "@/src/ml/modelLoader";

export type EvalDelegate = "cpu" | "nnapi" | "android-gpu";

const DELEGATE_LISTS: Record<EvalDelegate, TensorflowModelDelegate[]> = {
  cpu: [],
  nnapi: ["nnapi"],
  "android-gpu": ["android-gpu"],
};

const modelCache = new Map<EvalDelegate, Promise<TFLiteModel>>();

export function parseEvalDelegate(value: string | undefined): EvalDelegate {
  if (value === undefined || value === "") {
    return "cpu";
  }

  if (value in DELEGATE_LISTS) {
    return value as EvalDelegate;
  }

  throw new Error(`Unknown delegate "${value}".`);
}

export function getEvalModel(delegate: EvalDelegate): Promise<TFLiteModel> {
  const cached = modelCache.get(delegate);

  if (cached) {
    return cached;
  }

  const start = evalNow();
  const promise = loadModel(DELEGATE_LISTS[delegate]).then(
    (model) => {
      evalLog("model_load", { delegate, ms: evalNow() - start });
      return model;
    },
    (error) => {
      modelCache.delete(delegate);
      evalLog("eval_delegate_failed", {
        delegate,
        message: error instanceof Error ? error.message : String(error),
      });
      throw error;
    },
  );
  modelCache.set(delegate, promise);
  return promise;
}
