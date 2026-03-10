"""
transcription.py
================
Speech-to-text transcription using OpenAI Whisper.

Whisper is a state-of-the-art automatic speech recognition model.
We use the 'large-v3' version for the best accuracy on technical vocabulary.

Model size options (trade-off: accuracy vs speed):
  - tiny    : fastest, least accurate (~1GB VRAM)
  - base    : fast, decent accuracy (~1GB VRAM)
  - small   : good balance (~2GB VRAM)
  - medium  : better accuracy (~5GB VRAM)
  - large-v3: best accuracy (~10GB VRAM)  ← we use this

Install:
    pip install openai-whisper
    pip install torch torchvision torchaudio
"""

import os
import whisper
import torch
from typing import Optional


# ── Load the Whisper model once at startup ─────────────────────────────────
# Loading is slow (downloads ~3GB), so we load once and reuse.
# Change "large-v3" to "base" or "small" if you have less VRAM.

_WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL", "base")
_model: Optional[whisper.Whisper] = None


def get_whisper_model() -> whisper.Whisper:
    """
    Load and cache the Whisper model.
    On first call, downloads and loads the model (~30 seconds).
    On subsequent calls, returns the already-loaded model instantly.
    """
    global _model
    if _model is None:
        print(f"[Whisper] Loading model: {_WHISPER_MODEL_SIZE}")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"[Whisper] Using device: {device}")
        _model = whisper.load_model(_WHISPER_MODEL_SIZE, device=device)
        print("[Whisper] Model loaded successfully!")
    return _model


def transcribe_audio(audio_path: str) -> dict:
    """
    Transcribe an audio file to text using Whisper.

    Args:
        audio_path: Path to the audio file (MP3, WAV, M4A, etc.)

    Returns:
        {
            "transcript": [
                {
                    "speaker": "Speaker_1",  # placeholder, filled later by diarization
                    "start": 0.0,            # start time in seconds
                    "end": 5.2,              # end time in seconds
                    "duration": 5.2,
                    "text": "Hello everyone, let's get started."
                },
                ...
            ],
            "full_text": "Hello everyone, let's get started. ...",
            "duration": 3600.0,  # total audio duration in seconds
            "language": "en",
            "speaker_count": 1   # updated by diarization later
        }
    """
    model = get_whisper_model()

    print(f"[Whisper] Transcribing: {audio_path}")

    # Whisper transcription with word-level timestamps
    # verbose=False keeps the output clean
    result = model.transcribe(
        audio_path,
        verbose=False,
        word_timestamps=True,        # get timestamps for each word
        task="transcribe",           # use "translate" to translate to English
        language=None,               # None = auto-detect language
    )

    # Convert Whisper's segment format to our standard format
    transcript_segments = []
    for segment in result["segments"]:
        transcript_segments.append({
            "speaker": "Speaker_1",          # placeholder until diarization runs
            "start": round(segment["start"], 2),
            "end": round(segment["end"], 2),
            "duration": round(segment["end"] - segment["start"], 2),
            "text": segment["text"].strip(),
            "words": segment.get("words", []),  # word-level timestamps
        })

    # Calculate total duration
    total_duration = 0.0
    if transcript_segments:
        total_duration = transcript_segments[-1]["end"]

    print(f"[Whisper] Done. {len(transcript_segments)} segments, {total_duration:.1f}s duration")

    return {
        "transcript": transcript_segments,
        "full_text": result["text"].strip(),
        "duration": total_duration,
        "language": result.get("language", "en"),
        "speaker_count": 1,  # will be updated after diarization
    }


def format_transcript_as_text(transcript: list) -> str:
    """
    Convert transcript segments list to a readable text format.

    Input:  [{"speaker": "Akash", "start": 0.0, "text": "Hello..."}, ...]
    Output: "Akash [00:00]: Hello...\nRahul [00:05]: Hi there...\n"

    This is useful when passing transcript to LLMs as context.
    """
    lines = []
    for segment in transcript:
        speaker = segment.get("speaker", "Unknown")
        start_seconds = int(segment.get("start", 0))
        minutes = start_seconds // 60
        seconds = start_seconds % 60
        timestamp = f"{minutes:02d}:{seconds:02d}"
        text = segment.get("text", "").strip()
        lines.append(f"{speaker} [{timestamp}]: {text}")
    return "\n".join(lines)


def get_transcript_stats(transcript: list) -> dict:
    """
    Calculate basic statistics about a transcript.

    Returns word count, segment count, and unique speakers.
    """
    if not transcript:
        return {"word_count": 0, "segment_count": 0, "speakers": []}

    all_text = " ".join(seg.get("text", "") for seg in transcript)
    word_count = len(all_text.split())
    speakers = list(set(seg.get("speaker", "Unknown") for seg in transcript))

    return {
        "word_count": word_count,
        "segment_count": len(transcript),
        "speakers": speakers,
        "speaker_count": len(speakers),
    }
