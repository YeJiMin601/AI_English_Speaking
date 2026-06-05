let selectedScenarioId = null;
let scenariosById = {};
let scenarioState = {};
let isRecording = false;
let recordingBound = false;
let recordingScenarioId = null;

let activePlayback = null;
let activePlaybackBtn = null;

function createScenarioState() {
  return {
    sessionId: null,
    sessionMeta: null,
    started: false,
    ended: false,
    playbackUrls: [],
  };
}

function getChatLog(scenarioId) {
  return document.querySelector(`#panel-${scenarioId} .chat-log`);
}

function getPanel(scenarioId) {
  return document.getElementById(`panel-${scenarioId}`);
}

async function initHealth() {
  const el = document.getElementById("health-status");
  try {
    const data = await API.health();
    const asrPart = data.asr_configured
      ? `ASR:通义 (${data.asr_model || "qwen3-asr-flash"})`
      : "ASR:MOCK";
    const llmPart = data.llm_configured
      ? `LLM:通义 (${data.llm_model || "qwen-turbo"})`
      : "LLM:MOCK";
    const ttsPart = data.tts_configured
      ? `TTS:CosyVoice (${data.tts_voice || "longanyang"})`
      : "TTS:浏览器朗读";
    el.textContent = `服务正常 · ${asrPart} · ${llmPart} · ${ttsPart}`;
    el.classList.add("ok");
  } catch (e) {
    el.textContent = `服务不可用：${e.message}`;
  }
}

function buildScenarioPanel(s) {
  const panel = document.createElement("section");
  panel.id = `panel-${s.id}`;
  panel.className = `card scenario-panel hidden theme-${s.theme}`;
  panel.dataset.scenarioId = s.id;
  panel.innerHTML = `
    <div class="scenario-header">
      <h2>${s.name}</h2>
      <p class="scenario-role">对话角色：${s.role_label} ↔ You</p>
      <p class="scenario-hint hint">${s.description}</p>
    </div>
    <p class="hint">本会话 ID：<code class="session-id">—</code></p>
    <div class="chat-log theme-${s.theme}"></div>
    <div class="record-bar">
      <button type="button" class="btn record btn-record" disabled>按住说话</button>
      <span class="record-status"></span>
    </div>
    <p class="hint panel-tip">松开后显示转写，可点「回放录音」。仅在本场景对话框中显示。</p>
    <button type="button" class="btn btn-end-scenario">结束本场景练习</button>
  `;

  panel.querySelector(".btn-end-scenario").addEventListener("click", () => endPractice(s.id));
  return panel;
}

async function loadScenarios() {
  const container = document.getElementById("scenario-list");
  const panelsRoot = document.getElementById("practice-panels");

  try {
    const scenarios = await API.scenarios();
    container.innerHTML = "";
    panelsRoot.innerHTML = "";

    scenarios.forEach((s) => {
      scenarioState[s.id] = createScenarioState();
      scenariosById[s.id] = s;

      const label = document.createElement("label");
      label.className = "scenario-item";
      label.dataset.theme = s.theme;
      label.innerHTML = `
        <input type="radio" name="scenario" value="${s.id}" />
        <div>
          <strong>${s.name}</strong>
          <span>${s.description}</span>
          <span class="meta">开场：${s.opening_preview}</span>
        </div>
      `;
      label.querySelector("input").addEventListener("change", () => {
        selectedScenarioId = s.id;
        document.querySelectorAll(".scenario-item").forEach((n) => n.classList.remove("selected"));
        label.classList.add("selected");
        document.getElementById("btn-start").disabled = false;
        switchScenarioPanel(s.id);
      });
      container.appendChild(label);

      panelsRoot.appendChild(buildScenarioPanel(s));
    });

    setupRecording();
  } catch (e) {
    container.textContent = `加载场景失败：${e.message}`;
  }
}

