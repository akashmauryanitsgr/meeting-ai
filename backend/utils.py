"""
utils.py
========
Utility helper functions used across the backend.

Contains:
- File upload handling
- Meeting data persistence (save/load JSON)
- Path management
- Logging helpers
- Input validation
"""

import os
import json
import uuid
import shutil
from typing import Optional
from datetime import datetime
from fastapi import UploadFile


# ── Directory Configuration ────────────────────────────────────────────────

UPLOADS_DIR = os.getenv("UPLOADS_DIR", "./uploads")
MEETINGS_DATA_DIR = os.getenv("MEETINGS_DATA_DIR", "./meetings_data")

# Allowed audio file formats
ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm", ".mp4"}
MAX_FILE_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "500"))


# ── File Upload Handling ───────────────────────────────────────────────────

async def save_upload_file(upload_file: UploadFile) -> str:
    """
    Save an uploaded file to the uploads directory.

    Validates the file type and size, then writes it to disk
    with a unique filename to avoid collisions.

    Args:
        upload_file: FastAPI UploadFile object from the request

    Returns:
        Path to the saved file on disk

    Raises:
        ValueError: If file type is not allowed
    """
    # Validate file extension
    original_name = upload_file.filename or "audio.mp3"
    file_ext = os.path.splitext(original_name)[1].lower()

    if file_ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise ValueError(
            f"File type '{file_ext}' not allowed. "
            f"Accepted: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}"
        )

    # Create uploads directory if it doesn't exist
    os.makedirs(UPLOADS_DIR, exist_ok=True)

    # Generate unique filename to prevent overwriting existing files
    unique_id = str(uuid.uuid4())[:8]
    safe_name = _sanitize_filename(original_name)
    filename = f"{unique_id}_{safe_name}"
    file_path = os.path.join(UPLOADS_DIR, filename)

    # Write file to disk in chunks to handle large files efficiently
    print(f"[Utils] Saving upload: {filename}")

    with open(file_path, "wb") as f:
        content = await upload_file.read()

        # Check file size
        size_mb = len(content) / (1024 * 1024)
        if size_mb > MAX_FILE_SIZE_MB:
            raise ValueError(
                f"File too large: {size_mb:.1f}MB. Maximum: {MAX_FILE_SIZE_MB}MB"
            )

        f.write(content)

    print(f"[Utils] Saved: {file_path} ({size_mb:.1f}MB)")
    return file_path


def _sanitize_filename(filename: str) -> str:
    """
    Make a filename safe for the filesystem.

    Removes special characters that could cause issues on different OSes.
    Converts spaces to underscores. Limits length to 50 characters.
    """
    # Keep only alphanumeric, dots, underscores, hyphens
    safe = ""
    for char in filename:
        if char.isalnum() or char in (".", "_", "-"):
            safe += char
        elif char == " ":
            safe += "_"

    # Limit total length
    name, ext = os.path.splitext(safe)
    safe_name = name[:46] + ext  # 46 + 4 for extension = 50 chars
    return safe_name or f"audio{ext}"


def delete_upload_file(file_path: str):
    """
    Delete an uploaded file after processing.

    We delete uploads after extracting the transcript to save disk space.
    The transcript is stored instead, which is much smaller.

    Args:
        file_path: Path to the file to delete
    """
    if os.path.exists(file_path):
        os.remove(file_path)
        print(f"[Utils] Deleted upload: {file_path}")


# ── Meeting Data Persistence ───────────────────────────────────────────────

def save_meeting_data(meeting_id: str, meeting_data: dict):
    """
    Save complete meeting data to a JSON file.

    We store full meeting data (transcript, tasks, decisions, etc.)
    in a simple JSON file per meeting. This is separate from Chroma,
    which only stores embeddings.

    The JSON files are easy to read, debug, and back up.

    Args:
        meeting_id   : Unique meeting identifier
        meeting_data : Complete meeting data dict
    """
    os.makedirs(MEETINGS_DATA_DIR, exist_ok=True)
    file_path = os.path.join(MEETINGS_DATA_DIR, f"{meeting_id}.json")

    # Add timestamps if not present
    if "created_at" not in meeting_data:
        meeting_data["created_at"] = datetime.now().isoformat()
    meeting_data["updated_at"] = datetime.now().isoformat()

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(meeting_data, f, indent=2, ensure_ascii=False)

    print(f"[Utils] Saved meeting data: {file_path}")


def load_meeting_data(meeting_id: str) -> Optional[dict]:
    """
    Load meeting data from its JSON file.

    Args:
        meeting_id: The meeting to load

    Returns:
        Meeting data dict, or None if not found
    """
    file_path = os.path.join(MEETINGS_DATA_DIR, f"{meeting_id}.json")

    if not os.path.exists(file_path):
        print(f"[Utils] Meeting not found: {meeting_id}")
        return None

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return data


