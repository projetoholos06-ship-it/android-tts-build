# Offline TTS prototype

2026-11-29: Separate manual Release workflow. Upstream source pinned to 35738304b31c425cc08fb5405372fedfd6531b3b; qwen3-tts.cpp pinned to 4562731dc612cb87b4cd1eedac275a17d1078773; GGML pinned to eced84c86f8b012c752c016f7fe789adea168e1e.

The adaptation removes INTERNET permission and model download code, disables Android backup, adds local model import and WAV reference import, and validates imported model SHA-256 against offline/models.lock.json before native loading. Release workflow builds an unsigned, non-debuggable ARM64 APK and checks INTERNET, debuggable, and PreviewActivity manifest gates.

Model weights are fixed to a Hugging Face revision and SHA-256 metadata; actual weight bytes are verified only when downloaded/imported on the user's device. No model weights or private voice references are included in the APK artifact.

Licensing: Android app upstream MIT; qwen3-tts.cpp and GGML MIT; Qwen3-TTS model/tokenizer Apache-2.0. Third-party notices are copied into the APK assets by offline/release.py.

Build #2 succeeded (run 46313186554), but independent APK inspection found the launcher activity still displayed the upstream label "Qwen3 TTS". A follow-up commit corrects the app_name resource and adds missing Android-app MIT and Qwen Apache-2.0 license texts. A new Release run is required before signing or installation.

No private assets included. No paid resources used. Do not install an unsigned APK. Runtime model loading, WAV import, voice cloning, offline operation, quality, and device performance still require physical-device testing.