function stopActivePlayback() {
  AssistantTTS.stop();
  if (activePlayback) {
    activePlayback.pause();
    activePlayback.currentTime = 0;
    activePlayback = null;
  }
  if (activePlaybackBtn) {
    activePlaybackBtn.classList.remove("playing");
    activePlaybackBtn.textContent = "▶ 回放录音";
    activePlaybackBtn = null;
  }
}

function revokePlaybackUrls(scenarioId) {
  const state = scenarioState[scenarioId];
  if (!state) return;
  state.playbackUrls.forEach((url) => URL.revokeObjectURL(url));
  state.playbackUrls = [];
  stopActivePlayback();
}

function playRecording(url, btn) {
  if (activePlaybackBtn === btn && activePlayback && !activePlayback.paused) {
    stopActivePlayback();
    return;
  }
  stopActivePlayback();

  const audio = new Audio(url);
  activePlayback = audio;
  activePlaybackBtn = btn;
  btn.classList.add("playing");
  btn.textContent = "■ 停止";

  audio.onended = () => {
    if (activePlaybackBtn === btn) {
      btn.classList.remove("playing");
      btn.textContent = "▶ 回放录音";
      activePlayback = null;
      activePlaybackBtn = null;
    }
  };

  audio.play().catch(() => {
    stopActivePlayback();
    alert("无法播放录音，请重试。");
  });
}

function appendBubble(scenarioId, role, text, meta) {
  const log = getChatLog(scenarioId);
  if (!log) return;
  const div = document.createElement("div");
  div.className = `bubble ${role}`;
  div.innerHTML = `<span class="text"></span>${meta ? `<span class="meta">${meta}</span>` : ""}`;
  div.querySelector(".text").textContent = text;
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}

function appendAssistantBubble(scenarioId, speaker, text) {
  const log = getChatLog(scenarioId);
  if (!log) return;
  const div = document.createElement("div");
  div.className = "bubble assistant";

  const speakerEl = document.createElement("span");
  speakerEl.className = "speaker";
  speakerEl.textContent = speaker;
  div.appendChild(speakerEl);

  const textSpan = document.createElement("span");
  textSpan.className = "text";
  textSpan.textContent = text;
  div.appendChild(textSpan);

  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}

function appendUserBubble(scenarioId, text, meta, audioBlob) {
  const log = getChatLog(scenarioId);
  if (!log) return;
  const state = scenarioState[scenarioId];

  const div = document.createElement("div");
  div.className = "bubble user";

  const speakerEl = document.createElement("span");
  speakerEl.className = "speaker";
  speakerEl.textContent = "You";
  div.appendChild(speakerEl);

  const textSpan = document.createElement("span");
  textSpan.className = "text";
  textSpan.textContent = text;
  div.appendChild(textSpan);

  const footer = document.createElement("div");
  footer.className = "bubble-footer";

  if (meta) {
    const metaSpan = document.createElement("span");
    metaSpan.className = "meta";
    metaSpan.textContent = meta;
    footer.appendChild(metaSpan);
  }

  if (audioBlob) {
    const url = URL.createObjectURL(audioBlob);
    state.playbackUrls.push(url);

    const playBtn = document.createElement("button");
    playBtn.type = "button";
    playBtn.className = "btn-playback";
    playBtn.textContent = "▶ 回放录音";
    playBtn.addEventListener("click", () => playRecording(url, playBtn));
    footer.appendChild(playBtn);
  }

  div.appendChild(footer);
  log.appendChild(div);
  log.scrollTop = log.scrollHeight;
}

function updatePanelControls(scenarioId) {
  const panel = getPanel(scenarioId);
  const state = scenarioState[scenarioId];
  if (!panel) return;

  const recordBtn = panel.querySelector(".btn-record");
  const canRecord =
    state.started && !state.ended && state.sessionId && !AssistantTTS.isPlaying();
  recordBtn.disabled = !canRecord;

  const sessionEl = panel.querySelector(".session-id");
  sessionEl.textContent = state.sessionId || "—";

  if (state.sessionMeta?.practice_hint) {
    panel.querySelector(".scenario-hint").textContent = state.sessionMeta.practice_hint;
  }
}

