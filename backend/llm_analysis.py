"""
llm_analysis.py
===============
Meeting analysis using Google Gemini API (default) or OpenAI API (optional).

This module handles all LLM-powered analysis of meeting transcripts:
  - Summary generation (short / long / technical)
  - Action item / task extraction
  - Decision detection
  - Topic detection with timestamps

DEFAULT BACKEND → Google Gemini 1.5 Flash
  - Free tier: 15 requests/min, 1 million tokens/day — plenty for meetings
  - No local model download needed
  - Fast API response (~1-3 seconds)
  - Get free API key: https://aistudio.google.com/app/apikey

ALTERNATIVE BACKEND → OpenAI GPT-4o Mini
  - Set USE_OPENAI=true in .env
  - Requires a paid OpenAI account

Setup (Gemini — default):
    1. Go to: https://aistudio.google.com/app/apikey
    2. Click "Create API Key" (free, no credit card needed)
    3. Copy key to .env: GEMINI_API_KEY=your_key_here
    4. That's it! No downloads, no local server.

Setup (OpenAI — optional alternative):
    USE_OPENAI=true
    OPENAI_API_KEY=your_key_here
    OPENAI_MODEL=gpt-4o-mini
"""

import os
import json
import requests
from typing import Optional
from transcription import format_transcript_as_text


# ── LLM Configuration ──────────────────────────────────────────────────────

# --- Gemini (default) ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# gemini-1.5-flash  → free tier, fast, good quality  ✅ recommended
# gemini-1.5-pro    → better quality, lower free quota
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
GEMINI_API_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/"
    f"{GEMINI_MODEL}:generateContent"
)

# --- OpenAI (optional alternative) ---
USE_OPENAI = os.getenv("USE_OPENAI", "false").lower() == "true"
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


# ── Core LLM Call ──────────────────────────────────────────────────────────

def call_llm(prompt: str, system_prompt: str = "") -> str:
    """
    Send a prompt to the LLM and return the response text.

    Default backend  → Google Gemini 1.5 Flash (free API, no download)
    Alternative      → OpenAI GPT-4o Mini (set USE_OPENAI=true in .env)

    Args:
        prompt        : The user message / question
        system_prompt : Instructions that shape the LLM's behavior

    Returns:
        The LLM's text response as a string.
    """
    if USE_OPENAI:
        return _call_openai(prompt, system_prompt)
    else:
        return _call_gemini(prompt, system_prompt)


# ── Gemini Backend ─────────────────────────────────────────────────────────

def _call_gemini(prompt: str, system_prompt: str = "") -> str:
    """
    Call Google Gemini API.

    Uses the REST API directly (no extra SDK needed, just 'requests').
    Gemini 1.5 Flash is free up to 15 req/min and 1M tokens/day.

    Docs: https://ai.google.dev/gemini-api/docs/text-generation
    """
    if not GEMINI_API_KEY:
        print("[LLM][Gemini] ERROR: GEMINI_API_KEY not set in .env")
        print("[LLM][Gemini] Get a free key at: https://aistudio.google.com/app/apikey")
        return _get_fallback_response(prompt)

    # Gemini combines system + user prompt into a single "parts" array
    # because its API doesn't have a separate system role in REST v1beta
    full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt

    payload = {
        "contents": [
            {
                "parts": [{"text": full_prompt}],
                "role": "user",
            }
        ],
        "generationConfig": {
            "temperature": 0.3,        # lower = more focused, accurate responses
            "maxOutputTokens": 2048,   # max tokens in the response
            "topP": 0.9,
        },
    }

    try:
        response = requests.post(
            url=f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=60,  # 60 second timeout
        )
        response.raise_for_status()

        data = response.json()

        # Extract text from Gemini response structure:
        # data["candidates"][0]["content"]["parts"][0]["text"]
        text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
            .strip()
        )

        if not text:
            print("[LLM][Gemini] WARNING: Empty response received")
            return _get_fallback_response(prompt)

        return text

    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response else "unknown"
        if status == 400:
            print("[LLM][Gemini] ERROR 400: Bad request — check your prompt format")
        elif status == 403:
            print("[LLM][Gemini] ERROR 403: Invalid API key — check GEMINI_API_KEY in .env")
        elif status == 429:
            print("[LLM][Gemini] ERROR 429: Rate limit hit — free tier is 15 req/min")
        else:
            print(f"[LLM][Gemini] HTTP ERROR {status}: {e}")
        return _get_fallback_response(prompt)

    except requests.exceptions.Timeout:
        print("[LLM][Gemini] ERROR: Request timed out after 60s")
        return _get_fallback_response(prompt)

    except requests.exceptions.ConnectionError:
        print("[LLM][Gemini] ERROR: No internet connection or DNS failure")
        return _get_fallback_response(prompt)

    except Exception as e:
        print(f"[LLM][Gemini] Unexpected error: {e}")
        return _get_fallback_response(prompt)


