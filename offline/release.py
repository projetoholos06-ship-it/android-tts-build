from pathlib import Path
p = Path("source/app/build.gradle.kts")
s = p.read_text()
old = 'signingConfig = signingConfigs.getByName("debug")'
assert s.count(old) == 1
s = s.replace(old, 'isDebuggable = false')
p.write_text(s)

# Set the application label without changing the package identifier.
import re
manifest = Path("source/app/src/main/AndroidManifest.xml")
s = manifest.read_text()
s, count = re.subn(r'(<application\b[^>]*?\bandroid:label=")[^"]*(")', r'\g<1>Almiah Engine Offline\2', s, count=1, flags=re.S)
assert count == 1, "Application label not found"
manifest.write_text(s)

# Preserve upstream MIT notices in APK assets.
assets = Path('source/app/src/main/assets')
assets.mkdir(parents=True, exist_ok=True)
(assets / 'ALMIAH_NATIVE_LICENSES.txt').write_text("Danmoreng/qwen3-tts.cpp @ 4562731dc612cb87b4cd1eedac275a17d1078773\nMIT License\n\nCopyright (c) 2026 Danmoreng\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the \"Software\"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n\nggml-org/ggml @ eced84c86f8b012c752c016f7fe789adea168e1e\nMIT License\n\nCopyright (c) 2023-2026 The ggml authors\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the \"Software\"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED \"AS IS\", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n\n", encoding='utf-8')


# Make both application and launcher labels consistent.
strings = Path("source/app/src/main/res/values/strings.xml")
s = strings.read_text()
old = '<string name="app_name">Qwen3 TTS</string>'
new = '<string name="app_name">Almiah Engine Offline</string>'
assert s.count(old) == 1, "Launcher app_name resource not found"
strings.write_text(s.replace(old, new))

# Include the upstream Android application license and Qwen3-TTS model license.
notices = assets / "THIRD_PARTY_NOTICES.txt"
nl = chr(10)
notices.write_text(
    "Qwen3-TTS Android application (pinned source revision 35738304b31c425cc08fb5405372fedfd6531b3b)" + nl +
    "MIT License" + nl * 2 + Path("offline/licenses/ANDROID-APP-MIT.txt").read_text() +
    nl + "Qwen3-TTS model and 12Hz tokenizer (Apache-2.0; upstream QwenLM/Qwen3-TTS)" + nl +
    "The selected GGUF repository identifies this model package as Apache-2.0." + nl * 2 +
    Path("offline/licenses/QWEN-APACHE-2.0.txt").read_text()
)

# R4 is an in-place update; retain applicationId and use a higher versionCode.
p = Path("source/app/build.gradle.kts")
s = p.read_text()
assert s.count('versionCode = 1') == 1
assert s.count('versionName = "0.1.0"') == 1
assert 'applicationId = "com.qwen.tts.android"' in s
s = s.replace('versionCode = 1', 'versionCode = 6').replace('versionName = "0.1.0"', 'versionName = "0.6.0"')
p.write_text(s)