def list_all_meeting_files() -> list:
    """
    List all saved meeting JSON files.

    Returns:
        List of meeting data dicts, sorted newest first.
    """
    if not os.path.exists(MEETINGS_DATA_DIR):
        return []

    meetings = []
    for filename in os.listdir(MEETINGS_DATA_DIR):
        if filename.endswith(".json"):
            file_path = os.path.join(MEETINGS_DATA_DIR, filename)
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                # Return only summary info, not full transcript (large)
                meetings.append({
                    "meeting_id": data.get("meeting_id", ""),
                    "title": data.get("title", "Untitled"),
                    "created_at": data.get("created_at", ""),
                    "summary": data.get("summary", ""),
                    "task_count": len(data.get("tasks", [])),
                    "decision_count": len(data.get("decisions", [])),
                    "speaker_count": data.get("speaker_count", 1),
                    "duration": data.get("duration", 0),
                })
            except (json.JSONDecodeError, KeyError):
                continue

    # Sort by creation date, newest first
    meetings.sort(key=lambda m: m.get("created_at", ""), reverse=True)
    return meetings


def delete_meeting_data(meeting_id: str) -> bool:
    """
    Delete a meeting's JSON data file.

    Args:
        meeting_id: The meeting ID to delete

    Returns:
        True if deleted, False if file not found
    """
    file_path = os.path.join(MEETINGS_DATA_DIR, f"{meeting_id}.json")

    if not os.path.exists(file_path):
        return False

    os.remove(file_path)
    print(f"[Utils] Deleted meeting data: {file_path}")
    return True


# ── Validation Helpers ─────────────────────────────────────────────────────

def validate_summary_type(summary_type: str) -> str:
    """
    Validate and normalize the summary type.

    Args:
        summary_type: User-provided summary type string

    Returns:
        Normalized summary type: "short", "long", or "technical"

    Raises:
        ValueError: If summary_type is not one of the valid options
    """
    valid_types = {"short", "long", "technical"}
    normalized = summary_type.lower().strip()

    if normalized not in valid_types:
        raise ValueError(
            f"Invalid summary type: '{summary_type}'. "
            f"Must be one of: {', '.join(valid_types)}"
        )

    return normalized


def validate_meeting_id(meeting_id: str) -> str:
    """
    Validate a meeting ID (basic sanity check).

    Args:
        meeting_id: The meeting ID to validate

    Returns:
        The meeting ID if valid

    Raises:
        ValueError: If the meeting ID looks malformed
    """
    if not meeting_id:
        raise ValueError("Meeting ID cannot be empty")

    # Only allow alphanumeric and hyphens (UUID format)
    allowed = set("abcdefghijklmnopqrstuvwxyz0123456789-_")
    if not all(c in allowed for c in meeting_id.lower()):
        raise ValueError(f"Invalid meeting ID format: '{meeting_id}'")

    return meeting_id


# ── Logging Helpers ────────────────────────────────────────────────────────

def log_pipeline_start(audio_filename: str, options: dict):
    """Log the start of the AI processing pipeline."""
    print("\n" + "=" * 50)
    print(f"[Pipeline] Starting analysis")
    print(f"  File    : {audio_filename}")
    print(f"  Diarize : {options.get('enable_diarization', True)}")
    print(f"  Mode    : {options.get('diarization_mode', 'basic')}")
    print("=" * 50)


def log_pipeline_done(meeting_id: str, stats: dict):
    """Log the completion of the AI processing pipeline."""
    print("\n" + "=" * 50)
    print(f"[Pipeline] Analysis complete!")
    print(f"  Meeting ID  : {meeting_id}")
    print(f"  Segments    : {stats.get('segment_count', 0)}")
    print(f"  Speakers    : {stats.get('speaker_count', 0)}")
    print(f"  Tasks       : {stats.get('task_count', 0)}")
    print(f"  Decisions   : {stats.get('decision_count', 0)}")
    print(f"  Topics      : {stats.get('topic_count', 0)}")
    print("=" * 50 + "\n")


def format_duration(seconds: float) -> str:
    """
    Format a duration in seconds to a human-readable string.

    Examples:
        format_duration(65)   → "1m 5s"
        format_duration(3661) → "1h 1m"
        format_duration(45)   → "45s"
    """
    total_seconds = int(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60

    if hours > 0:
        return f"{hours}h {minutes}m"
    elif minutes > 0:
        return f"{minutes}m {secs}s"
    else:
        return f"{secs}s"
