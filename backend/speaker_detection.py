"""
speaker_detection.py
====================
Speaker diarization using pyannote.audio.

"Diarization" = figuring out WHO spoke WHEN in an audio recording.

FIXES APPLIED:
  1. pipeline() call mein timeout added (hang nahi hoga)
  2. MP3 → WAV auto-convert (pyannote MP3 se hang karta tha)
  3. use_auth_token → token (deprecated fix)
  4. Thread-based timeout so pipeline kabhi infinite block na kare

Setup:
    1. pip install pyannote.audio
    2. https://huggingface.co/pyannote/speaker-diarization-3.0 pe terms accept karo
    3. HuggingFace token: https://huggingface.co/settings/tokens
    4. .env mein: HUGGINGFACE_TOKEN=your_token_here
"""

import os
import threading
import tempfile
import subprocess
from typing import Optional
from voice_profiles import match_speaker_to_profile

# Kitne seconds mein diarization timeout ho — default 5 minutes
DIARIZATION_TIMEOUT = int(os.getenv("DIARIZATION_TIMEOUT", "300"))

# ── Load pyannote pipeline once at startup ─────────────────────────────────

_diarization_pipeline = None


def get_diarization_pipeline():
    """
    Load and cache the pyannote speaker diarization pipeline.
    Requires a HuggingFace token set in the environment.
    """
    global _diarization_pipeline

    if _diarization_pipeline is not None:
        return _diarization_pipeline

    hf_token = os.getenv("HUGGINGFACE_TOKEN", "").strip()
    if not hf_token:
        print("[Diarization] WARNING: HUGGINGFACE_TOKEN nahi mila — diarization skip hogi.")
        print("[Diarization] Free token: https://huggingface.co/settings/tokens")
        return None

    try:
        from pyannote.audio import Pipeline
        print("[Diarization] Loading pyannote/speaker-diarization-3.0...")

        # FIX 2: use_auth_token → token (deprecated fix)
        _diarization_pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.0",
            token=hf_token,          # ← correct parameter
        )
        print("[Diarization] Pipeline loaded successfully!")

    except ImportError:
        print("[Diarization] pyannote.audio not installed.")
        print("[Diarization] Run: pip install pyannote.audio --break-system-packages")
        _diarization_pipeline = None
    except Exception as e:
        print(f"[Diarization] Pipeline load failed: {e}")
        _diarization_pipeline = None

    return _diarization_pipeline


# ── MP3 → WAV converter ────────────────────────────────────────────────────

def _convert_to_wav(audio_path: str) -> str:
    """
    FIX 3: pyannote MP3 se hang karta hai — WAV mein convert karo.

    ffmpeg use karta hai (usually pre-installed on Linux/Mac).
    Agar ffmpeg nahi hai to original path return karta hai.
    Temp file banata hai jo automatically delete ho jaata hai.
    """
    if audio_path.lower().endswith(".wav"):
        return audio_path  # already WAV, kuch nahi karna

    try:
        # Temp WAV file banao
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        tmp_path = tmp.name
        tmp.close()

        result = subprocess.run(
            [
                "ffmpeg", "-y",          # overwrite without asking
                "-i", audio_path,        # input file
                "-ar", "16000",          # 16kHz sample rate (pyannote prefers)
                "-ac", "1",              # mono channel
                "-f", "wav",             # output format
                tmp_path,
            ],
            capture_output=True,
            timeout=120,                 # 2 min max for conversion
        )

        if result.returncode == 0:
            print(f"[Diarization] Converted to WAV: {tmp_path}")
            return tmp_path
        else:
            print(f"[Diarization] ffmpeg conversion failed: {result.stderr.decode()[:200]}")
            return audio_path  # fallback to original

    except FileNotFoundError:
        print("[Diarization] ffmpeg not found — using original file")
        return audio_path
    except subprocess.TimeoutExpired:
        print("[Diarization] ffmpeg conversion timed out")
        return audio_path
    except Exception as e:
        print(f"[Diarization] Conversion error: {e}")
        return audio_path


# ── Main diarization function ──────────────────────────────────────────────

