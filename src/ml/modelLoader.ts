import { Asset } from "expo-asset";
import {
  loadTensorflowModel,
  type TensorflowModelDelegate,
} from "react-native-fast-tflite";

export async function loadModel(delegates: TensorflowModelDelegate[] = []) {
  // Release builds resolve require() to a bare resource name that fast-tflite
  // cannot open; expo-asset materialises it as a local file:// URI first.
  const asset = Asset.fromModule(
    require("../../assets/models/encoder_wav2vec2_int8.tflite"),
  );
  await asset.downloadAsync();
  if (!asset.localUri) {
    throw new Error("Model asset has no local URI after download.");
  }
  const model = await loadTensorflowModel({ url: asset.localUri }, delegates);

  console.log(
    "[Cadence] TFLite inputs:",
    model.inputs.map((tensor) => ({
      name: tensor.name,
      dataType: tensor.dataType,
      shape: tensor.shape,
    })),
  );
  console.log(
    "[Cadence] TFLite outputs:",
    model.outputs.map((tensor) => ({
      name: tensor.name,
      dataType: tensor.dataType,
      shape: tensor.shape,
    })),
  );

  return model;
}

export type TFLiteModel = Awaited<ReturnType<typeof loadModel>>;
