/**
 * Browser recording helpers — wired to /api/dialogue in a later PR.
 */
const AudioRecorder = {
  _mediaRecorder: null,
  _chunks: [],

  isSupported() {
    return !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
  },

  async start() {
    if (!this.isSupported()) {
      throw new Error("此浏览器不支持麦克风录音。");
    }
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    this._chunks = [];
    this._mediaRecorder = new MediaRecorder(stream);
    this._mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) this._chunks.push(e.data);
    };
    this._mediaRecorder.start();
  },

  async stop() {
    if (!this._mediaRecorder) return null;
    const recorder = this._mediaRecorder;
    return new Promise((resolve) => {
      recorder.onstop = () => {
        const blob = new Blob(this._chunks, { type: recorder.mimeType || "audio/webm" });
        recorder.stream.getTracks().forEach((t) => t.stop());
        this._mediaRecorder = null;
        resolve(blob);
      };
      recorder.stop();
    });
  },
};
