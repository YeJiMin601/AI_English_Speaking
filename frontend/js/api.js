const API = {
  async get(path) {
    const res = await fetch(path);
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || res.statusText || `HTTP ${res.status}`);
    }
    return res.json();
  },

  async post(path, body) {
    const res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || res.statusText || `HTTP ${res.status}`);
    }
    return res.json();
  },

  health() {
    return this.get("/api/health");
  },

  scenarios() {
    return this.get("/api/scenarios");
  },

  startSession(scenarioId, mode = "turn") {
    return this.post("/api/session/start", { scenario_id: scenarioId, mode });
  },

  getTranscript(sessionId) {
    return this.get(`/api/session/${sessionId}/transcript`);
  },

  endSession(sessionId) {
    return this.post("/api/session/end", { session_id: sessionId });
  },

  async sendDialogue(sessionId, audioBlob) {
    const form = new FormData();
    form.append("session_id", sessionId);
    form.append("audio", audioBlob, "recording.webm");

    const res = await fetch("/api/dialogue", {
      method: "POST",
      body: form,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      const detail = err.detail;
      const message =
        typeof detail === "string"
          ? detail
          : Array.isArray(detail)
            ? detail.map((d) => d.msg || d).join("; ")
            : res.statusText || `HTTP ${res.status}`;
      throw new Error(message);
    }
    return res.json();
  },
};
