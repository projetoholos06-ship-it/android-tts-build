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
