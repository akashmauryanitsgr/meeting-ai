"""
voice_profiles.py
=================
Speaker voice profile management.

Voice profiles allow the system to automatically recognize speakers
by their voice, eliminating the need to manually label "Speaker_1" etc.

How it works:
    1. User records a 10-20 second voice sample
    2. We extract a voice embedding (numerical fingerprint of their voice)
    3. We store the embedding in Chroma with the speaker's name
    4. During meeting analysis, speaker segments are compared against profiles
    5. If a match is found above a threshold, the speaker is auto-labeled

Files are stored in:
    ./voice_profiles/
        profiles.json      ← metadata for all profiles
        samples/           ← original audio samples
"""

import os
import json
import uuid
from typing import Optional
from datetime import datetime


# ── Configuration ──────────────────────────────────────────────────────────

PROFILES_DIR = os.getenv("VOICE_PROFILES_DIR", "./voice_profiles")
PROFILES_JSON = os.path.join(PROFILES_DIR, "profiles.json")
SAMPLES_DIR = os.path.join(PROFILES_DIR, "samples")

# Similarity threshold for voice matching (0-1)
# Higher = stricter matching, fewer false positives
MATCH_THRESHOLD = float(os.getenv("VOICE_MATCH_THRESHOLD", "0.82"))


# ── Core Functions ─────────────────────────────────────────────────────────

def save_voice_profile(speaker_name: str, audio_path: str) -> dict:
    """
    Create and save a new voice profile from an audio sample.

    Steps:
    1. Generate a unique profile ID
    2. Copy the audio sample to our storage directory
    3. Create a voice embedding from the audio
    4. Store the embedding in Chroma vector DB
    5. Save profile metadata to profiles.json

    Args:
        speaker_name : Human-readable name for this speaker
        audio_path   : Path to a 10-20s audio recording

    Returns:
        Profile dict with id, name, created_at, etc.
    """
    # Ensure storage directories exist
    os.makedirs(SAMPLES_DIR, exist_ok=True)

    # Generate unique profile ID
    profile_id = str(uuid.uuid4())[:8]

    # Copy audio sample to our storage with profile ID as filename
    file_ext = os.path.splitext(audio_path)[1] or ".wav"
    sample_filename = f"{profile_id}{file_ext}"
    sample_path = os.path.join(SAMPLES_DIR, sample_filename)

    import shutil
    shutil.copy2(audio_path, sample_path)

    # Generate voice embedding from audio
    embedding = _create_voice_embedding(audio_path)

    # Store embedding in Chroma if available
    _store_embedding_in_chroma(profile_id, speaker_name, embedding)

    # Build profile metadata
    profile = {
        "profile_id": profile_id,
        "speaker_name": speaker_name,
        "sample_file": sample_filename,
        "embedding_stored": embedding is not None,
        "created_at": datetime.now().isoformat(),
        "meeting_count": 0,
        "notes": "",
    }

    # Save to profiles.json
    _save_profile_to_json(profile)

    print(f"[VoiceProfiles] Created profile for '{speaker_name}' (ID: {profile_id})")
    return profile


def list_voice_profiles() -> list:
    """
    Return all saved voice profiles.

    Returns:
        List of profile dicts, sorted by name alphabetically.
    """
    profiles = _load_profiles_json()
    return sorted(profiles.values(), key=lambda p: p.get("speaker_name", ""))


def get_voice_profile(profile_id: str) -> Optional[dict]:
    """
    Get a single voice profile by ID.

    Args:
        profile_id: The profile's unique ID

    Returns:
        Profile dict or None if not found
    """
    profiles = _load_profiles_json()
    return profiles.get(profile_id)


def delete_voice_profile(profile_id: str) -> bool:
    """
    Delete a voice profile and its audio sample.

    Args:
        profile_id: The profile ID to delete

    Returns:
        True if deleted, False if not found
    """
    profiles = _load_profiles_json()

    if profile_id not in profiles:
        return False

    profile = profiles[profile_id]

    # Delete the audio sample file
    sample_file = profile.get("sample_file", "")
    sample_path = os.path.join(SAMPLES_DIR, sample_file)
    if os.path.exists(sample_path):
        os.remove(sample_path)
        print(f"[VoiceProfiles] Deleted sample: {sample_path}")

    # Remove from Chroma
    _delete_embedding_from_chroma(profile_id)

    # Remove from profiles.json
    del profiles[profile_id]
    _write_profiles_json(profiles)

    print(f"[VoiceProfiles] Deleted profile {profile_id} ({profile.get('speaker_name', '')})")
    return True


