"""
embeddings.py
=============
Text embeddings using BGE (BAAI General Embedding) model.

Embeddings convert text into high-dimensional vectors (arrays of numbers).
Similar text gets similar vectors, which enables semantic search.

Example:
    "What tasks were assigned?" 
    → [0.12, -0.45, 0.88, ...]  (384 numbers)
    
    This vector is then searched against our stored transcript embeddings
    to find the most relevant meeting segments.

Why BGE-small-en?
    - Optimized for English text retrieval
    - Small size: fast inference, low memory
    - High quality: competitive with larger models
    - Free and open-source (via HuggingFace)

Install:
    pip install sentence-transformers

Model: BAAI/bge-small-en-v1.5
    - Embedding dimension: 384
    - Max tokens: 512
    - Size: ~130MB
"""

import os
from typing import Optional
from sentence_transformers import SentenceTransformer


# ── Load BGE Model ─────────────────────────────────────────────────────────

BGE_MODEL_NAME = os.getenv("BGE_MODEL", "BAAI/bge-small-en-v1.5")
_embedding_model: Optional[SentenceTransformer] = None


def get_embedding_model() -> SentenceTransformer:
    """
    Load and cache the BGE embedding model.

    First call downloads the model (~130MB) and loads it.
    Subsequent calls return the cached model instantly.
    """
    global _embedding_model
    if _embedding_model is None:
        print(f"[Embeddings] Loading BGE model: {BGE_MODEL_NAME}")
        _embedding_model = SentenceTransformer(BGE_MODEL_NAME)
        print("[Embeddings] BGE model loaded!")
    return _embedding_model


# ── Main Embedding Functions ───────────────────────────────────────────────

def embed_text(text: str) -> list:
    """
    Convert a single piece of text into an embedding vector.

    Used for:
    - Embedding search queries (for RAG chat)
    - Embedding voice descriptions
    - Quick single-text embedding

    Args:
        text: Any text string

    Returns:
        List of 384 floating-point numbers (the embedding vector)

    Example:
        embed_text("What decisions were made about the database?")
        → [0.12, -0.45, 0.88, ...]
    """
    model = get_embedding_model()

    # BGE models work best with a query prefix for retrieval tasks
    # (This is specific to BGE models — other models don't need this)
    prefixed_text = f"Represent this sentence: {text}"

    embedding = model.encode(prefixed_text, normalize_embeddings=True)
    return embedding.tolist()


def embed_transcript(transcript: list) -> list:
    """
    Embed all segments of a meeting transcript.

    Splits the transcript into chunks and embeds each chunk.
    These embeddings are stored in Chroma for later retrieval.

    Args:
        transcript: List of transcript segments from Whisper

    Returns:
        List of dicts, each with a text chunk and its embedding:
        [
            {
                "chunk_id": "chunk_0",
                "text": "Akash [00:00]: Let's discuss the auth system...",
                "embedding": [0.12, -0.45, ...],
                "speaker": "Akash",
                "start_time": 0.0,
                "end_time": 45.0,
            },
            ...
        ]
    """
    model = get_embedding_model()

    # Group transcript segments into chunks for embedding
    # (Chroma works better with chunks of ~200-500 words)
    chunks = _create_transcript_chunks(transcript, chunk_size=5)

    print(f"[Embeddings] Embedding {len(chunks)} transcript chunks...")

    # Get all chunk texts for batch embedding (faster than one-by-one)
    chunk_texts = [chunk["text"] for chunk in chunks]
    prefixed_texts = [f"Represent this sentence: {t}" for t in chunk_texts]

    # Batch encode all chunks at once
    embeddings_matrix = model.encode(
        prefixed_texts,
        normalize_embeddings=True,
        batch_size=32,
        show_progress_bar=len(chunks) > 20,
    )

    # Combine chunks with their embeddings
    embedded_chunks = []
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings_matrix)):
        embedded_chunks.append({
            "chunk_id": f"chunk_{i}",
            **chunk,
            "embedding": embedding.tolist(),
        })

    print(f"[Embeddings] Done. {len(embedded_chunks)} chunks embedded.")
    return embedded_chunks