# ── OpenAI Backend (optional) ──────────────────────────────────────────────

def _call_openai(prompt: str, system_prompt: str = "") -> str:
    """
    Call OpenAI API (GPT-4o Mini or any OpenAI model).

    Enable this by setting USE_OPENAI=true in your .env file.
    """
    try:
        import openai
        client = openai.OpenAI(api_key=OPENAI_API_KEY)

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.3,
            max_tokens=2000,
        )
        return response.choices[0].message.content.strip()

    except ImportError:
        print("[LLM][OpenAI] ERROR: openai package not installed. Run: pip install openai")
        return _get_fallback_response(prompt)
    except Exception as e:
        print(f"[LLM][OpenAI] ERROR: {e}")
        return _get_fallback_response(prompt)


# ── Fallback Response ──────────────────────────────────────────────────────

def _get_fallback_response(prompt: str) -> str:
    """
    Return a safe placeholder when the LLM API is unavailable.

    Returns empty JSON arrays for structured outputs so the rest
    of the pipeline doesn't crash.
    """
    prompt_lower = prompt.lower()
    if "summar" in prompt_lower:
        return (
            "Meeting summary unavailable — Gemini API key not set or request failed. "
            "Add GEMINI_API_KEY to your .env file. "
            "Get a free key at: https://aistudio.google.com/app/apikey"
        )
    if "task" in prompt_lower or "action" in prompt_lower:
        return "[]"
    if "decision" in prompt_lower:
        return "[]"
    if "topic" in prompt_lower:
        return "[]"
    return (
        "LLM unavailable. Set GEMINI_API_KEY in your .env file. "
        "Free key: https://aistudio.google.com/app/apikey"
    )


# ── Summary Generation ─────────────────────────────────────────────────────

def generate_summary(transcript: list, summary_type: str = "short") -> str:
    """
    Generate a meeting summary using Google Gemini.

    Three summary types with different prompts:

    'short'     → 2-3 sentence quick overview
    'long'      → Full detailed summary of everything discussed
    'technical' → Structured summary of technical decisions and engineering tasks

    Args:
        transcript   : List of transcript segments
        summary_type : "short", "long", or "technical"

    Returns:
        Summary as a string.
    """
    # Convert transcript list to readable text for the LLM
    transcript_text = format_transcript_as_text(transcript)

    # Choose prompt based on summary type
    if summary_type == "short":
        prompt = f"""Here is a meeting transcript:

{transcript_text}

Write a SHORT summary of this meeting in 2-3 sentences. Cover the main purpose, key outcome, and any critical decisions. Be concise and direct."""

    elif summary_type == "long":
        prompt = f"""Here is a meeting transcript:

{transcript_text}

Write a DETAILED summary of this meeting. Include:
- Main topics discussed and what was said about each
- Key points raised by different speakers
- Outcomes, agreements, and open questions
- Overall tone and productivity of the meeting

Write in clear paragraphs. Be thorough but avoid unnecessary repetition."""

    elif summary_type == "technical":
        prompt = f"""Here is a meeting transcript:

{transcript_text}

Write a TECHNICAL summary structured as follows:

**Architecture & Technology Decisions:**
[List technical choices made]

**Engineering Tasks Identified:**
[List technical action items]

**Technical Topics Covered:**
[List main technical subjects discussed]

**Open Technical Questions:**
[List unresolved technical questions]

Focus only on technical, engineering, and architectural content."""

    else:
        prompt = f"Summarize this meeting transcript:\n\n{transcript_text}"

    system_prompt = (
        "You are an expert meeting analyst. You extract clear, accurate information "
        "from meeting transcripts. Be precise, professional, and concise."
    )

    print(f"[LLM][Gemini] Generating {summary_type} summary...")
    return call_llm(prompt, system_prompt)


# ── Task Extraction ────────────────────────────────────────────────────────