def match_speaker_to_profile(audio_path: str, raw_speaker_label: str) -> Optional[str]:
    """
    Try to match a speaker segment to a saved voice profile.

    Called during meeting analysis when mode='voice-profile'.

    Args:
        audio_path        : Path to the full meeting audio (we extract the relevant segment)
        raw_speaker_label : pyannote's speaker label (e.g. "SPEAKER_00")

    Returns:
        Matched speaker name (e.g. "Akash") or None if no match found
    """
    profiles = _load_profiles_json()

    if not profiles:
        print("[VoiceProfiles] No profiles saved yet")
        return None

    # Create embedding from the speaker's audio segment
    speaker_embedding = _create_voice_embedding(audio_path)

    if speaker_embedding is None:
        return None

    # Search Chroma for closest matching voice profile
    try:
        from vector_store import find_matching_voice
        matched_name = find_matching_voice(
            query_embedding=speaker_embedding,
            threshold=MATCH_THRESHOLD,
        )
        return matched_name
    except Exception as e:
        print(f"[VoiceProfiles] Matching error: {e}")
        return None


def update_profile_meeting_count(speaker_name: str):
    """
    Increment the meeting count for a speaker profile.
    Called when a speaker is recognized in a new meeting.
    """
    profiles = _load_profiles_json()

    for profile_id, profile in profiles.items():
        if profile.get("speaker_name") == speaker_name:
            profile["meeting_count"] = profile.get("meeting_count", 0) + 1
            profiles[profile_id] = profile
            break

    _write_profiles_json(profiles)


# ── Voice Embedding ────────────────────────────────────────────────────────

def _create_voice_embedding(audio_path: str) -> Optional[list]:
    """
    Create a numerical voice embedding from an audio file.

    This is the numerical "fingerprint" of someone's voice.
    Uses SpeechBrain's ECAPA-TDNN model for proper speaker verification.

    Args:
        audio_path: Path to audio file

    Returns:
        List of floats (the voice embedding vector) or None on failure
    """
    try:
        from embeddings import embed_voice_sample
        embedding = embed_voice_sample(audio_path)
        print(f"[VoiceProfiles] Created voice embedding ({len(embedding)} dims)")
        return embedding
    except Exception as e:
        print(f"[VoiceProfiles] Could not create voice embedding: {e}")
        return None


def _store_embedding_in_chroma(profile_id: str, speaker_name: str, embedding: Optional[list]):
    """Store a voice embedding in the Chroma vector database."""
    if embedding is None:
        print(f"[VoiceProfiles] Skipping Chroma storage — no embedding for {speaker_name}")
        return

    try:
        from vector_store import store_voice_embedding
        store_voice_embedding(
            profile_id=profile_id,
            speaker_name=speaker_name,
            embedding=embedding,
        )
    except Exception as e:
        print(f"[VoiceProfiles] Chroma storage error: {e}")


def _delete_embedding_from_chroma(profile_id: str):
    """Remove a voice embedding from Chroma."""
    try:
        from vector_store import get_voice_collection
        collection = get_voice_collection()
        collection.delete(ids=[profile_id])
    except Exception as e:
        print(f"[VoiceProfiles] Chroma deletion error: {e}")


# ── JSON Storage Helpers ───────────────────────────────────────────────────

def _load_profiles_json() -> dict:
    """Load profiles from the JSON file. Returns empty dict if file doesn't exist."""
    if not os.path.exists(PROFILES_JSON):
        return {}

    try:
        with open(PROFILES_JSON, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {}


def _save_profile_to_json(profile: dict):
    """Add or update a single profile in the JSON file."""
    profiles = _load_profiles_json()
    profiles[profile["profile_id"]] = profile
    _write_profiles_json(profiles)


def _write_profiles_json(profiles: dict):
    """Write the complete profiles dict to the JSON file."""
    os.makedirs(PROFILES_DIR, exist_ok=True)
    with open(PROFILES_JSON, "w") as f:
        json.dump(profiles, f, indent=2)