function switchScenarioPanel(scenarioId) {
  stopActivePlayback();

  document.querySelectorAll(".scenario-panel").forEach((p) => p.classList.add("hidden"));
  const panel = getPanel(scenarioId);
  if (panel) panel.classList.remove("hidden");

  const state = scenarioState[scenarioId];
  const practiceRoot = document.getElementById("section-practice");

  if (state?.started) {
    practiceRoot.classList.remove("hidden");
    document.getElementById("section-summary").classList.add("hidden");
  } else {
    practiceRoot.classList.add("hidden");
  }

  updatePanelControls(scenarioId);

  const btnStart = document.getElementById("btn-start");
  if (state?.ended) {
    btnStart.textContent = "重新开始本场景";
    btnStart.disabled = false;
  } else if (state?.started) {
    btnStart.textContent = "本场景练习中";
    btnStart.disabled = true;
  } else {
    btnStart.textContent = "开始练习";
    btnStart.disabled = !scenarioId;
  }
}

async function startPractice() {
  if (!selectedScenarioId) return;

  const scenarioId = selectedScenarioId;
  const state = scenarioState[scenarioId];
  const btn = document.getElementById("btn-start");

  if (state.started && !state.ended) {
    switchScenarioPanel(scenarioId);
    return;
  }

  if (state.ended) {
    const ok = confirm("将清空本场景当前对话并开始新的会话，是否继续？");
    if (!ok) return;
    revokePlaybackUrls(scenarioId);
    const log = getChatLog(scenarioId);
    if (log) log.innerHTML = "";
    state.ended = false;
  }

  btn.disabled = true;
  try {
    const session = await API.startSession(scenarioId);
    state.sessionId = session.session_id;
    state.sessionMeta = session;
    state.started = true;
    state.ended = false;

    const log = getChatLog(scenarioId);
    if (log) log.innerHTML = "";

    appendAssistantBubble(scenarioId, session.role_label, session.opening_reply);
    appendBubble(
      scenarioId,
      "system",
      "这是「" + session.scenario_name + "」专属对话框。切换其他场景不会看到这里的消息。"
    );

    document.getElementById("section-practice").classList.remove("hidden");
    document.getElementById("section-summary").classList.add("hidden");
    switchScenarioPanel(scenarioId);
  } catch (e) {
    alert(`无法开始会话：${e.message}`);
    btn.disabled = false;
  }
}

function setRecordStatus(scenarioId, text) {
  const panel = getPanel(scenarioId);
  if (panel) panel.querySelector(".record-status").textContent = text;
}

function setupRecording() {
  if (recordingBound) return;
  recordingBound = true;

  document.getElementById("practice-panels").addEventListener("mousedown", (e) => {
    if (!e.target.classList.contains("btn-record")) return;
    const scenarioId = e.target.closest(".scenario-panel")?.dataset.scenarioId;
    if (scenarioId) startRecord(scenarioId, e.target);
  });

  document.getElementById("practice-panels").addEventListener("mouseup", (e) => {
    if (!e.target.classList.contains("btn-record")) return;
    const scenarioId = e.target.closest(".scenario-panel")?.dataset.scenarioId;
    if (scenarioId) stopRecord(scenarioId, e.target);
  });

  document.addEventListener("mouseup", () => {
    if (!isRecording || !recordingScenarioId) return;
    const panel = getPanel(recordingScenarioId);
    const btn = panel?.querySelector(".btn-record");
    if (btn) stopRecord(recordingScenarioId, btn);
  });

  document.getElementById("practice-panels").addEventListener(
    "touchstart",
    (e) => {
      const btn = e.target.closest(".btn-record");
      if (!btn) return;
      e.preventDefault();
      const scenarioId = btn.closest(".scenario-panel")?.dataset.scenarioId;
      if (scenarioId) startRecord(scenarioId, btn);
    },
    { passive: false }
  );

  document.getElementById("practice-panels").addEventListener(
    "touchend",
    (e) => {
      const btn = e.target.closest(".btn-record");
      if (!btn) return;
      e.preventDefault();
      const scenarioId = btn.closest(".scenario-panel")?.dataset.scenarioId;
      if (scenarioId) stopRecord(scenarioId, btn);
    },
    { passive: false }
  );
}

