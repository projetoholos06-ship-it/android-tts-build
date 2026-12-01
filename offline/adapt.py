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
                        val duration = validateReferenceWav(file)
                        Pair(file, duration)
                    } catch (e: Exception) { file.delete(); throw e }
                }
            }
            stopBusyTicker()
            _uiState.update { it.copy(busy = false, error = result.exceptionOrNull()?.message) }
            result.getOrNull()?.let { createVoiceFromFile(name, it.first, it.second) }
        }
    }

    private fun validateReferenceWav(file: File): Long {
        java.io.RandomAccessFile(file, "r").use { f ->
            fun tag(): String = ByteArray(4).also { f.readFully(it) }.toString(Charsets.US_ASCII)
            fun u16(): Int = f.readUnsignedByte() or (f.readUnsignedByte() shl 8)
            fun u32(): Long = u16().toLong() or (u16().toLong() shl 16)
            require(f.length() in 44L..20_000_000L && tag() == "RIFF") { "Invalid RIFF" }
            require(u32() + 8 == f.length() && tag() == "WAVE") { "Invalid WAV size" }
            var rate = 0L
            var align = 0
            var data = -1L
            while (f.filePointer < f.length()) {
                require(f.length() - f.filePointer >= 8) { "Truncated WAV chunk" }
                val id = tag()
                val size = u32()
                val end = f.filePointer + size + (size and 1L)
                require(end <= f.length()) { "Truncated WAV payload" }
                if (id == "fmt ") {
                    require(rate == 0L && size >= 16 && u16() == 1) { "PCM required" }
                    val channels = u16()
                    rate = u32()
                    val byteRate = u32()
                    align = u16()
                    val bits = u16()
                    require(channels == 1 && rate in 16000L..48000L && bits == 16 && align == 2 && byteRate == rate * align) { "Use mono PCM16, 16-48 kHz" }
                } else if (id == "data") {
                    require(data == -1L && rate > 0) { "Invalid data chunk" }
                    data = size
                }
                f.seek(end)
            }
            require(rate > 0 && align > 0 && data > 0 && data % align == 0L) { "Invalid PCM data" }
            val duration = data * 1000 / (rate * align)
            require(duration in 1000L..60000L) { "Reference must be 1-60 seconds" }
            return duration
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
replace('            val created = runCatching {','            var incompleteDir: File? = null\n            val created = runCatching {')
replace('val targetDir = File(voiceDir, voiceId).apply { mkdirs() }','val targetDir = File(voiceDir, voiceId).apply { mkdirs() }\n                    incompleteDir = targetDir')
replace('            created.fold(','            runCatching { source.delete() }\n            created.fold(')
replace('                    dao.insertVoice(voice)','                    try { dao.insertVoice(voice) } catch (e: Exception) {\n                        incompleteDir?.deleteRecursively()\n                        stopBusyTicker()\n                        _uiState.update { it.copy(busy = false, error = e.message) }\n                        return@fold\n                    }')
start = s.index('    private fun createVoiceFromFile(')
end = s.index('    fun cancelVoiceRecording()', start)
section = s[start:end]
old = '                onFailure = { throwable ->\n                    stopBusyTicker()'
assert section.count(old) == 1
s = s[:start] + section.replace(old, '                onFailure = { throwable ->\n                    incompleteDir?.deleteRecursively()\n                    stopBusyTicker()') + s[end:]
p.write_text(s)


# Release 4: require a real voice and reuse the existing PCM WAV writer.
replace('            val estimate = estimateSynthesisMillis(text)', '''            if (selectedVoice == null || !File(selectedVoice.speakerEmbeddingPath).isFile || File(selectedVoice.speakerEmbeddingPath).length() == 0L) {
                _uiState.update { it.copy(error = "Selecione uma referência vocal válida da Almiah. A voz padrão não será utilizada.") }
                return@launch
            }
            val estimate = estimateSynthesisMillis(text)''')
replace('    fun suggestedExportFileName(generation: GenerationEntity): String {', '''    fun exportCurrentWav(uri: Uri) {
        if (_uiState.value.busy) return
        val samples = generatedAudio ?: return
        val rate = _uiState.value.sampleRate
        if (rate <= 0 || samples.isEmpty()) return
        viewModelScope.launch {
            val result = runCatching {
                withContext(Dispatchers.IO) {
                    getApplication<Application>().contentResolver.openOutputStream(uri, "wt")?.use {
                        writeWav(it, samples, rate)
                    } ?: error("Não foi possível abrir o destino")
                }
            }
            _uiState.update { it.copy(snackbarMessage = if (result.isSuccess) "WAV salvo" else "Falha ao exportar: " + result.exceptionOrNull()?.message) }
        }
    }

    fun suggestedExportFileName(generation: GenerationEntity): String {''')
replace('    var showVoicePicker by remember { mutableStateOf(false) }', '''    var showVoicePicker by remember { mutableStateOf(false) }
    val exportCurrent = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("audio/wav")) { uri ->
        if (uri != null) viewModel.exportCurrentWav(uri)
    }''')
replace('            Text("Text to speech", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.SemiBold)', '''            Text("Almiah Studio", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.SemiBold)
            Text("HOLOS · DIREÇÃO PARA DENTRO", style = MaterialTheme.typography.labelMedium)
            if (state.selectedVoiceId == null) Text("Escolha a matriz Oficial ou uma interpretação importada.")
            if (state.sampleCount > 0 && !state.busy) {
                OutlinedButton(onClick = { exportCurrent.launch("Almiah-" + System.currentTimeMillis() + ".wav") },
                    modifier = Modifier.fillMaxWidth()) { Text("Salvar áudio WAV") }
            }''')
replace('enabled = state.modelReady && state.text.isNotBlank() && !state.busy,', 'enabled = state.modelReady && state.text.isNotBlank() && !state.busy && voices.any { it.voiceId == state.selectedVoiceId },')
replace('Text(if (state.busy && !state.downloading) "Generating..." else "Generate")','Text(if (state.busy && !state.downloading) "Gerando..." else "Gerar narração")')
p.write_text(s)

# Deduplicate references by bytes, not display name; never overwrite existing profiles.
replace('                        val duration = validateReferenceWav(file)\n                        Pair(file, duration)', '''                        val duration = validateReferenceWav(file)
                        val digest = java.security.MessageDigest.getInstance("SHA-256").digest(file.readBytes())
                        val existing = voices.value.firstOrNull { voice ->
                            val ref = File(voice.referenceWavPath)
                            ref.isFile && ref.length() == file.length() &&
                                java.security.MessageDigest.getInstance("SHA-256").digest(ref.readBytes()).contentEquals(digest) &&
                                File(voice.speakerEmbeddingPath).let { it.isFile && it.length() > 0L }
                        }
                        if (existing != null) {
                            file.delete()
                            _uiState.update { it.copy(selectedVoiceId = existing.voiceId, snackbarMessage = "Referência já importada: " + existing.name) }
                            null
                        } else Pair(file, duration)''')
replace('result.getOrNull()?.let { createVoiceFromFile(name, it.first, it.second) }','result.getOrNull()?.let { createVoiceFromFile(name, it.first, it.second) }')
replace('    fun selectVoice(voiceId: String?) {\n        _uiState.update', '    fun selectVoice(voiceId: String?) {\n        if (_uiState.value.busy) return\n        _uiState.update')
p.write_text(s)


# R5: keep R4 audio writer and model; change only presentation and text input.
replace('val text: String = "Hello World from Qwen3 TTS running on Android on-device!"','val text: String = ""')
replace('                    playAudio()\n                },\n                onFailure = { throwable ->','                    // Playback is deliberately user initiated.\n                },\n                onFailure = { throwable ->')
replace('                            text = text,\n                            speakerEmbeddingPath', '''                            text = holosPronunciation(text),
                            speakerEmbeddingPath''')
replace('    fun synthesize() {','''    private fun holosPronunciation(text: String): String {
        val words = mapOf("Holos" to "Ólos", "Almiah" to "Almía", "este" to "êste")
        return words.entries.fold(text) { value, entry ->
            Regex("\\\\b" + Regex.escape(entry.key) + "\\\\b", RegexOption.IGNORE_CASE).replace(value) { entry.value }
        }
    }

    fun synthesize() {''')
replace('    val selectedVoiceName = voices.firstOrNull { it.voiceId == state.selectedVoiceId }?.name ?: "Default Voice"', '''    val selectedVoiceName = voices.firstOrNull { it.voiceId == state.selectedVoiceId }?.name ?: "Selecione uma voz"
    LaunchedEffect(voices, state.selectedVoiceId, state.busy) {
        if (!state.busy && state.selectedVoiceId == null) {
            voices.firstOrNull { it.name.trim().equals("Almiah oficial", ignoreCase = true) &&
                File(it.speakerEmbeddingPath).let { f -> f.isFile && f.length() > 0L } }
                ?.let { viewModel.selectVoice(it.voiceId) }
        }
    }
    val keyboard = androidx.compose.ui.platform.LocalSoftwareKeyboardController.current
    val focus = androidx.compose.ui.platform.LocalFocusManager.current''')
replace('                .padding(bottom = 88.dp),','                .padding(bottom = 16.dp),')
start = s.index('        Surface(\n            tonalElevation = 4.dp,', s.index('private fun StudioScreen'))
end = s.index('\n    }\n}\n',start)
button = s[start:end]
assert 'onClick = viewModel::synthesize' in button
button = button.replace('onClick = viewModel::synthesize','onClick = { focus.clearFocus(); keyboard?.hide(); viewModel.synthesize() }').replace('.align(Alignment.BottomCenter)\n                ','')
s = s[:start] + s[end:]
anchor = '            if ((state.busy && !state.downloading) || state.sampleCount > 0) {'
replace(anchor, button + '\n' + anchor)
replace('            Text("HOLOS · DIREÇÃO PARA DENTRO", style = MaterialTheme.typography.labelMedium)', '''            Text("◯ ◯ ◯", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.headlineMedium)
            Text("HOLOS · DIREÇÃO PARA DENTRO", style = MaterialTheme.typography.labelMedium)''')
# Translate exact UI literals without touching model identifiers or data.
for old,new in {"Text":"Sua mensagem","Voice":"Voz","Studio":"Estúdio","Voices":"Vozes","History":"Histórico","Settings":"Configurações","Choose voice":"Escolher interpretação","New Voice":"Nova referência","Name":"Nome","Import WAV":"Importar WAV","Record":"Gravar","Cancel":"Cancelar","Stop & Create":"Parar e cadastrar","Stop":"Parar","Play":"Reproduzir","Language":"Idioma","Default Voice":"Sem referência","Use the built-in speaker":"Selecione uma referência Almiah","Use":"Usar","Active":"Ativa","Delete":"Excluir","Speech ready":"Áudio pronto","Synthesizing speech":"Gerando narração","Generating speech codes":"Processando fala","Export complete":"Exportação concluída","Exported WAV":"WAV exportado","No generated audio yet.":"Nenhum áudio gerado.","Model ready":"Modelo pronto","Model not downloaded":"Modelo não importado","Loading native model":"Carregando modelo","Import local models":"Importar modelos locais"}.items():
    s = s.replace('"'+old+'"','"'+new+'"')
s=s.replace('minLines = 6,','minLines = 4,')
p.write_text(s)
theme = root/"java/com/qwen/tts/android/ui/theme/Theme.kt"
theme.write_text('''package com.qwen.tts.android.ui.theme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
private val Gold = lightColorScheme(
    primary = Color(0xFF80643B), onPrimary = Color.White,
    primaryContainer = Color(0xFFE8D9BA), onPrimaryContainer = Color(0xFF49351D),
    secondary = Color(0xFF826C47), background = Color(0xFFFAF6ED),
    onBackground = Color(0xFF49351D), surface = Color(0xFFFFFBF3),
    onSurface = Color(0xFF49351D), surfaceVariant = Color(0xFFECE2D0),
    onSurfaceVariant = Color(0xFF66543A), outline = Color(0xFFB39B72)
)
@Composable
fun QwenTtsTheme(content: @Composable () -> Unit) {
    MaterialTheme(colorScheme = Gold, content = content)
}
''')


# R5 consolidated: preserve explicit names and expose reference comparison.
replace('    val selectedVoiceId: String? = null,','    val selectedVoiceId: String? = null,\n    val useDirectWav: Boolean = false,')
replace('    fun selectVoice(voiceId: String?) {','''    fun setDirectWav(value: Boolean) {
        if (!_uiState.value.busy) _uiState.update { it.copy(useDirectWav = value) }
    }

    fun renameVoice(voiceId: String, name: String) {
        if (_uiState.value.busy || name.isBlank()) return
        viewModelScope.launch {
            val result = runCatching { dao.renameVoice(voiceId, name.trim()) }
            _uiState.update { it.copy(snackbarMessage = if (result.isSuccess) "Nome atualizado" else "Falha ao renomear") }
        }
    }

    fun selectVoice(voiceId: String?) {''')
replace('                            speakerEmbeddingPath = selectedVoice?.speakerEmbeddingPath,','''                            referenceWav = if (_uiState.value.useDirectWav) selectedVoice.referenceWavPath else null,
                            speakerEmbeddingPath = if (_uiState.value.useDirectWav) null else selectedVoice.speakerEmbeddingPath,''')
replace('name = makeUniqueVoiceName(trimmedName),','name = trimmedName,')
replace('        if (uri != null) viewModel.importVoice(uri, voiceName)','        if (uri != null) viewModel.importVoice(uri, voiceName)')
replace('    var voiceName by remember { mutableStateOf("") }','    var voiceName by androidx.compose.runtime.saveable.rememberSaveable { mutableStateOf("") }')
replace('            if ((state.busy && !state.downloading) || state.sampleCount > 0) {','''            androidx.compose.material3.FilterChip(
                selected = state.useDirectWav,
                enabled = !state.busy,
                onClick = { viewModel.setDirectWav(!state.useDirectWav) },
                label = { Text(if (state.useDirectWav) "Teste: WAV direto" else "Teste: perfil vocal") }
            )
            if ((state.busy && !state.downloading) || state.sampleCount > 0) {''')
# Rename without changing the profile ID or its files.
replace('    val context = LocalContext.current\n    var voiceName','''    val context = LocalContext.current
    var renameId by remember { mutableStateOf<String?>(null) }
    var renameText by remember { mutableStateOf("") }
    if (renameId != null) {
        androidx.compose.material3.AlertDialog(
            onDismissRequest = { renameId = null },
            title = { Text("Renomear referência") },
            text = { OutlinedTextField(value = renameText, onValueChange = { renameText = it }, singleLine = true) },
            confirmButton = { Button(enabled = renameText.isNotBlank(), onClick = {
                renameId?.let { viewModel.renameVoice(it, renameText) }; renameId = null
            }) { Text("Salvar nome") } },
            dismissButton = { OutlinedButton(onClick = { renameId = null }) { Text("Cancelar") } }
        )
    }
    var voiceName''')
# Add separate rename actions within the existing voice screen, preserving its rows.
start = s.index('private fun VoicesScreen')
end = s.index('private fun HistoryScreen',start)
section = s[start:end]
anchor = '    Column(\n        modifier = Modifier'
assert section.count(anchor)==1
section = section.replace(anchor,anchor,1)
anchor = '        ElevatedCard(colors = CardDefaults.elevatedCardColors(containerColor = MaterialTheme.colorScheme.surface)) {'
idx=section.index(anchor)
section=section[:idx]+'''        voices.forEach { voice ->
            OutlinedButton(enabled = !state.busy, onClick = { renameId = voice.voiceId; renameText = voice.name }) {
                Text("Renomear: " + voice.name)
            }
        }
'''+section[idx:]
s=s[:start]+section+s[end:]
p.write_text(s)
dao_path=root/"java/com/qwen/tts/android/data/db/QwenDao.kt"
d=dao_path.read_text()
anchor='    @Insert\n    suspend fun insertVoice(voice: VoiceProfileEntity)'
assert d.count(anchor)==1
dao_path.write_text(d.replace(anchor,'''    @Query("UPDATE voice_profiles SET name = :name WHERE voiceId = :voiceId")
    suspend fun renameVoice(voiceId: String, name: String): Int

'''+anchor))


# Experimental ICL: user supplies the exact transcript of the selected reference.
# No private reference or transcript is embedded in this public repository.
replace('    val useDirectWav: Boolean = false,','    val useDirectWav: Boolean = false,\n    val useIcl: Boolean = false,\n    val referenceTranscript: String = "",')
replace('    fun setDirectWav(value: Boolean) {','''    fun setIcl(value: Boolean) {
        if (!_uiState.value.busy) _uiState.update { it.copy(useIcl = value) }
    }
    fun setReferenceTranscript(value: String) {
        if (!_uiState.value.busy) _uiState.update { it.copy(referenceTranscript = value) }
    }

    fun setDirectWav(value: Boolean) {''')
replace('it.copy(selectedVoiceId = voiceId) }','it.copy(selectedVoiceId = voiceId, referenceTranscript = "", useIcl = false) }')
replace('''                        native.synthesize(
                            text = holosPronunciation(text),''','''                        if (_uiState.value.useIcl) {
                            val transcript = _uiState.value.referenceTranscript.trim()
                            require(transcript.isNotEmpty()) { "Informe a transcrição literal da referência selecionada." }
                            val prompt = File.createTempFile("icl-", ".bin", getApplication<Application>().cacheDir)
                            try {
                                check(native.extractIclPrompt(selectedVoice.referenceWavPath, transcript, prompt.absolutePath)) {
                                    native.getLastError() ?: "Não foi possível preparar ICL"
                                }
                                native.synthesizeWithIclPrompt(holosPronunciation(text), prompt.absolutePath,
                                    QwenEngine.NativeParams(languageId = _uiState.value.selectedLanguageId))
                            } finally { prompt.delete() }
                        } else native.synthesize(
                            text = holosPronunciation(text),''')
replace('            androidx.compose.material3.FilterChip(\n                selected = state.useDirectWav,','''            androidx.compose.material3.FilterChip(
                selected = state.useIcl, enabled = !state.busy,
                onClick = { viewModel.setIcl(!state.useIcl) },
                label = { Text("ICL: áudio + transcrição (experimental)") }
            )
            if (state.useIcl) {
                OutlinedTextField(value = state.referenceTranscript, onValueChange = viewModel::setReferenceTranscript,
                    enabled = !state.busy, modifier = Modifier.fillMaxWidth(),
                    label = { Text("Transcrição literal da referência selecionada") }, minLines = 3)
            }
            androidx.compose.material3.FilterChip(
                selected = state.useDirectWav,''')
replace('                selected = state.useDirectWav,\n                enabled = !state.busy,','                selected = state.useDirectWav,\n                enabled = !state.busy && !state.useIcl,')
p.write_text(s)
engine_path=root/"java/com/qwen/tts/studio/engine/QwenEngine.kt"
e=engine_path.read_text()
anchor='    fun getLastError(): String? = nativeGetLastError(nativePtr)'
assert e.count(anchor)==1
e=e.replace(anchor,'''    fun extractIclPrompt(referenceWav: String, referenceText: String, outputPath: String): Boolean =
        nativeExtractIclPrompt(nativePtr, referenceWav, referenceText, outputPath)

    fun synthesizeWithIclPrompt(text: String, promptPath: String, params: NativeParams): NativeResult =
        nativeSynthesizeWithIclPrompt(nativePtr, text, promptPath, params)

    private external fun nativeExtractIclPrompt(ptr: Long, referenceWav: String, referenceText: String, outputPath: String): Boolean
    private external fun nativeSynthesizeWithIclPrompt(ptr: Long, text: String, promptPath: String, params: NativeParams): NativeResult

'''+anchor)
engine_path.write_text(e)


# Cancellation: use the existing native frame callback without switching vocoders.
native_root=Path("source/external/qwen3-tts.cpp/src")
def patch_file(path, old, new):
    data=path.read_text()
    assert data.count(old)==1, (str(path),old)
    path.write_text(data.replace(old,new))
patch_file(native_root/"qwen3_tts.h", "#include <optional>", "#include <optional>\n#include <atomic>")
patch_file(native_root/"qwen3_tts.h", "    void set_progress_callback(tts_progress_callback_t callback);", """    void set_progress_callback(tts_progress_callback_t callback);
    void set_cancel_requested(bool value) { cancel_requested_.store(value); }
    bool cancel_requested() const { return cancel_requested_.load(); }""")
patch_file(native_root/"qwen3_tts.h", "    tts_progress_callback_t progress_callback_;", "    tts_progress_callback_t progress_callback_;\n    std::atomic<bool> cancel_requested_{false};")
patch_file(native_root/"pipeline/pipeline_synthesize.cpp", "    const bool wants_progress = (bool) self.progress_callback_;", "    const bool wants_progress = true;")
patch_file(native_root/"pipeline/pipeline_synthesize.cpp", "            if (self.progress_callback_) {", """            if (self.cancel_requested()) {
                stream_error = "Cancelled by user";
                return false;
            }
            if (self.progress_callback_) {""")
patch_file(native_root/"qwen3_tts_c.h", "QWEN3_TTS_API void qwen3_tts_set_progress_callback(", "QWEN3_TTS_API void holos_set_cancel(qwen3_tts_context_t* ctx, int32_t value);\n\nQWEN3_TTS_API void qwen3_tts_set_progress_callback(")
patch_file(native_root/"qwen3_tts_c.cpp", "void qwen3_tts_set_progress_callback(", """void holos_set_cancel(qwen3_tts_context_t* ctx, int32_t value) {
    if (ctx) ctx->tts.set_cancel_requested(value != 0);
}

void qwen3_tts_set_progress_callback(""")
patch_file(native_root/"qwen3_tts_jni.cpp", 'extern "C" {', '''extern "C" {
JNIEXPORT void JNICALL Java_com_qwen_tts_studio_engine_QwenEngine_nativeSetCancel(
    JNIEnv*, jobject, jlong ctx_ptr, jboolean value) {
    holos_set_cancel(reinterpret_cast<qwen3_tts_context_t*>(ctx_ptr), value == JNI_TRUE ? 1 : 0);
}
''')
patch_file(engine_path, "    fun getLastError(): String? = nativeGetLastError(nativePtr)", """    fun setCancel(value: Boolean) = nativeSetCancel(nativePtr, value)
    private external fun nativeSetCancel(ptr: Long, value: Boolean)
    fun getLastError(): String? = nativeGetLastError(nativePtr)""")
replace('    val useIcl: Boolean = false,','    val useIcl: Boolean = false,\n    val synthesizing: Boolean = false,\n    val cancelling: Boolean = false,')
replace('    private fun holosPronunciation(text: String): String {','''    @Volatile private var cancelRequested = false
    fun cancelSynthesis() {
        if (!_uiState.value.synthesizing) return
        cancelRequested = true
        _uiState.update { it.copy(cancelling = true, status = "Cancelando com segurança...") }
        engine?.setCancel(true)
    }

    private fun holosPronunciation(text: String): String {''')
replace('            val estimate = estimateSynthesisMillis(text)', '''            cancelRequested = false
            _uiState.update { it.copy(synthesizing = true, cancelling = false) }
            val estimate = estimateSynthesisMillis(text)''')
replace('                    native.setProgressCallback { frames, maxTokens ->','''                    native.setCancel(false)
                    if (cancelRequested) native.setCancel(true)
                    native.setProgressCallback { frames, maxTokens ->''')
replace('                        if (_uiState.value.useIcl) {','''                        check(!cancelRequested) { "Cancelado" }
                        if (_uiState.value.useIcl) {''')
replace('                                native.synthesizeWithIclPrompt(holosPronunciation(text), prompt.absolutePath,','''                                check(!cancelRequested) { "Cancelado" }
                                native.synthesizeWithIclPrompt(holosPronunciation(text), prompt.absolutePath,''')
replace('            result.fold(\n                onSuccess = { nativeResult ->','''            _uiState.update { it.copy(synthesizing = false, cancelling = false) }
            if (cancelRequested) {
                stopBusyTicker()
                _uiState.update { it.copy(busy = false, status = "Geração cancelada", error = null) }
                return@launch
            }
            result.fold(
                onSuccess = { nativeResult ->''')
replace('            if ((state.busy && !state.downloading) || state.sampleCount > 0) {','''            if (state.synthesizing) {
                OutlinedButton(onClick = viewModel::cancelSynthesis, enabled = !state.cancelling,
                    modifier = Modifier.fillMaxWidth()) {
                    Text(if (state.cancelling) "Cancelando..." else "Cancelar geração")
                }
            }
            if ((state.busy && !state.downloading) || state.sampleCount > 0) {''')
# Match the approved Gold three interlocking rings with Compose Canvas.
replace('            Text("◯ ◯ ◯", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.headlineMedium)', '''            androidx.compose.foundation.Canvas(modifier = Modifier.size(82.dp)) {
                val r = size.width * 0.27f
                for ((x,y) in listOf(0.37f to 0.37f, 0.63f to 0.37f, 0.50f to 0.63f)) {
                    drawCircle(androidx.compose.ui.graphics.Color(0xFFAC9360), r,
                        androidx.compose.ui.geometry.Offset(size.width*x, size.height*y),
                        style = androidx.compose.ui.graphics.drawscope.Stroke(width = 3.dp.toPx()))
                }
            }''')
p.write_text(s)


# Private transcript import: exact known reference and transcript byte hashes.
replace('    fun setIcl(value: Boolean) {','''    private fun sha256(bytes: ByteArray): String =
        java.security.MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it.toInt() and 255) }

    private fun verifiedTranscript(voice: VoiceProfileEntity): String {
        val wav = File(voice.referenceWavPath)
        val txt = File(wav.parentFile, "holos-reference.txt")
        if (!wav.isFile || wav.length() != 1061806L || !txt.isFile || txt.length() != 270L) return ""
        return runCatching {
            if (sha256(wav.readBytes()) != "cecf19b28b6f1698c93a46079c95f6979b44b8cdf81d274be37c6f58d0636cf4" ||
                sha256(txt.readBytes()) != "0588a649cbb339081e37ecf2288e4abb4a56f8ea63976561d722612d6b87a0d8") "" else txt.readText(Charsets.UTF_8)
        }.getOrDefault("")
    }

    fun importReferenceTranscript(uri: Uri) {
        if (_uiState.value.busy) return
        val voice = voices.value.firstOrNull { it.voiceId == _uiState.value.selectedVoiceId } ?: return
        viewModelScope.launch {
            startBusy(status = "Verificando transcrição")
            val result = runCatching {
                withContext(Dispatchers.IO) {
                    val wav = File(voice.referenceWavPath)
                    require(wav.isFile && wav.length() == 1061806L &&
                        sha256(wav.readBytes()) == "cecf19b28b6f1698c93a46079c95f6979b44b8cdf81d274be37c6f58d0636cf4") { "Selecione a referência Conversacional original." }
                    val bytes = getApplication<Application>().contentResolver.openInputStream(uri)?.use { input ->
                        val out = java.io.ByteArrayOutputStream()
                        val buffer = ByteArray(512)
                        while (true) {
                            val n = input.read(buffer)
                            if (n < 0) break
                            require(out.size() + n <= 270) { "Transcrição diferente da original." }
                            out.write(buffer, 0, n)
                        }
                        out.toByteArray()
                    } ?: error("Não foi possível ler o TXT")
                    require(sha256(bytes) == "0588a649cbb339081e37ecf2288e4abb4a56f8ea63976561d722612d6b87a0d8") { "Transcrição diferente da original." }
                    val target = File(wav.parentFile, "holos-reference.txt")
                    val temp = File.createTempFile("holos-txt-", ".tmp", wav.parentFile)
                    try {
                        temp.writeBytes(bytes)
                        java.nio.file.Files.move(temp.toPath(), target.toPath(),
                            java.nio.file.StandardCopyOption.REPLACE_EXISTING,
                            java.nio.file.StandardCopyOption.ATOMIC_MOVE)
                    } finally { temp.delete() }
                    bytes.toString(Charsets.UTF_8)
                }
            }
            stopBusyTicker()
            _uiState.update { it.copy(busy = false,
                referenceTranscript = result.getOrDefault(it.referenceTranscript),
                status = if (result.isSuccess) "Transcrição verificada e associada" else "Transcrição não associada",
                error = result.exceptionOrNull()?.message) }
        }
    }

    fun setIcl(value: Boolean) {''')
replace('it.copy(selectedVoiceId = voiceId, referenceTranscript = "", useIcl = false) }','it.copy(selectedVoiceId = voiceId, referenceTranscript = voices.value.firstOrNull { v -> v.voiceId == voiceId }?.let { v -> verifiedTranscript(v) }.orEmpty(), useIcl = false) }')
replace('    val keyboard = androidx.compose.ui.platform.LocalSoftwareKeyboardController.current','''    val transcriptPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) viewModel.importReferenceTranscript(uri)
    }
    val keyboard = androidx.compose.ui.platform.LocalSoftwareKeyboardController.current''')
replace('            if (state.useIcl) {\n                OutlinedTextField','''            if (state.useIcl) {
                OutlinedButton(enabled = !state.busy, onClick = { transcriptPicker.launch(arrayOf("text/plain", "application/octet-stream")) }) {
                    Text("Associar TXT original da Conversacional")
                }
                OutlinedTextField''')
p.write_text(s)


# Prevent stale transcript and playback when selecting/importing a different voice.
replace('it.copy(selectedVoiceId = existing.voiceId, snackbarMessage = "Referência já importada: " + existing.name)', 'it.copy(selectedVoiceId = existing.voiceId, referenceTranscript = verifiedTranscript(existing), useIcl = false, snackbarMessage = "Referência já importada: " + existing.name)')
replace('                            selectedVoiceId = voice.voiceId,\n                            status = "Voice created",','                            selectedVoiceId = voice.voiceId,\n                            referenceTranscript = "", useIcl = false,\n                            status = "Voice created",')
replace('            cancelRequested = false\n            _uiState.update', '            stopAudio()\n            generatedAudio = null\n            cancelRequested = false\n            _uiState.update')
replace('                            val transcript = _uiState.value.referenceTranscript.trim()','''                            val transcript = _uiState.value.referenceTranscript.trim()
                            val original = File(selectedVoice.referenceWavPath)
                            if (original.isFile && original.length() == 1061806L &&
                                sha256(original.readBytes()) == "cecf19b28b6f1698c93a46079c95f6979b44b8cdf81d274be37c6f58d0636cf4") {
                                require(transcript == verifiedTranscript(selectedVoice).trim() && transcript.isNotEmpty()) {
                                    "Associe o TXT original verificado da Conversacional."
                                }
                            }''')
replace('    fun deleteVoice(voice: VoiceProfileEntity) {\n        viewModelScope.launch','    fun deleteVoice(voice: VoiceProfileEntity) {\n        if (_uiState.value.busy) return\n        viewModelScope.launch')
replace('    fun playGeneration(generationId: Long) {\n        if','    fun playGeneration(generationId: Long) {\n        if (_uiState.value.busy) return\n        if')
p.write_text(s)


# R6: persist the production workspace; do not change the approved ICL model or sampling.
replace('    private val recorder = VoiceRecorder()', '''    private val recorder = VoiceRecorder()
    private val session = application.getSharedPreferences("almiah_session", android.content.Context.MODE_PRIVATE)''')
replace('            modelReady = isModelReady(QwenModel.defaultVariant),','''            text = session.getString("draft", "").orEmpty(),
            selectedLanguageId = session.getInt("language", 2071),
            modelReady = isModelReady(QwenModel.defaultVariant),''')
replace('        refreshModelState()\n    }\n\n    fun updateText', '''        refreshModelState()
        viewModelScope.launch {
            voices.collect { list ->
                if (!_uiState.value.busy && _uiState.value.selectedVoiceId == null) {
                    val saved = list.firstOrNull { it.voiceId == session.getString("voice", null) } ?: list.firstOrNull { verifiedTranscript(it).isNotEmpty() }
                    if (saved != null) {
                        selectVoice(saved.voiceId)
                    }
                }
            }
        }
        viewModelScope.launch {
            val last = withContext(Dispatchers.IO) {
                val id = session.getLong("last_generation", -1L)
                if (id >= 0) dao.getGeneration(id) else null
            }
            if (last != null && !_uiState.value.busy && generatedAudio == null) {
                val wav = runCatching { withContext(Dispatchers.IO) { readWav(last.wavPath) } }.getOrNull()
                if (wav != null && !_uiState.value.busy && generatedAudio == null) {
                    generatedAudio = wav.samples
                    _uiState.update { it.copy(sampleRate = wav.sampleRate, sampleCount = wav.samples.size,
                        synthesisMillis = last.synthesisMillis, status = "Última narração recuperada") }
                }
            }
        }
    }

    fun updateText''')
replace('    fun updateText(value: String) {\n        _uiState.update', '    fun updateText(value: String) {\n        session.edit().putString("draft", value).apply()\n        _uiState.update')
replace('    fun updateLanguage(languageId: Int) {\n        if (_uiState.value.busy) return','    fun updateLanguage(languageId: Int) {\n        if (_uiState.value.busy) return\n        session.edit().putInt("language", languageId).apply()')
replace('    fun setIcl(value: Boolean) {\n        if (!_uiState.value.busy) _uiState.update { it.copy(useIcl = value) }\n    }','''    fun setIcl(value: Boolean) {
        if (_uiState.value.busy) return
        session.edit().putBoolean("icl", value).apply()
        _uiState.update { it.copy(useIcl = value) }
    }''')
replace('        _uiState.update { it.copy(selectedVoiceId = voiceId, referenceTranscript = voices.value.firstOrNull { v -> v.voiceId == voiceId }?.let { v -> verifiedTranscript(v) }.orEmpty(), useIcl = false) }','''        val profile = voices.value.firstOrNull { it.voiceId == voiceId }
        val transcript = profile?.let { verifiedTranscript(it) }.orEmpty()
        val restoreIcl = voiceId != null && (voiceId == session.getString("voice", null) || !session.contains("voice")) &&
            session.getBoolean("icl", true) && transcript.isNotEmpty()
        session.edit().putString("voice", voiceId).putBoolean("icl", restoreIcl).apply()
        _uiState.update { it.copy(selectedVoiceId = voiceId, referenceTranscript = transcript, useIcl = restoreIcl) }''')
replace('            dao.insertGeneration(\n                GenerationEntity(', '            val savedGenerationId = dao.insertGeneration(\n                GenerationEntity(')
replace('                    synthesisMillis = synthesisMillis,\n                ),\n            )\n        }\n    }','                    synthesisMillis = synthesisMillis,\n                ),\n            )\n            session.edit().putLong("last_generation", savedGenerationId).apply()\n        }\n    }')
# Only rename the exact approved reference; leave all other profiles untouched.
replace('    fun renameVoice(voiceId: String, name: String) {','''    fun renameVerifiedConversational() {
        if (_uiState.value.busy) return
        viewModelScope.launch {
            withContext(Dispatchers.IO) {
                dao.observeVoices().first().forEach { v ->
                    val ref = File(v.referenceWavPath)
                    if (v.name in listOf("Voice 7", "Almiah 7") && ref.isFile && ref.length() == 1061806L &&
                        sha256(ref.readBytes()) == "cecf19b28b6f1698c93a46079c95f6979b44b8cdf81d274be37c6f58d0636cf4") {
                        dao.renameVoice(v.voiceId, "Almiah Conversacional")
                    }
                }
            }
        }
    }

    fun renameVoice(voiceId: String, name: String) {''')
# Use fully qualified flow import for collection and first.
s=s.replace("import kotlinx.coroutines.flow.MutableStateFlow", "import kotlinx.coroutines.flow.MutableStateFlow\nimport kotlinx.coroutines.flow.first\nimport kotlinx.coroutines.flow.collect")
replace('        refreshModelState()\n        viewModelScope.launch {','        refreshModelState()\n        renameVerifiedConversational()\n        viewModelScope.launch {')
# Avoid automatic official selection before restoration has read the profile.
replace('        if (!state.busy && state.selectedVoiceId == null) {','        if (!state.busy && state.selectedVoiceId == null && voices.isNotEmpty() && voices.none { it.name == "Almiah Conversacional" || it.name == "Voice 7" || it.name == "Almiah 7" }) {')
# Recover earlier R5 history even when no last_generation preference exists.
replace('                if (id >= 0) dao.getGeneration(id) else null','                if (id >= 0) dao.getGeneration(id) ?: dao.observeGenerations().first().firstOrNull() else dao.observeGenerations().first().firstOrNull()')
p.write_text(s)


# Optional short sentence blocks use the same ICL prompt and sampling; default off to preserve R5 behavior.
replace('    val useIcl: Boolean = false,','    val useIcl: Boolean = false,\n    val sentenceBlocks: Boolean = false,')
replace('    fun setIcl(value: Boolean) {','''    fun setSentenceBlocks(value: Boolean) {
        if (!_uiState.value.busy) _uiState.update { it.copy(sentenceBlocks = value) }
    }

    fun setIcl(value: Boolean) {''')
replace('                                native.synthesizeWithIclPrompt(holosPronunciation(text), prompt.absolutePath,\n                                    QwenEngine.NativeParams(languageId = _uiState.value.selectedLanguageId))','''                                val params = QwenEngine.NativeParams(languageId = _uiState.value.selectedLanguageId)
                                if (!_uiState.value.sentenceBlocks) {
                                    native.synthesizeWithIclPrompt(holosPronunciation(text), prompt.absolutePath, params)
                                } else {
                                    val iterator = java.text.BreakIterator.getSentenceInstance(java.util.Locale("pt", "BR"))
                                    iterator.setText(text)
                                    val chunks = mutableListOf<String>()
                                    var begin = iterator.first()
                                    var end = iterator.next()
                                    while (end != java.text.BreakIterator.DONE) {
                                        text.substring(begin, end).trim().takeIf { it.isNotEmpty() }?.let { chunks.add(it) }
                                        begin = end
                                        end = iterator.next()
                                    }
                                    require(chunks.isNotEmpty() && chunks.all { it.length <= 280 }) {
                                        "Divida as frases extensas em períodos menores."
                                    }
                                    val parts = mutableListOf<FloatArray>()
                                    var rate = 0
                                    var totalMs = 0L
                                    for (chunk in chunks) {
                                        check(!cancelRequested) { "Cancelado" }
                                        val part = native.synthesizeWithIclPrompt(holosPronunciation(chunk), prompt.absolutePath, params)
                                        check(part.success && part.audio != null) { part.errorMsg ?: "Falha no bloco" }
                                        check(rate == 0 || rate == part.sampleRate) { "Taxas incompatíveis" }
                                        rate = part.sampleRate
                                        totalMs += part.timeMs
                                        if (parts.isNotEmpty()) parts.add(FloatArray((rate * 0.12).toInt()))
                                        parts.add(part.audio!!)
                                    }
                                    val merged = FloatArray(parts.sumOf { it.size })
                                    var offset = 0
                                    for (part in parts) { part.copyInto(merged, offset); offset += part.size }
                                    QwenEngine.NativeResult(merged, rate, true, null, totalMs)
                                }''')
replace('            if (state.useIcl) {\n                OutlinedButton','''            if (state.useIcl) {
                androidx.compose.material3.FilterChip(selected = state.sentenceBlocks, enabled = !state.busy,
                    onClick = { viewModel.setSentenceBlocks(!state.sentenceBlocks) },
                    label = { Text("Dicção: frases curtas (opcional)") })
                OutlinedButton''')
p.write_text(s)
