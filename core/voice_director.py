"""
Kova Veltrix — VoiceDirector
Generates realistic speech for each AI team member using their voice profile.

Supported TTS backends (tried in order):
  1. Coqui TTS  — pip install TTS  (most expressive, offline)
  2. Piper TTS  — pip install piper-tts  (fastest, offline)
  3. pyttsx3    — pip install pyttsx3  (basic fallback, always works)

Each team member has a voice_profile:
  gender   : "male" | "female"
  pitch    : float  (0.7 = lower, 1.3 = higher)
  speed    : float  (0.8 = slower, 1.2 = faster)
  warmth   : float  (affects model selection where possible)
  style    : str    (descriptive hint for future neural voice models)
"""

import hashlib
import io
import logging
import os
import threading
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)

VOICE_CACHE_DIR = Path.home() / ".kova_veltrix" / "voice_cache"

# Try to import TTS backends.
try:
    from TTS.api import TTS as CoquiTTS
    _COQUI = True
except ImportError:
    _COQUI = False

try:
    import piper
    _PIPER = True
except ImportError:
    _PIPER = False

try:
    import pyttsx3
    _PYTTSX3 = True
except ImportError:
    _PYTTSX3 = False

try:
    import pygame
    _PYGAME = True
except ImportError:
    _PYGAME = False

try:
    import sounddevice as sd
    import soundfile as sf
    _SOUNDDEVICE = True
except ImportError:
    _SOUNDDEVICE = False


# ── Voice model registry ──────────────────────────────────────────────────────

# Coqui VITS models — good balance of quality and speed.
COQUI_MODELS = {
    "female": "tts_models/en/vctk/vits",
    "male":   "tts_models/en/vctk/vits",
}

# VCTK speaker IDs — roughly mapped to personality warmth.
# Full list at https://github.com/coqui-ai/TTS/blob/dev/TTS/tts/datasets/vctk_speakers.txt
COQUI_SPEAKERS = {
    # female voices
    ("female", "calm-authoritative"):  "p225",
    ("female", "energetic-creative"):  "p228",
    ("female", "warm-thoughtful"):     "p229",
    ("female", "soft-expressive"):     "p236",
    ("female", "precise-measured"):    "p240",
    ("female", "vivid-expressive"):    "p276",
    # male voices
    ("male", "precise-dry"):           "p226",
    ("male", "intense-focused"):       "p227",
    ("male", "calm-deliberate"):       "p232",
    ("male", "theatrical-warm"):       "p243",
    ("male", "precise-warm"):          "p254",
    ("male", "matter-of-fact"):        "p260",
}

# Fallback: pick by gender only.
COQUI_FALLBACK = {"female": "p225", "male": "p226"}


def _speaker_for_profile(profile: dict) -> str:
    gender = profile.get("gender", "female")
    style  = profile.get("style", "")
    return (
        COQUI_SPEAKERS.get((gender, style))
        or COQUI_FALLBACK.get(gender, "p225")
    )


# ── VoiceDirector ─────────────────────────────────────────────────────────────

