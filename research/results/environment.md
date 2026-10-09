# Environment and provenance facts

## Model
- INT8 TFLite file: assets/models/encoder_wav2vec2_int8.tflite, 96328160 bytes (91.87 MiB)
- facebook/wav2vec2-base-960h Wav2Vec2Model parameter count (transformers, no CTC head): 94371712
- Size lines printed in the saved outputs of notebooks/encoder_pipeline.ipynb:
  - Model size (float32): ~360.0 MB
  - Model size (int8 estimate): ~90.0 MB
  - Quantised TFLite saved: /content/cadence_outputs/encoder_wav2vec2_int8.tflite (91.9 MB)
  - TFLite saved: /content/cadence_outputs/encoder_wav2vec2.tflite (360.5 MB)

## Software
- Python 3.11.9
- Praat (via parselmouth) 6.1.38
- numpy 1.26.4
- scipy 1.17.1
- pandas 3.0.6
- torch 2.5.1+cpu
- transformers 4.46.3
- tensorflow-cpu 2.17.1
- silero-vad 6.2.3
- praat-parselmouth 0.4.7
- soundfile 0.14.0
- matplotlib 3.11.2

## Device (captured with research/scripts/device/cadence_adb.sh device-info)
- ro.product.manufacturer=samsung
- ro.product.model=SM-A065F
- ro.soc.manufacturer=Mediatek
- ro.soc.model=MT6769V/CZ
- ro.board.platform=mt6768
- ro.build.version.release=16
- ro.build.version.sdk=36
- MemTotal_kB=3720464
- cpu_cores=8
- airplane_mode_on=1
- cadence_version=1.0.0