def detect_speakers(audio_path: str, transcript: list, mode: str = "basic") -> list:
    """
    Run speaker diarization on audio and assign speakers to transcript segments.

    Args:
        audio_path  : Path to the audio file (MP3/WAV/M4A etc.)
        transcript  : List of transcript segments from Whisper
        mode        : "basic", "manual", or "voice-profile"

    Returns:
        Updated transcript list with speaker labels assigned.
        Agar diarization fail ho → original transcript unchanged return hota hai.
    """
    pipeline = get_diarization_pipeline()

    if pipeline is None:
        print("[Diarization] Pipeline unavailable — transcript unchanged return kar raha hai")
        return transcript

    # FIX 3: MP3 → WAV convert karo
    wav_path = _convert_to_wav(audio_path)

    print(f"[Diarization] Running on: {wav_path} (timeout: {DIARIZATION_TIMEOUT}s)...")

    # FIX 1: Thread + timeout — pipeline kabhi infinite hang nahi karega
    result_container = {"result": None, "error": None}

    def run_pipeline():
        try:
            result_container["result"] = pipeline(wav_path)
        except Exception as e:
            result_container["error"] = str(e)

    thread = threading.Thread(target=run_pipeline, daemon=True)
    thread.start()
    thread.join(timeout=DIARIZATION_TIMEOUT)

    # Cleanup temp WAV file
    if wav_path != audio_path:
        try:
            os.unlink(wav_path)
        except Exception:
            pass

    # Timeout check
    if thread.is_alive():
        print(f"[Diarization] TIMEOUT after {DIARIZATION_TIMEOUT}s — skipping diarization")
        print("[Diarization] Tip: DIARIZATION_TIMEOUT=600 .env mein set karo badi files ke liye")
        return transcript

    # Error check
    if result_container["error"]:
        print(f"[Diarization] Pipeline error: {result_container['error']}")
        return transcript

    diarization_result = result_container["result"]
    if diarization_result is None:
        print("[Diarization] No result returned — transcript unchanged")
        return transcript

    # ── Parse pyannote output ─────────────────────────────────────────────
    speaker_segments = []
    for turn, _, speaker in diarization_result.itertracks(yield_label=True):
        speaker_segments.append({
            "start": turn.start,
            "end": turn.end,
            "speaker": speaker,  # "SPEAKER_00", "SPEAKER_01" etc.
        })

    if not speaker_segments:
        print("[Diarization] No speaker segments found")
        return transcript

    unique_speakers = sorted(set(s["speaker"] for s in speaker_segments))
    print(f"[Diarization] {len(unique_speakers)} speakers detected")

    # SPEAKER_00 → Speaker_1, SPEAKER_01 → Speaker_2, etc.
    speaker_name_map = {
        raw: f"Speaker_{i + 1}"
        for i, raw in enumerate(unique_speakers)
    }

    # Voice-profile mode: known speakers se match karo
    if mode == "voice-profile":
        for raw_name, clean_name in speaker_name_map.items():
            matched_name = match_speaker_to_profile(audio_path, raw_name)
            if matched_name:
                speaker_name_map[raw_name] = matched_name
                print(f"[Diarization] Matched {raw_name} → {matched_name}")

    # ── Transcript segments mein speakers assign karo ─────────────────────
    updated_transcript = []
    for segment in transcript:
        seg_mid = (segment["start"] + segment["end"]) / 2
        assigned_raw = _find_speaker_at_time(speaker_segments, seg_mid)
        clean_name = speaker_name_map.get(assigned_raw, "Speaker_1") if assigned_raw else "Speaker_1"

        updated_segment = dict(segment)
        updated_segment["speaker"] = clean_name
        updated_transcript.append(updated_segment)

    print("[Diarization] Done — speakers assigned to all segments")
    return updated_transcript


def _find_speaker_at_time(speaker_segments: list, time_point: float) -> Optional[str]:
    """Diye gaye time pe konsa speaker active tha — dhundho."""
    for seg in speaker_segments:
        if seg["start"] <= time_point <= seg["end"]:
            return seg["speaker"]
    if not speaker_segments:
        return None
    # Exact match nahi mila — nearest segment use karo
    closest = min(speaker_segments, key=lambda s: abs(s["start"] - time_point))
    return closest["speaker"]


def rename_speaker(transcript: list, old_name: str, new_name: str) -> list:
    """Transcript mein old_name ko new_name se replace karo."""
    updated = []
    for segment in transcript:
        seg_copy = dict(segment)
        if seg_copy.get("speaker") == old_name:
            seg_copy["speaker"] = new_name
        updated.append(seg_copy)
    print(f"[Speaker] Renamed '{old_name}' → '{new_name}'")
    return updated


def create_voice_profile(audio_path: str, speaker_name: str) -> dict:
    """Voice profile banao ek audio sample se."""
    from voice_profiles import save_voice_profile
    return save_voice_profile(speaker_name=speaker_name, audio_path=audio_path)


def get_speaker_stats(transcript: list) -> dict:
    """Har speaker ki total speaking time calculate karo."""
    speaker_durations = {}
    for segment in transcript:
        speaker = segment.get("speaker", "Unknown")
        duration = segment.get("duration", 0)
        speaker_durations[speaker] = speaker_durations.get(speaker, 0) + duration
    return dict(sorted(speaker_durations.items(), key=lambda x: x[1], reverse=True))