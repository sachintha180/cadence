import Constants from "expo-constants";

export const EVAL_ENABLED = Constants.expoConfig?.extra?.cadenceEval === true;

export function evalNow() {
  return performance.now();
}

export function evalLog(event: string, fields: Record<string, unknown> = {}) {
  if (!EVAL_ENABLED) {
    return;
  }

  console.log(`[CadenceEval] ${JSON.stringify({ event, ...fields })}`);
}
