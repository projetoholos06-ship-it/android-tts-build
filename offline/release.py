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