class VoiceDirector:
    """
    Manages TTS synthesis for every team member.
    Thread-safe; audio plays back asynchronously by default.
    """

    def __init__(self):
        VOICE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._coqui_model = None
        self._pyttsx3_engine = None
        self._backend = self._detect_backend()
        log.info("VoiceDirector using backend: %s", self._backend)

    def _detect_backend(self) -> str:
        if _COQUI:
            return "coqui"
        if _PIPER:
            return "piper"
        if _PYTTSX3:
            return "pyttsx3"
        return "none"

    # ── Public API ────────────────────────────────────────────────────────────

    def speak(
        self,
        text: str,
        voice_profile: dict,
        member_name: str = "unknown",
        blocking: bool = False,
    ) -> Optional[Path]:
        """
        Synthesise `text` with the given voice profile and play it back.
        Returns the path to the generated audio file, or None on failure.
        If blocking=False, playback happens in a background thread.
        """
        if self._backend == "none":
            log.warning("No TTS backend available. Install TTS, piper-tts, or pyttsx3.")
            return None

        audio_path = self._get_or_synthesise(text, voice_profile, member_name)
        if audio_path is None:
            return None

        if blocking:
            self._play(audio_path)
        else:
            t = threading.Thread(target=self._play, args=(audio_path,), daemon=True)
            t.start()

        return audio_path

    def synthesise_to_file(
        self,
        text: str,
        voice_profile: dict,
        output_path: Path,
        member_name: str = "unknown",
    ) -> bool:
        """Synthesise and save to a specific file without playing."""
        audio_path = self._get_or_synthesise(text, voice_profile, member_name)
        if audio_path is None:
            return False
        import shutil
        shutil.copy2(audio_path, output_path)
        return True

    # ── Synthesis ─────────────────────────────────────────────────────────────

    def _get_or_synthesise(
        self, text: str, voice_profile: dict, member_name: str
    ) -> Optional[Path]:
        """Return cached audio path or synthesise fresh."""
        cache_key = hashlib.sha256(
            (member_name + text + str(voice_profile)).encode()
        ).hexdigest()[:16]
        cache_path = VOICE_CACHE_DIR / f"{cache_key}.wav"

        if cache_path.exists():
            return cache_path

        with self._lock:
            # Double-check after acquiring lock.
            if cache_path.exists():
                return cache_path
            return self._synthesise(text, voice_profile, cache_path, member_name)

    def _synthesise(
        self,
        text: str,
        voice_profile: dict,
        output_path: Path,
        member_name: str,
    ) -> Optional[Path]:
        backend = self._backend
        try:
            if backend == "coqui":
                return self._synth_coqui(text, voice_profile, output_path)
            elif backend == "piper":
                return self._synth_piper(text, voice_profile, output_path)
            elif backend == "pyttsx3":
                return self._synth_pyttsx3(text, voice_profile, output_path)
        except Exception as exc:
            log.error("TTS synthesis failed for %s: %s", member_name, exc)
        return None

    def _synth_coqui(self, text: str, profile: dict, output_path: Path) -> Optional[Path]:
        if self._coqui_model is None:
            gender = profile.get("gender", "female")
            model_name = COQUI_MODELS[gender]
            log.info("Loading Coqui model %s…", model_name)
            self._coqui_model = CoquiTTS(model_name, progress_bar=False)
        speaker = _speaker_for_profile(profile)
        speed   = profile.get("speed", 1.0)
        self._coqui_model.tts_to_file(
            text=text,
            speaker=speaker,
            file_path=str(output_path),
            speed=speed,
        )
        return output_path if output_path.exists() else None

    def _synth_piper(self, text: str, profile: dict, output_path: Path) -> Optional[Path]:
        # Piper uses pre-downloaded ONNX voice models.
        # Model selection based on gender.
        model_map = {
            "female": "en_US-lessac-medium",
            "male":   "en_US-ryan-medium",
        }
        model_name = model_map.get(profile.get("gender", "female"), "en_US-lessac-medium")
        voice = piper.PiperVoice.load(model_name)
        with open(output_path, "wb") as f:
            with io.BytesIO() as buf:
                voice.synthesize(text, buf)
                f.write(buf.getvalue())
        return output_path if output_path.exists() else None

    def _synth_pyttsx3(self, text: str, profile: dict, output_path: Path) -> Optional[Path]:
        if self._pyttsx3_engine is None:
            self._pyttsx3_engine = pyttsx3.init()
        engine = self._pyttsx3_engine
        gender = profile.get("gender", "female")
        voices = engine.getProperty("voices")
        for v in voices:
            if gender in v.name.lower() or gender in v.id.lower():
                engine.setProperty("voice", v.id)
                break
        engine.setProperty("rate", int(200 * profile.get("speed", 1.0)))
        engine.setProperty("volume", 1.0)
        engine.save_to_file(text, str(output_path))
        engine.runAndWait()
        return output_path if output_path.exists() else None

    # ── Playback ──────────────────────────────────────────────────────────────

    def _play(self, path: Path) -> None:
        if _SOUNDDEVICE:
            try:
                data, samplerate = sf.read(str(path))
                sd.play(data, samplerate)
                sd.wait()
                return
            except Exception as exc:
                log.debug("sounddevice playback failed: %s", exc)

        if _PYGAME:
            try:
                pygame.mixer.init()
                pygame.mixer.music.load(str(path))
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)
                return
            except Exception as exc:
                log.debug("pygame playback failed: %s", exc)

        # Last resort: system command.
        import subprocess, shutil
        for player in ("aplay", "paplay", "afplay", "ffplay"):
            if shutil.which(player):
                subprocess.run(
                    [player, str(path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
        log.warning("No audio playback method found. File saved at %s", path)
