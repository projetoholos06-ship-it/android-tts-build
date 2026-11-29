from pathlib import Path
root=Path("source/app/src/main")
manifest=root/"AndroidManifest.xml"
s=manifest.read_text()
assert 'android.permission.INTERNET' in s
s=s.replace('    <uses-permission android:name="android.permission.INTERNET" />','').replace('android:allowBackup="true"','android:allowBackup="false"')
manifest.write_text(s)
p=root/"java/com/qwen/tts/android/MainActivity.kt"
s=p.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1, old
    s=s.replace(old,new)
replace('    LanguageOption("English", 2050),', '    LanguageOption("Português (Brasil)", 2071),\n    LanguageOption("Automatic", -1),\n    LanguageOption("English", 2050),')
replace('val selectedLanguageId: Int = 2050','val selectedLanguageId: Int = 2071')
start=s.index("    fun downloadModel() {")
end=s.index("    fun loadModel()",start)
s=s[:start]+'''    fun importModels(uris: List<Uri>) {
        if (_uiState.value.busy || _uiState.value.loaded) return
        viewModelScope.launch {
            startBusy(status = "Importing local models")
            val result = runCatching {
                withContext(Dispatchers.IO) {
                    val resolver = getApplication<Application>().contentResolver
                    modelDir.mkdirs()
                    for (uri in uris) {
                        val name = resolver.query(uri, arrayOf(android.provider.OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
                            if (it.moveToFirst()) it.getString(0) else null
                        } ?: error("Missing filename")
                        val spec = selectedVariant().files.firstOrNull { it.name == name } ?: error("Unexpected model filename")
                        val temp = File(modelDir, spec.name + ".import")
                        try {
                            resolver.openInputStream(uri)?.use { input ->
                                temp.outputStream().use { output ->
                                    val buffer = ByteArray(65536)
                                    var total = 0L
                                    while (true) {
                                        val n = input.read(buffer)
                                        if (n < 0) break
                                        total += n
                                        require(total <= spec.sizeBytes) { "Model too large" }
                                        output.write(buffer, 0, n)
                                    }
                                }
                            } ?: error("Cannot read model")
                            require(temp.length() == spec.sizeBytes) { "Incorrect model size" }
                            check(temp.renameTo(File(modelDir, spec.name))) { "Cannot save model" }
                        } finally { temp.delete() }
                    }
                }
            }
            stopBusyTicker()
            refreshModelState()
            _uiState.update { it.copy(busy = false, downloading = false,
                error = result.exceptionOrNull()?.message) }
        }
    }

'''+s[end:]
replace('    val state by viewModel.uiState.collectAsState()\n    Column(\n        modifier = Modifier\n            .fillMaxSize()\n            .verticalScroll(rememberScrollState())\n            .padding(16.dp),\n        verticalArrangement = Arrangement.spacedBy(14.dp),\n    ) {\n        ModelPanel(','''    val state by viewModel.uiState.collectAsState()
    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { uris ->
        if (uris.isNotEmpty()) viewModel.importModels(uris)
    }
    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        ModelPanel(''')
replace('onDownload = viewModel::downloadModel','onDownload = { picker.launch(arrayOf("application/octet-stream", "*/*")) }')
replace('"Download model")','"Import local models")')
replace('local.length() >= file.sizeBytes','local.length() == file.sizeBytes')
# Remove unused network download implementation, retaining subsequent methods.
start=s.index("    private fun downloadFiles(")
brace=s.index("{",start)
depth=1
i=brace+1
while depth:
    depth += (s[i]=="{")-(s[i]=="}")
    i+=1
s=s[:start]+s[i:]
# Reuse the existing voice creation pipeline with a local WAV source.
replace('        val result = recorder.stop() ?: return\n        viewModelScope.launch {','''        val result = recorder.stop() ?: return
        createVoiceFromFile(name, result.file, result.durationMillis)
    }

    fun importVoice(uri: Uri, name: String) {
        if (_uiState.value.busy || recorderState.value.isRecording) return
        viewModelScope.launch {
            startBusy(status = "Importing WAV")
            val result = runCatching {
                withContext(Dispatchers.IO) {
                    val file = File.createTempFile("import-", ".wav", voiceDir.apply { mkdirs() })
                    try {
                        getApplication<Application>().contentResolver.openInputStream(uri)?.use { input ->
                            file.outputStream().use { output ->
                                val buffer = ByteArray(65536)
                                var total = 0L
                                while (true) {
                                    val n = input.read(buffer)
                                    if (n < 0) break
                                    total += n
                                    require(total <= 20_000_000L) { "WAV too large" }
                                    output.write(buffer, 0, n)
                                }
                            }
                        } ?: error("Cannot read WAV")
                        val header = ByteArray(12)
                        file.inputStream().use { require(it.read(header) == 12) }
                        require(String(header, 0, 4) == "RIFF" && String(header, 8, 4) == "WAVE") { "Invalid WAV" }
                        file
                    } catch (e: Exception) { file.delete(); throw e }
                }
            }
            stopBusyTicker()
            _uiState.update { it.copy(busy = false, error = result.exceptionOrNull()?.message) }
            result.getOrNull()?.let { createVoiceFromFile(name, it, 0L) }
        }
    }

    private fun createVoiceFromFile(name: String, source: File, duration: Long) {
        val trimmedName = name.trim().ifBlank { "Voice ${voices.value.size + 1}" }
        viewModelScope.launch {''')
replace('result.file.copyTo(reference, overwrite = true)','source.copyTo(reference, overwrite = true)')
replace('runCatching { result.file.delete() }','runCatching { source.delete() }')
replace('durationMillis = result.durationMillis','durationMillis = duration')
replace('    var voiceName by remember { mutableStateOf("") }','''    var voiceName by remember { mutableStateOf("") }
    val wavPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) viewModel.importVoice(uri, voiceName)
    }''')
replace('                if (recorderState.isRecording) {\n                    LinearProgressIndicator','''                OutlinedButton(onClick = { wavPicker.launch(arrayOf("audio/*", "application/octet-stream")) },
                    enabled = !state.busy && !recorderState.isRecording && state.modelReady) { Text("Import WAV") }
                if (recorderState.isRecording) {
                    LinearProgressIndicator''')
p.write_text(s)