def embed_query(query: str) -> list:
    """
    Embed a search query for RAG retrieval.

    BGE uses slightly different prefixes for queries vs documents.
    For retrieval: "Represent this question for searching relevant passages: {query}"

    Args:
        query: User's question or search query

    Returns:
        Embedding vector (list of 384 floats)
    """
    model = get_embedding_model()

    # BGE query prefix for retrieval tasks
    prefixed_query = f"Represent this question for searching relevant passages: {query}"
    embedding = model.encode(prefixed_query, normalize_embeddings=True)

    return embedding.tolist()


def embed_voice_sample(audio_path: str) -> list:
    """
    Create a voice embedding from an audio sample.

    This uses a different approach than text embedding — we extract
    audio features (MFCCs or spectral features) and encode them.

    In production, you'd use a proper speaker verification model
    like SpeechBrain's ECAPA-TDNN or similar.

    Args:
        audio_path: Path to audio file (10-20 seconds recommended)

    Returns:
        Voice embedding vector
    """
    try:
        # Try using SpeechBrain for voice embeddings
        from speechbrain.inference.classifiers import EncoderClassifier

        classifier = EncoderClassifier.from_hparams(
            source="speechbrain/spkrec-ecapa-voxceleb"
        )
        import torchaudio
        signal, fs = torchaudio.load(audio_path)
        embeddings = classifier.encode_batch(signal)
        return embeddings.squeeze().tolist()

    except ImportError:
        # Fallback: use basic audio features as a proxy
        print("[Embeddings] SpeechBrain not installed. Using fallback voice embedding.")
        return _basic_audio_features(audio_path)


def _basic_audio_features(audio_path: str) -> list:
    """
    Extract basic audio features as a simple voice embedding fallback.

    This is NOT a proper voice embedding (won't do real speaker recognition),
    but serves as a placeholder when SpeechBrain is not installed.
    """
    try:
        import librosa
        import numpy as np

        # Load audio file
        y, sr = librosa.load(audio_path, sr=16000, duration=20)

        # Extract MFCC features (standard audio fingerprint)
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40)

        # Use mean + std as a simple fixed-length representation
        features = np.concatenate([mfcc.mean(axis=1), mfcc.std(axis=1)])
        return features.tolist()

    except Exception as e:
        print(f"[Embeddings] Audio feature extraction failed: {e}")
        # Return a zero vector as last resort
        return [0.0] * 80


# ── Chunking Helper ────────────────────────────────────────────────────────

def _create_transcript_chunks(transcript: list, chunk_size: int = 5) -> list:
    """
    Group transcript segments into overlapping chunks for embedding.

    Why chunk? LLMs and embedding models have token limits.
    Grouping 5 segments together gives enough context per chunk.

    Args:
        transcript : List of transcript segments
        chunk_size : Number of segments to group together

    Returns:
        List of chunk dicts with combined text and metadata.
    """
    chunks = []
    overlap = 1  # include last segment of previous chunk for continuity

    for i in range(0, len(transcript), chunk_size - overlap):
        segment_group = transcript[i : i + chunk_size]
        if not segment_group:
            continue

        # Combine text from all segments in this chunk
        text_parts = []
        for seg in segment_group:
            speaker = seg.get("speaker", "Speaker")
            text = seg.get("text", "").strip()
            start = seg.get("start", 0)
            minutes = int(start) // 60
            seconds = int(start) % 60
            text_parts.append(f"{speaker} [{minutes:02d}:{seconds:02d}]: {text}")

        combined_text = " ".join(text_parts)

        chunks.append({
            "text": combined_text,
            "start_time": segment_group[0].get("start", 0),
            "end_time": segment_group[-1].get("end", 0),
            "speaker": segment_group[0].get("speaker", "Unknown"),
            "segment_count": len(segment_group),
        })

    return chunks


def cosine_similarity(vec1: list, vec2: list) -> float:
    """
    Calculate cosine similarity between two embedding vectors.

    Result is between 0 (completely different) and 1 (identical).
    Used for voice profile matching and similarity search.

    Args:
        vec1, vec2: Embedding vectors (same length)

    Returns:
        Similarity score between 0 and 1
    """
    import math

    if len(vec1) != len(vec2):
        raise ValueError("Vectors must have the same length")

    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    magnitude1 = math.sqrt(sum(a * a for a in vec1))
    magnitude2 = math.sqrt(sum(b * b for b in vec2))

    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0

    return dot_product / (magnitude1 * magnitude2)
