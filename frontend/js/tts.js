/**
 * Assistant reply playback: CosyVoice MP3 from API, or browser speechSynthesis fallback.
 */
const AssistantTTS = (() => {
  let activeAudio = null;
  let activeUtterance = null;
  let playing = false;
  let onStateChange = null;

  function base64ToBlob(base64, mime) {
    const binary = atob(base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) {
      bytes[i] = binary.charCodeAt(i);
    }
    return new Blob([bytes], { type: mime || "audio/mpeg" });
  }

  function notify() {
    if (typeof onStateChange === "function") {
      onStateChange(playing);
    }
  }

  function stop() {
    if (activeAudio) {
      activeAudio.pause();
      activeAudio.currentTime = 0;
      activeAudio = null;
    }
    if (activeUtterance && window.speechSynthesis) {
      window.speechSynthesis.cancel();
      activeUtterance = null;
    }
    playing = false;
    notify();
  }

  function speakBrowser(text) {
    if (!window.speechSynthesis || !text) return false;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-US";
    utterance.rate = 0.95;
    activeUtterance = utterance;
    utterance.onend = () => {
      if (activeUtterance === utterance) {
        activeUtterance = null;
        playing = false;
        notify();
      }
    };
    utterance.onerror = () => {
      if (activeUtterance === utterance) {
        activeUtterance = null;
        playing = false;
        notify();
      }
    };
    playing = true;
    notify();
    window.speechSynthesis.speak(utterance);
    return true;
  }

  function play(text, audioBase64, mime) {
    stop();

    if (audioBase64) {
      const url = URL.createObjectURL(base64ToBlob(audioBase64, mime));
      const audio = new Audio(url);
      activeAudio = audio;
      playing = true;
      notify();

      const cleanup = () => URL.revokeObjectURL(url);

      audio.onended = () => {
        cleanup();
        if (activeAudio === audio) {
          activeAudio = null;
          playing = false;
          notify();
        }
      };
      audio.onerror = () => {
        cleanup();
        activeAudio = null;
        playing = false;
        notify();
        speakBrowser(text);
      };
      audio.play().catch(() => {
        cleanup();
        activeAudio = null;
        playing = false;
        notify();
        speakBrowser(text);
      });
      return;
    }

    speakBrowser(text);
  }

  function isPlaying() {
    return playing;
  }

  function setOnStateChange(handler) {
    onStateChange = handler;
  }

  function playAndWait(text, audioBase64, mime) {
    return new Promise((resolve) => {
      let settled = false;
      const done = () => {
        if (settled) return;
        settled = true;
        resolve();
      };

      const prevHandler = onStateChange;
      setOnStateChange((isPlayingNow) => {
        if (prevHandler) prevHandler(isPlayingNow);
        if (!isPlayingNow) done();
      });

      play(text, audioBase64, mime);
      if (!audioBase64 && (!window.speechSynthesis || !text)) {
        done();
      }
      setTimeout(done, 45000);
    });
  }

  return { play, playAndWait, stop, isPlaying, setOnStateChange };
})();
