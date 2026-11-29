from pathlib import Path
p = Path("source/app/build.gradle.kts")
s = p.read_text()
old = 'signingConfig = signingConfigs.getByName("debug")'
assert s.count(old) == 1
s = s.replace(old, 'isDebuggable = false')
p.write_text(s)
