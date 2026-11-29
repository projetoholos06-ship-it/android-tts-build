import json, re, urllib.request
from pathlib import Path
repo = "Serveurperso/Qwen3-TTS-GGUF"
expected = {"qwen-talker-0.6b-base-Q4_K_M.gguf":628905056,"qwen-tokenizer-12hz-Q4_K_M.gguf":254974752}
def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)
base = "https://huggingface.co/api/models/" + repo
rev = get(base)["sha"]
assert re.fullmatch("[0-9a-f]{40}", rev)
entries = get(base + "/tree/" + rev + "?recursive=true&expand=true")
files = {}
for name, size in expected.items():
    entry, = [e for e in entries if e["path"] == name]
    assert entry["size"] == size
    digest = entry["lfs"]["oid"]
    assert re.fullmatch("[0-9a-f]{64}", digest)
    files[name] = {"size":size,"sha256":digest}
Path("model-candidate.json").write_text(json.dumps({"repo":repo,"revision":rev,"files":files}, indent=2)+"\n")