async function startRecord(scenarioId, btn) {
  const state = scenarioState[scenarioId];
  if (isRecording || !state?.sessionId || state.ended || AssistantTTS.isPlaying()) return;
  AssistantTTS.stop();
  if (selectedScenarioId !== scenarioId) {
    selectedScenarioId = scenarioId;
    switchScenarioPanel(scenarioId);
  }
  try {
    await AudioRecorder.start();
    isRecording = true;
    recordingScenarioId = scenarioId;
    btn.classList.add("recording");
    btn.textContent = "录音中…";
    setRecordStatus(scenarioId, "正在录音，松开发送");
  } catch (e) {
    alert(e.message);
  }
}

async function stopRecord(scenarioId, btn) {
  if (!isRecording) return;
  const state = scenarioState[scenarioId];
  if (!state?.sessionId) return;

  isRecording = false;
  recordingScenarioId = null;
  btn.classList.remove("recording");
  btn.textContent = "按住说话";
  setRecordStatus(scenarioId, "识别中…");
  btn.disabled = true;

  try {
    const blob = await AudioRecorder.stop();
    if (!blob || blob.size < 200) {
      setRecordStatus(scenarioId, "录音太短，请重试。");
      return;
    }
    const result = await API.sendDialogue(state.sessionId, blob);
    const mockHint = result.mock_asr
      ? "（MOCK 识别）"
      : result.asr_engine === "qwen"
        ? "（通义千问 ASR）"
        : "（云端 ASR）";
    appendUserBubble(scenarioId, result.transcript, mockHint, blob);

    if (result.assistant_reply) {
      const speaker = result.role_label || state.sessionMeta?.role_label || "Assistant";
      const llmHint = result.mock_llm ? "（MOCK 回复）" : "（通义千问）";
      const ttsHint = result.mock_tts ? "" : " 🔊";
      appendAssistantBubble(
        scenarioId,
        `${speaker} ${llmHint}${ttsHint}`,
        result.assistant_reply
      );
      AssistantTTS.play(
        result.assistant_reply,
        result.assistant_audio_base64,
        result.assistant_audio_mime
      );
    }

    setRecordStatus(scenarioId, "识别完成，可继续对话或回放录音。");
  } catch (e) {
    setRecordStatus(scenarioId, "");
    alert(`语音识别失败：${e.message}`);
  } finally {
    updatePanelControls(scenarioId);
  }
}

async function endPractice(scenarioId) {
  const state = scenarioState[scenarioId];
  if (!state?.sessionId || state.ended) return;

  stopActivePlayback();
  try {
    await API.endSession(state.sessionId);
    state.ended = true;
    updatePanelControls(scenarioId);

    document.getElementById("section-summary").classList.remove("hidden");
    const name = state.sessionMeta?.scenario_name || scenariosById[scenarioId]?.name || "本场景";
    document.getElementById("summary-content").textContent =
      `「${name}」练习已结束。其他场景的对话记录仍保留在各自对话框中。`;

    if (selectedScenarioId === scenarioId) {
      document.getElementById("btn-start").textContent = "重新开始本场景";
      document.getElementById("btn-start").disabled = false;
    }
  } catch (e) {
    alert(`结束会话失败：${e.message}`);
  }
}

document.getElementById("btn-start").addEventListener("click", startPractice);

AssistantTTS.setOnStateChange(() => {
  if (selectedScenarioId) {
    updatePanelControls(selectedScenarioId);
  }
});

initHealth();
loadScenarios();
