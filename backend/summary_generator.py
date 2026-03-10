"""
summary_generator.py
====================
Dedicated module for generating different types of meeting summaries.

This is a higher-level wrapper around the LLM analysis functions,
providing additional formatting, caching, and summary management.

Summary Types:
    1. Short Summary    — 2-3 sentences, quick overview
    2. Long Summary     — Full detailed breakdown
    3. Technical Summary — Engineering/architecture focused

This module also handles:
    - Caching generated summaries so we don't re-generate
    - Chunking very long transcripts for the LLM context window
    - Formatting summaries for different output formats (text, HTML, markdown)
"""

import os
import json
from typing import Optional
from llm_analysis import generate_summary, call_llm
from transcription import format_transcript_as_text


# ── Summary Cache ──────────────────────────────────────────────────────────
# Simple in-memory cache to avoid regenerating the same summaries.
# Key: "{meeting_id}_{summary_type}"  |  Value: summary string

_summary_cache: dict = {}

# Maximum number of characters to send to the LLM at once.
# Long meetings need to be chunked to fit in the context window.
MAX_TRANSCRIPT_CHARS = 12000  # ~3000 tokens for Llama-3


def get_or_generate_summary(
    meeting_id: str,
    transcript: list,
    summary_type: str = "short",
    force_regenerate: bool = False,
) -> str:
    """
    Get a cached summary or generate a new one.

    Args:
        meeting_id       : Unique meeting identifier for caching
        transcript       : List of transcript segments
        summary_type     : "short", "long", or "technical"
        force_regenerate : If True, ignore cache and regenerate

    Returns:
        Summary string
    """
    cache_key = f"{meeting_id}_{summary_type}"

    # Return cached version if available
    if not force_regenerate and cache_key in _summary_cache:
        print(f"[Summary] Using cached {summary_type} summary for {meeting_id}")
        return _summary_cache[cache_key]

    # Generate new summary
    print(f"[Summary] Generating {summary_type} summary for {meeting_id}...")

    # Check if transcript needs chunking
    transcript_text = format_transcript_as_text(transcript)

    if len(transcript_text) > MAX_TRANSCRIPT_CHARS:
        print(f"[Summary] Transcript is long ({len(transcript_text)} chars). Using chunked summarization.")
        summary = _summarize_long_transcript(transcript, summary_type)
    else:
        summary = generate_summary(transcript=transcript, summary_type=summary_type)

    # Store in cache
    _summary_cache[cache_key] = summary

    return summary


def _summarize_long_transcript(transcript: list, summary_type: str) -> str:
    """
    Summarize a long transcript by processing it in chunks.

    Strategy (Map-Reduce):
    1. Split transcript into overlapping chunks
    2. Summarize each chunk individually
    3. Combine chunk summaries into a final summary

    This ensures we don't exceed the LLM's context window even
    for very long meetings (1+ hour).
    """
    print("[Summary] Using map-reduce chunked summarization...")

    # Step 1: Split into chunks
    chunks = _split_transcript_into_chunks(transcript, chunk_size=50)

    # Step 2: Summarize each chunk
    chunk_summaries = []
    for i, chunk in enumerate(chunks):
        print(f"[Summary] Summarizing chunk {i+1}/{len(chunks)}...")
        chunk_text = format_transcript_as_text(chunk)
        chunk_summary = call_llm(
            prompt=f"Summarize this portion of a meeting transcript in 3-4 sentences:\n\n{chunk_text}",
            system_prompt="You are a meeting analyst. Be concise and accurate.",
        )
        chunk_summaries.append(chunk_summary)

    # Step 3: Combine chunk summaries into final summary
    combined_summaries = "\n\n".join(
        f"Segment {i+1}:\n{s}" for i, s in enumerate(chunk_summaries)
    )

    type_instructions = {
        "short": "Write a SHORT 2-3 sentence summary covering the main points:",
        "long": "Write a comprehensive DETAILED summary covering all main topics and outcomes:",
        "technical": "Write a TECHNICAL summary focusing on technical decisions, architecture choices, and engineering tasks:",
    }.get(summary_type, "Write a clear summary:")

    final_prompt = f"""Based on these summarized segments from a meeting:

{combined_summaries}

{type_instructions}"""

    return call_llm(
        prompt=final_prompt,
        system_prompt="You are creating a final meeting summary. Be clear, professional, and accurate.",
    )


def _split_transcript_into_chunks(transcript: list, chunk_size: int = 50) -> list:
    """
    Split a transcript list into overlapping chunks.

    Args:
        transcript : Full transcript segment list
        chunk_size : Number of segments per chunk

    Returns:
        List of transcript chunks (each chunk is a list of segments)
    """
    if len(transcript) <= chunk_size:
        return [transcript]

    chunks = []
    overlap = 5  # include last 5 segments of previous chunk for context

    for i in range(0, len(transcript), chunk_size - overlap):
        chunk = transcript[i : i + chunk_size]
        if chunk:
            chunks.append(chunk)

    return chunks


def format_summary_as_markdown(summary: str, summary_type: str) -> str:
    """
    Add markdown formatting to a summary string.

    Args:
        summary      : Plain text summary
        summary_type : Summary type for labeling

    Returns:
        Markdown-formatted summary
    """
    type_labels = {
        "short": "📋 Quick Summary",
        "long": "📄 Detailed Summary",
        "technical": "⚙️ Technical Summary",
    }
    label = type_labels.get(summary_type, "Summary")

    return f"## {label}\n\n{summary}"


def format_summary_as_html(summary: str, summary_type: str) -> str:
    """
    Convert a summary to basic HTML for export.

    Args:
        summary      : Plain text summary
        summary_type : Summary type for styling

    Returns:
        HTML string
    """
    # Convert newlines to paragraphs
    paragraphs = summary.strip().split("\n\n")
    html_paragraphs = "".join(f"<p>{p.strip()}</p>" for p in paragraphs if p.strip())

    type_labels = {
        "short": "Quick Summary",
        "long": "Detailed Summary",
        "technical": "Technical Summary",
    }
    label = type_labels.get(summary_type, "Summary")

    return f"""<div class="meeting-summary">
  <h3>{label}</h3>
  {html_paragraphs}
</div>"""


def clear_summary_cache(meeting_id: Optional[str] = None):
    """
    Clear cached summaries.

    Args:
        meeting_id : If provided, clear only summaries for this meeting.
                     If None, clear all cached summaries.
    """
    global _summary_cache

    if meeting_id is None:
        _summary_cache = {}
        print("[Summary] Cleared all cached summaries")
    else:
        keys_to_delete = [k for k in _summary_cache if k.startswith(meeting_id)]
        for key in keys_to_delete:
            del _summary_cache[key]
        print(f"[Summary] Cleared {len(keys_to_delete)} cached summaries for {meeting_id}")


def get_all_summary_types(meeting_id: str, transcript: list) -> dict:
    """
    Generate all three summary types at once.

    Useful for pre-generating summaries in the background
    so users don't wait when switching summary types.

    Returns:
        {
            "short": "...",
            "long": "...",
            "technical": "..."
        }
    """
    print(f"[Summary] Pre-generating all summary types for {meeting_id}...")

    return {
        summary_type: get_or_generate_summary(
            meeting_id=meeting_id,
            transcript=transcript,
            summary_type=summary_type,
        )
        for summary_type in ["short", "long", "technical"]
    }
