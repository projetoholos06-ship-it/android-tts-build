import json, re
from pathlib import Path
lock=json.loads(Path("offline/models.lock.json").read_text())
assert lock["repo"]=="Serveurperso/Qwen3-TTS-GGUF"
assert re.fullmatch("[0-9a-f]{40}",lock["revision"])
expected={"qwen-talker-0.6b-base-Q4_K_M.gguf":628905056,"qwen-tokenizer-12hz-Q4_K_M.gguf":254974752}
assert set(lock["files"])==set(expected)
for name,size in expected.items():
    assert lock["files"][name]["size"]==size
    assert re.fullmatch("[0-9a-f]{64}",lock["files"][name]["sha256"])
p=Path("source/app/src/main/java/com/qwen/tts/android/MainActivity.kt")
s=p.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
entries=",\n".join('        "'+name+'" to "'+lock["files"][name]["sha256"]+'"' for name in expected)
replace("    fun importModels(uris: List<Uri>) {",'''    private val trustedModelHashes = mapOf(
'''+entries+'''
    )

    private fun verifyModel(file: File, name: String, size: Long) {
        require(file.isFile && file.length() == size) { "Incorrect model size" }
        val digest = java.security.MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(65536)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                digest.update(buffer, 0, n)
            }
        }
        val actual = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
        require(actual == trustedModelHashes[name]) { "Model SHA-256 mismatch" }
    }

    fun importModels(uris: List<Uri>) {''')
replace('require(temp.length() == spec.sizeBytes) { "Incorrect model size" }','verifyModel(temp, spec.name, spec.sizeBytes)')
replace('if (!native.loadModels(modelDir.absolutePath, variant.talkerName)) {','''variant.files.forEach { verifyModel(File(modelDir, it.name), it.name, it.sizeBytes) }
            if (!native.loadModels(modelDir.absolutePath, variant.talkerName)) {''')
p.write_text(s)
