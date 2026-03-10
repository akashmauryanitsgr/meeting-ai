"""
vector_store.py
===============
Vector database operations using Chroma.

Chroma is an open-source, embeddable vector database.
We use it to store meeting transcript embeddings and enable
semantic search across all meetings.

How it works:
    1. Each meeting transcript is split into chunks
    2. Each chunk is embedded (converted to a vector) using BGE
    3. Vectors are stored in Chroma with metadata (speaker, time, meeting_id)
    4. When a user asks a question, we embed the question
    5. Chroma finds the transcript chunks most similar to the question
    6. Those chunks are fed to Llama-3 to generate an answer

Install:
    pip install chromadb

Chroma stores data in a local folder (./chroma_db by default).
No external database server needed!
"""

import os
import uuid
import json
from datetime import datetime
from typing import Optional
import chromadb
from chromadb.config import Settings


# ── Chroma Setup ───────────────────────────────────────────────────────────

# Where Chroma stores its data on disk
CHROMA_DB_PATH = os.getenv("CHROMA_DB_PATH", "./chroma_db")

# Collection names — like tables in a regular database
MEETINGS_COLLECTION = "meeting_transcripts"
VOICE_PROFILES_COLLECTION = "voice_profiles"

# Singleton client — created once, reused
_chroma_client: Optional[chromadb.Client] = None


def get_chroma_client() -> chromadb.Client:
    """
    Get or create the Chroma database client.

    Uses persistent storage so data survives server restarts.
    """
    global _chroma_client
    if _chroma_client is None:
        print(f"[Chroma] Connecting to database at: {CHROMA_DB_PATH}")
        _chroma_client = chromadb.PersistentClient(
            path=CHROMA_DB_PATH,
            settings=Settings(anonymized_telemetry=False),
        )
        print("[Chroma] Connected!")
    return _chroma_client


def get_meetings_collection():
    """Get the collection that stores meeting transcript embeddings."""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=MEETINGS_COLLECTION,
        metadata={"description": "Meeting transcript chunks with embeddings"},
    )


def get_voice_collection():
    """Get the collection that stores voice profile embeddings."""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=VOICE_PROFILES_COLLECTION,
        metadata={"description": "Speaker voice profile embeddings"},
    )


# ── Store Meeting ──────────────────────────────────────────────────────────

def store_meeting(
    title: str,
    transcript: list,
    embeddings: list,
    tasks: list,
    decisions: list,
    topics: list,
    summary: str,
) -> str:
    """
    Store a meeting and its embeddings in Chroma.

    Args:
        title      : Meeting title
        transcript : Full transcript segments
        embeddings : List of embedded chunks from embeddings.py
        tasks      : Extracted action items
        decisions  : Extracted decisions
        topics     : Detected topics
        summary    : Short meeting summary

    Returns:
        meeting_id : Unique ID for this meeting (use to retrieve later)
    """
    collection = get_meetings_collection()

    # Generate a unique meeting ID
    meeting_id = str(uuid.uuid4())[:8]

    print(f"[Chroma] Storing {len(embeddings)} chunks for meeting: {meeting_id}")

    # Store each embedded chunk in Chroma
    # Chroma needs: ids, embeddings, documents (text), metadatas
    chunk_ids = []
    chunk_embeddings = []
    chunk_texts = []
    chunk_metadatas = []

    for chunk in embeddings:
        chunk_id = f"{meeting_id}_{chunk['chunk_id']}"
        chunk_ids.append(chunk_id)
        chunk_embeddings.append(chunk["embedding"])
        chunk_texts.append(chunk["text"])

        # Metadata helps filter results later
        # (e.g., search only in a specific meeting)
        chunk_metadatas.append({
            "meeting_id": meeting_id,
            "meeting_title": title,
            "start_time": chunk.get("start_time", 0),
            "end_time": chunk.get("end_time", 0),
            "speaker": chunk.get("speaker", "Unknown"),
            "date": datetime.now().strftime("%Y-%m-%d"),
        })

    # Add all chunks to Chroma in one batch call
    collection.add(
        ids=chunk_ids,
        embeddings=chunk_embeddings,
        documents=chunk_texts,
        metadatas=chunk_metadatas,
    )

    # Also store meeting-level metadata in a separate JSON file
    # (Chroma is optimized for search, not full data retrieval)
    _store_meeting_index(
        meeting_id=meeting_id,
        title=title,
        summary=summary,
        task_count=len(tasks),
        decision_count=len(decisions),
        topic_count=len(topics),
        chunk_count=len(embeddings),
    )

    print(f"[Chroma] Stored meeting {meeting_id} with {len(embeddings)} chunks")
    return meeting_id


