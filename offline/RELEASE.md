# Release candidate — 2026-11-29

Separate manual workflow: offline-release.yml. Pinned upstream and existing offline adaptation retained. Release removes debug signing and explicitly disables debugging; manifest gates reject INTERNET, debuggable and PreviewActivity. Unsigned APK and release dependency inventory are exported. Build not yet run.

Signing: use Android SDK apksigner with a persistent private keystore generated and retained locally by the owner. Never commit the keystore or passwords, or upload them as artifacts. No signing key has been generated or transferred. Unsigned APK is not installable. Release signing does not guarantee Play Protect acceptance.

Models: upstream declares Serveurperso/Qwen3-TTS-GGUF, qwen-talker-0.6b-base-Q4_K_M.gguf (628905056 bytes), qwen-tokenizer-12hz-Q4_K_M.gguf (254974752 bytes). Third-party quantization. Trusted revision and SHA256 not yet verified; size-only validation remains insufficient. No private audio or weights uploaded. Dependency vulnerability audit remains pending; inventory alone is not an audit. No paid resources requested. Do not install until review.

## Security evidence stage — 2026-11-29
Added manual offline-security workflow to retrieve HF revision and LFS SHA-256 metadata (no weights downloaded), inventory native revisions and query OSV for parsed Maven runtime coordinates. Added verify_models.py to enforce reviewed offline/models.lock.json at build time and hash model bytes at import and before native load. Lock intentionally absent until evidence reviewed; release build blocked. Direct HF API access failed in assistant environment. Files read back from GitHub; no workflow execution or runtime testing yet. OSV coverage limited to parsed Maven coordinates, not native code, build plugins or complete SBOM. No expenditure initiated. Next: run security evidence only, review artifacts, commit lock. Permanent diary sync pending.

## Evidence review — 2026-11-29
Run 46293538826 succeeded. Both uploaded ZIP SHA256 values exactly match GitHub artifact digests. OSV returned no advisories for 129 queried Maven coordinates; native audit remains incomplete. Native revisions: qwen3-tts.cpp 4562731dc612cb87b4cd1eedac275a17d1078773; ggml eced84c86f8b012c752c016f7fe789adea168e1e. Model revision and LFS hashes recorded in offline/models.lock.json from metadata evidence, not from downloaded model bytes. Third-party provenance remains a limitation. Release compilation and runtime validation pending. No paid resources requested. Permanent diary sync pending.