def extract_tasks(transcript: list) -> list:
    """
    Extract action items / tasks from the meeting transcript.

    Looks for:
    - Direct assignments ("Akash, can you handle...")
    - Volunteered tasks ("I'll take care of...")
    - Implicit action items ("We need to...")

    Args:
        transcript: List of transcript segments

    Returns:
        List of task dicts:
        [
            {
                "task": "Draft the technical specification",
                "assignee": "Akash",
                "due_date": "next Friday",
                "priority": "high"
            },
            ...
        ]
    """
    transcript_text = format_transcript_as_text(transcript)

    prompt = f"""Here is a meeting transcript:

{transcript_text}

Extract all action items and tasks from this meeting. For each task, identify:
- What needs to be done
- Who is responsible (if mentioned)
- When it's due (if mentioned)
- Priority level: high, medium, or low

Return ONLY a JSON array with this exact format (no other text):
[
  {{
    "task": "Task description here",
    "assignee": "Person name or 'Unassigned'",
    "due_date": "Due date or 'Not specified'",
    "priority": "high|medium|low"
  }}
]

If there are no action items, return an empty array: []"""

    system_prompt = (
        "You are a precise meeting analyst. Extract tasks accurately. "
        "Return ONLY valid JSON. No explanation text."
    )

    print("[LLM][Gemini] Extracting tasks...")
    response = call_llm(prompt, system_prompt)

    # Parse the JSON response safely
    tasks = _parse_json_response(response, default=[])
    print(f"[LLM] Found {len(tasks)} tasks")
    return tasks


# ── Decision Detection ─────────────────────────────────────────────────────

def extract_decisions(transcript: list) -> list:
    """
    Detect key decisions made during the meeting.

    Looks for:
    - Explicit agreements ("We've decided to...")
    - Consensus reached ("Everyone agrees that...")
    - Approvals ("That's approved", "Let's go with...")

    Args:
        transcript: List of transcript segments

    Returns:
        List of decision strings:
        ["Adopt Llama-3 as primary LLM", "Use Chroma as vector DB", ...]
    """
    transcript_text = format_transcript_as_text(transcript)

    prompt = f"""Here is a meeting transcript:

{transcript_text}

Extract all KEY DECISIONS made in this meeting. A decision is a clear agreement, choice, or resolution reached by the participants.

Return ONLY a JSON array of decision strings (no other text):
[
  "Decision description here",
  "Another decision here"
]

Each decision should be a clear, concise statement.
If there are no clear decisions, return: []"""

    system_prompt = (
        "You are a meeting analyst specializing in identifying decisions. "
        "Return ONLY valid JSON array. No explanation."
    )

    print("[LLM][Gemini] Extracting decisions...")
    response = call_llm(prompt, system_prompt)

    decisions = _parse_json_response(response, default=[])
    print(f"[LLM] Found {len(decisions)} decisions")
    return decisions


# ── Topic Detection ────────────────────────────────────────────────────────

def detect_topics(transcript: list) -> list:
    """
    Identify the main discussion topics and when they occurred.

    Args:
        transcript: List of transcript segments

    Returns:
        List of topic dicts with timestamps:
        [
            {
                "name": "Authentication System",
                "start_time": "00:04",
                "duration_minutes": 12,
                "summary": "Discussion of OAuth vs JWT implementation"
            },
            ...
        ]
    """
    transcript_text = format_transcript_as_text(transcript)

    prompt = f"""Here is a meeting transcript:

{transcript_text}

Identify the main discussion TOPICS in this meeting. For each topic, note approximately when it started and how long it lasted.

Return ONLY a JSON array with this exact format (no other text):
[
  {{
    "name": "Topic name (3-5 words)",
    "start_time": "MM:SS",
    "duration_minutes": 10,
    "summary": "One sentence describing what was discussed"
  }}
]

Identify 3-7 topics maximum. If unclear, return: []"""

    system_prompt = (
        "You are a meeting analyst. Identify topics accurately with timestamps. "
        "Return ONLY valid JSON. No explanation."
    )

    print("[LLM][Gemini] Detecting topics...")
    response = call_llm(prompt, system_prompt)

    topics = _parse_json_response(response, default=[])
    print(f"[LLM] Found {len(topics)} topics")
    return topics


# ── Helper: Safe JSON Parsing ──────────────────────────────────────────────

def _parse_json_response(response: str, default=None):
    """
    Safely parse a JSON response from the LLM.

    LLMs sometimes add extra text around the JSON, so we try to
    extract just the JSON part before parsing.

    Args:
        response : Raw LLM response string
        default  : Value to return if parsing fails

    Returns:
        Parsed Python object or default value.
    """
    if default is None:
        default = []

    # Try direct parse first
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        pass

    # Try to extract JSON array from the response
    try:
        start = response.find("[")
        end = response.rfind("]") + 1
        if start != -1 and end > start:
            json_str = response[start:end]
            return json.loads(json_str)
    except json.JSONDecodeError:
        pass

    # Try to extract JSON object
    try:
        start = response.find("{")
        end = response.rfind("}") + 1
        if start != -1 and end > start:
            json_str = response[start:end]
            return json.loads(json_str)
    except json.JSONDecodeError:
        pass

    print(f"[LLM] Could not parse JSON response. Raw: {response[:200]}")
    return default