def search_meetings(query_embedding: list, meeting_id: Optional[str] = None, n_results: int = 5) -> list:
    """
    Search for transcript chunks similar to a query embedding.

    This is the core of the RAG system — we find the most relevant
    parts of meeting transcripts to answer a user's question.

    Args:
        query_embedding : Embedding of the user's question
        meeting_id      : If set, search only within this meeting.
                          If None, search across ALL meetings.
        n_results       : Number of similar chunks to return

    Returns:
        List of relevant transcript chunks with similarity scores:
        [
            {
                "text": "Akash [00:04]: We should use Chroma...",
                "meeting_id": "abc123",
                "meeting_title": "Q4 Planning",
                "similarity": 0.92,
                "start_time": 240.0,
            },
            ...
        ]
    """
    collection = get_meetings_collection()

    # Build optional filter for specific meeting
    where_filter = None
    if meeting_id:
        where_filter = {"meeting_id": {"$eq": meeting_id}}

    # Query Chroma for similar chunks
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count()),
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    # Format results
    formatted_results = []
    if results and results["documents"] and results["documents"][0]:
        for text, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            # Chroma returns distance (lower = more similar)
            # Convert to similarity score (higher = more similar)
            similarity = 1 - distance

            formatted_results.append({
                "text": text,
                "meeting_id": metadata.get("meeting_id", ""),
                "meeting_title": metadata.get("meeting_title", ""),
                "start_time": metadata.get("start_time", 0),
                "speaker": metadata.get("speaker", ""),
                "similarity": round(similarity, 3),
            })

    return formatted_results


def get_all_meetings() -> list:
    """
    Return a list of all meetings stored in the system.

    Reads from the meeting index file (not Chroma) for efficiency.
    """
    index_path = os.path.join(CHROMA_DB_PATH, "meeting_index.json")

    if not os.path.exists(index_path):
        return []

    with open(index_path, "r") as f:
        index = json.load(f)

    # Return meetings sorted by date (newest first)
    meetings = list(index.values())
    meetings.sort(key=lambda m: m.get("created_at", ""), reverse=True)
    return meetings


def delete_meeting(meeting_id: str) -> bool:
    """
    Delete a meeting and all its chunks from Chroma.

    Args:
        meeting_id: The meeting ID to delete

    Returns:
        True if deleted, False if not found
    """
    collection = get_meetings_collection()

    # Find all chunk IDs for this meeting
    results = collection.get(
        where={"meeting_id": {"$eq": meeting_id}},
        include=["metadatas"],
    )

    if not results["ids"]:
        return False

    # Delete all chunks
    collection.delete(ids=results["ids"])

    # Remove from index
    _remove_from_meeting_index(meeting_id)

    print(f"[Chroma] Deleted meeting {meeting_id}")
    return True


# ── Voice Profile Storage ──────────────────────────────────────────────────

def store_voice_embedding(profile_id: str, speaker_name: str, embedding: list):
    """Store a voice profile embedding in Chroma."""
    collection = get_voice_collection()

    collection.add(
        ids=[profile_id],
        embeddings=[embedding],
        documents=[f"Voice profile for {speaker_name}"],
        metadatas=[{"speaker_name": speaker_name, "profile_id": profile_id}],
    )
    print(f"[Chroma] Stored voice profile for {speaker_name}")


def find_matching_voice(query_embedding: list, threshold: float = 0.85) -> Optional[str]:
    """
    Find the closest matching voice profile to a query embedding.

    Args:
        query_embedding : Voice embedding to match
        threshold       : Minimum similarity to consider a match (0-1)

    Returns:
        Speaker name if a match is found above threshold, else None
    """
    collection = get_voice_collection()

    if collection.count() == 0:
        return None

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=1,
        include=["metadatas", "distances"],
    )

    if results and results["distances"] and results["distances"][0]:
        distance = results["distances"][0][0]
        similarity = 1 - distance

        if similarity >= threshold:
            speaker_name = results["metadatas"][0][0].get("speaker_name", "Unknown")
            print(f"[Chroma] Voice match: {speaker_name} (similarity: {similarity:.2f})")
            return speaker_name

    return None


# ── Meeting Index (JSON file) ──────────────────────────────────────────────

def _store_meeting_index(meeting_id: str, **metadata):
    """
    Save meeting metadata to a JSON index file.

    This allows fast listing of all meetings without querying Chroma.
    """
    index_path = os.path.join(CHROMA_DB_PATH, "meeting_index.json")
    os.makedirs(CHROMA_DB_PATH, exist_ok=True)

    # Load existing index or create new one
    if os.path.exists(index_path):
        with open(index_path, "r") as f:
            index = json.load(f)
    else:
        index = {}

    # Add this meeting to the index
    index[meeting_id] = {
        "meeting_id": meeting_id,
        "created_at": datetime.now().isoformat(),
        **metadata,
    }

    with open(index_path, "w") as f:
        json.dump(index, f, indent=2)


def _remove_from_meeting_index(meeting_id: str):
    """Remove a meeting from the JSON index file."""
    index_path = os.path.join(CHROMA_DB_PATH, "meeting_index.json")

    if not os.path.exists(index_path):
        return

    with open(index_path, "r") as f:
        index = json.load(f)

    index.pop(meeting_id, None)

    with open(index_path, "w") as f:
        json.dump(index, f, indent=2)
