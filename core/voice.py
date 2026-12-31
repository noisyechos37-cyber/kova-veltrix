"""
Kova Veltrix — VoiceInput
Records microphone audio via PyAudio and transcribes with faster-whisper.
"""

import logging
import threading
import tempfile
import wave
import os
from pathlib import Path

log = logging.getLogger(__name__)

try:
    import pyaudio
    _PYAUDIO_AVAILABLE = True
except ImportError:
    _PYAUDIO_AVAILABLE = False
    log.warning("pyaudio not installed — voice recording disabled.")

try:
    from faster_whisper import WhisperModel
    _WHISPER_AVAILABLE = True
except ImportError:
    _WHISPER_AVAILABLE = False
    log.warning("faster-whisper not installed — transcription disabled.")


# ── Constants ─────────────────────────────────────────────────────────────────

CHUNK = 1024
FORMAT = 8  # pyaudio.paInt16 == 8
CHANNELS = 1
RATE = 16_000  # Whisper prefers 16 kHz


class VoiceInput:
    """Thread-safe voice recording and transcription."""

    def __init__(self, model_size: str = "base", device: str = "cpu", compute_type: str = "int8"):
        self._frames: list = []
        self._recording = False
        self._thread: threading.Thread | None = None
        self._pa = None
        self._stream = None
        self._model = None
        self._model_size = model_size
        self._device = device
        self._compute_type = compute_type

    # ── Lazy model loading ────────────────────────────────────────────────────

    def _get_model(self) -> "WhisperModel | None":
        if self._model is None and _WHISPER_AVAILABLE:
            log.info("Loading Whisper model '%s' on %s…", self._model_size, self._device)
            self._model = WhisperModel(
                self._model_size,
                device=self._device,
                compute_type=self._compute_type,
            )
        return self._model

    # ── Recording ─────────────────────────────────────────────────────────────

    def start(self) -> None:
        if not _PYAUDIO_AVAILABLE:
            raise RuntimeError("pyaudio is not installed. Run: pip install pyaudio")
        if self._recording:
            log.warning("Already recording.")
            return

        self._frames = []
        self._recording = True
        self._pa = pyaudio.PyAudio()
        self._stream = self._pa.open(
            format=FORMAT,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            frames_per_buffer=CHUNK,
        )
        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()
        log.info("Recording started.")

    def _record_loop(self) -> None:
        while self._recording:
            try:
                data = self._stream.read(CHUNK, exception_on_overflow=False)
                self._frames.append(data)
            except Exception as exc:
                log.error("Recording error: %s", exc)
                break

    def stop_and_transcribe(self) -> str:
        """Stop recording and return the transcribed text."""
        if not self._recording:
            raise RuntimeError("Not currently recording.")

        self._recording = False
        if self._thread:
            self._thread.join(timeout=3)

        if self._stream:
            self._stream.stop_stream()
            self._stream.close()
        if self._pa:
            self._pa.terminate()

        log.info("Recording stopped. %d frames captured.", len(self._frames))

        if not self._frames:
            return ""

        # Write frames to a temp WAV file for Whisper.
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            with wave.open(tmp_path, "wb") as wf:
                wf.setnchannels(CHANNELS)
                wf.setsampwidth(2)  # 16-bit = 2 bytes
                wf.setframerate(RATE)
                wf.writeframes(b"".join(self._frames))

            return self._transcribe(tmp_path)
        finally:
            os.unlink(tmp_path)

    # ── Transcription ─────────────────────────────────────────────────────────

    def _transcribe(self, audio_path: str) -> str:
        model = self._get_model()
        if model is None:
            raise RuntimeError("faster-whisper is not installed. Run: pip install faster-whisper")

        log.info("Transcribing %s…", audio_path)
        segments, info = model.transcribe(audio_path, beam_size=5)
        log.info("Detected language: %s (%.0f%% confidence)", info.language, info.language_probability * 100)
        text = " ".join(seg.text.strip() for seg in segments)
        log.info("Transcript: %s", text)
        return text

    # ── Convenience ───────────────────────────────────────────────────────────

    @property
    def is_recording(self) -> bool:
        return self._recording

    def transcribe_file(self, path: str) -> str:
        """Transcribe an existing audio file without recording."""
        return self._transcribe(path)
