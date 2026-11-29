# Release candidate — 2026-11-29

Separate manual workflow: offline-release.yml. Pinned upstream and existing offline adaptation retained. Release removes debug signing and explicitly disables debugging; manifest gates reject INTERNET, debuggable and PreviewActivity. Unsigned APK and release dependency inventory are exported. Build not yet run.

Signing: use Android SDK apksigner with a persistent private keystore generated and retained locally by the owner. Never commit the keystore or passwords, or upload them as artifacts. No signing key has been generated or transferred. Unsigned APK is not installable. Release signing does not guarantee Play Protect acceptance.

Models: upstream declares Serveurperso/Qwen3-TTS-GGUF, qwen-talker-0.6b-base-Q4_K_M.gguf (628905056 bytes), qwen-tokenizer-12hz-Q4_K_M.gguf (254974752 bytes). Third-party quantization. Trusted revision and SHA256 not yet verified; size-only validation remains insufficient. No private audio or weights uploaded. Dependency vulnerability audit remains pending; inventory alone is not an audit. No paid resources requested. Do not install until review.

## Security evidence stage — 2026-11-29
Added manual offline-security workflow to retrieve HF revision and LFS SHA-256 metadata (no weights downloaded), inventory native revisions and query OSV for parsed Maven runtime coordinates. Added verify_models.py to enforce reviewed offline/models.lock.json at build time and hash model bytes at import and before native load. Lock intentionally absent until evidence reviewed; release build blocked. Direct HF API access failed in assistant environment. Files read back from GitHub; no workflow execution or runtime testing yet. OSV coverage limited to parsed Maven coordinates, not native code, build plugins or complete SBOM. No expenditure initiated. Next: run security evidence only, review artifacts, commit lock. Permanent diary sync pending.

## Evidence review — 2026-11-29
Run 46293538826 succeeded. Both uploaded ZIP SHA256 values exactly match GitHub artifact digests. OSV returned no advisories for 129 queried Maven coordinates; native audit remains incomplete. Native revisions: qwen3-tts.cpp 4562731dc612cb87b4cd1eedac275a17d1078773; ggml eced84c86f8b012c752c016f7fe789adea168e1e. Model revision and LFS hashes recorded in offline/models.lock.json from metadata evidence, not from downloaded model bytes. Third-party provenance remains a limitation. Release compilation and runtime validation pending. No paid resources requested. Permanent diary sync pending.

## Unsigned release build — 2026-11-29
Run 46294574943 / job 141445538088 succeeded in 4m27s. Logs confirm BUILD SUCCESSFUL, model verification script invoked, AAPT gates for INTERNET permission and application-debuggable passed. Artifact 15324270009 (offline-release-unsigned), 13982758 bytes, ZIP SHA256 54497635621619810ffc92f858e1fa93c5980daac978bcd791fdc444bd9e164b. KSP AWT NullPointerException remains a nonfatal build anomaly. Independent ZIP/APK inspection, signing, native audit and device tests pending. Do not install unsigned APK. Permanent diary sync pending.

## Local artifact inspection — 2026-11-29
Uploaded ZIP independently hashed: matches GitHub digest. APK 48947324 bytes, SHA256 91fa8e18e168abdc70b4dedcdc21a61582e0444b3474e4f88a9eda1a7b2e159d matches included SHA256SUMS. ZIP inspection shows six ARM64 native libraries; no APK signing block marker found. Included AAPT reports show RECORD_AUDIO and signature-protected internal receiver permission only, allowBackup=false, no INTERNET or debuggable flag. Package remains com.qwen.tts.android. Manifest reports not independently decoded from binary in this inspection. Native audit, signing verification, runtime model hash tests and permanent diary sync pending. No installation approved.

## Complementary ELF audit
All six ARM64 shared objects inspected with readelf: GNU_STACK RW, GNU_RELRO and BIND_NOW present; no TEXTREL entries. Dynamic dependencies inventoried. This is hardening evidence, not a native CVE clearance. Local Windows signing script prepared outside repository; no private key generated. Android apksigner and zipalign unavailable in audit environment. Owner-controlled local signing, native CVE review and runtime tests remain pending. No installation approved or paid resources initiated.
