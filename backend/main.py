"""
AI Meeting Intelligence Platform - Backend API
==============================================
Main FastAPI application entry point.

BACKGROUND JOBS SYSTEM:
  - POST /api/meetings/upload  -> turant job_id return karta hai (0.1s)
  - Processing server pe background mein hoti hai
  - GET  /api/jobs/{job_id}    -> real-time status check karo
  - Browser band karo, tab change karo -> koi farak nahi padta

Run with:
    uvicorn main:app --reload --port 8000
"""

import os
import uuid
import asyncio
from datetime import datetime
from typing import Optional, Dict

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from transcription import transcribe_audio
from speaker_detection import detect_speakers, rename_speaker, create_voice_profile
from llm_analysis import generate_summary, extract_tasks, extract_decisions, detect_topics
from meeting_minutes import generate_meeting_minutes
from embeddings import embed_transcript
from vector_store import store_meeting, search_meetings, get_all_meetings
from rag_chat import answer_question
from voice_profiles import save_voice_profile, list_voice_profiles, delete_voice_profile, match_speaker_to_profile
from utils import save_upload_file, load_meeting_data, save_meeting_data


# ── App Setup ──────────────────────────────────────────────────────────────

app = FastAPI(
    title="AI Meeting Intelligence Platform",
    description="Analyze meetings using Whisper, Gemini, BGE embeddings, and Chroma vector DB",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── In-Memory Job Store ────────────────────────────────────────────────────
# Har job ka status yahan save hota hai.
# Production mein Redis se replace karo.

jobs: Dict[str, dict] = {}


def update_job(job_id: str, **kwargs):
    """Job ka status update karo."""
    if job_id in jobs:
        jobs[job_id].update(kwargs)
        step = kwargs.get("step", "")
        progress = kwargs.get("progress", "")
        if step:
            print(f"[Job {job_id[:8]}] {step} ({progress}%)")


# ── Background Pipeline ────────────────────────────────────────────────────

async def run_meeting_pipeline(
    job_id: str,
    audio_path: str,
    audio_filename: str,
    meeting_title: str,
    enable_diarization: bool,
    diarization_mode: str,
):
    """
    Poori AI pipeline background mein chalti hai.
    Browser se koi connection nahi - tab band karo, koi farak nahi.
    """
    try:
        # Step 1: Whisper
        update_job(job_id, status="processing", step="Transcribing with Whisper large-v3...", step_index=1, progress=10)
        transcript_result = await asyncio.to_thread(transcribe_audio, audio_path)

        # Step 2: Diarization
        if enable_diarization:
            update_job(job_id, step="Running speaker diarization (pyannote 3.0)...", step_index=2, progress=28)
            transcript_with_speakers = await asyncio.to_thread(
                detect_speakers,
                audio_path=audio_path,
                transcript=transcript_result["transcript"],
                mode=diarization_mode,
            )
        else:
            transcript_with_speakers = transcript_result["transcript"]
            update_job(job_id, step_index=2, progress=28)

        # Step 3a: Summary
        update_job(job_id, step="Generating AI summary with Gemini...", step_index=3, progress=42)
        summary = await asyncio.to_thread(generate_summary, transcript=transcript_with_speakers, summary_type="short")

        # Step 3b: Tasks
        update_job(job_id, step="Extracting action items...", step_index=3, progress=52)
        tasks = await asyncio.to_thread(extract_tasks, transcript=transcript_with_speakers)

        # Step 3c: Decisions
        update_job(job_id, step="Detecting decisions...", step_index=3, progress=60)
        decisions = await asyncio.to_thread(extract_decisions, transcript=transcript_with_speakers)

        # Step 3d: Topics
        update_job(job_id, step="Detecting topics with timestamps...", step_index=3, progress=68)
        topics = await asyncio.to_thread(detect_topics, transcript=transcript_with_speakers)

        # Step 3e: Minutes
        update_job(job_id, step="Generating meeting minutes...", step_index=3, progress=74)
        minutes = await asyncio.to_thread(
            generate_meeting_minutes,
            title=meeting_title,
            transcript=transcript_with_speakers,
            tasks=tasks,
            decisions=decisions,
            topics=topics,
            summary=summary,
        )

        # Step 4: BGE Embeddings
        update_job(job_id, step="Generating BGE embeddings...", step_index=4, progress=82)
        embeddings = await asyncio.to_thread(embed_transcript, transcript=transcript_with_speakers)

        # Step 5: Chroma
        update_job(job_id, step="Storing in Chroma vector DB...", step_index=5, progress=92)
        meeting_id = await asyncio.to_thread(
            store_meeting,
            title=meeting_title,
            transcript=transcript_with_speakers,
            embeddings=embeddings,
            tasks=tasks,
            decisions=decisions,
            topics=topics,
            summary=summary,
        )

        # Step 6: Save JSON
        meeting_data = {
            "meeting_id": meeting_id,
            "title": meeting_title,
            "audio_file": audio_filename,
            "transcript": transcript_with_speakers,
            "summary": summary,
            "tasks": tasks,
            "decisions": decisions,
            "topics": topics,
            "minutes": minutes,
            "duration": transcript_result.get("duration", 0),
            "speaker_count": transcript_result.get("speaker_count", 1),
            "created_at": datetime.now().isoformat(),
        }
        await asyncio.to_thread(save_meeting_data, meeting_id, meeting_data)

        # DONE
        update_job(job_id, status="done", step="Analysis complete!", step_index=6, progress=100, meeting_id=meeting_id, meeting_title=meeting_title)
        print(f"[Job {job_id[:8]}] Done! Meeting ID: {meeting_id}")

    except Exception as e:
        error_msg = str(e)
        print(f"[Job {job_id[:8]}] ERROR: {error_msg}")
        update_job(job_id, status="error", step="Processing failed", error=error_msg, progress=0)


# ── Models ─────────────────────────────────────────────────────────────────

class SummaryRequest(BaseModel):
    meeting_id: str
    summary_type: str

class ChatRequest(BaseModel):
    question: str
    meeting_id: Optional[str] = None

class RenameSpeakerRequest(BaseModel):
    meeting_id: str
    old_name: str
    new_name: str


# ── Health Check ───────────────────────────────────────────────────────────

@app.get("/")
def health_check():
    return {
        "status": "running",
        "message": "AI Meeting Intelligence Platform API",
        "version": "2.0.0",
        "active_jobs": len([j for j in jobs.values() if j["status"] == "processing"]),
    }


# ── Upload Endpoint — TURANT RETURN ───────────────────────────────────────

@app.post("/api/meetings/upload")
async def upload_meeting(
    background_tasks: BackgroundTasks,
    audio_file: UploadFile = File(...),
    meeting_title: str = Form(default="Untitled Meeting"),
    enable_diarization: bool = Form(default=True),
    diarization_mode: str = Form(default="basic"),
):
    """
    Audio file upload karo.
    YEH ENDPOINT TURANT RETURN KARTA HAI (0.1s).
    Processing background mein hoti hai server pe.
    Response mein job_id milega - GET /api/jobs/{job_id} se track karo.
    """
    audio_path = await save_upload_file(audio_file)
    job_id = str(uuid.uuid4())

    jobs[job_id] = {
        "status": "queued",
        "step": "Job queued, starting soon...",
        "step_index": 0,
        "progress": 2,
        "meeting_id": None,
        "meeting_title": meeting_title,
        "filename": audio_file.filename,
        "error": None,
        "created_at": datetime.now().isoformat(),
    }

    background_tasks.add_task(
        run_meeting_pipeline,
        job_id=job_id,
        audio_path=audio_path,
        audio_filename=audio_file.filename or "recording.webm",
        meeting_title=meeting_title,
        enable_diarization=enable_diarization,
        diarization_mode=diarization_mode,
    )

    print(f"[Upload] Job created: {job_id[:8]} | File: {audio_file.filename}")
    return {"job_id": job_id, "status": "queued", "message": "Processing shuru ho gayi background mein.", "filename": audio_file.filename}


# ── Job Status Endpoint ────────────────────────────────────────────────────

@app.get("/api/jobs/{job_id}")
async def get_job_status(job_id: str):
    """
    Job ka real-time status check karo.
    Frontend har 2-3 second mein yahan poll kare.

    status values:
        queued     - job line mein hai
        processing - kaam chal raha hai
        done       - complete, meeting_id available hai
        error      - kuch gadbad hua, error field dekho
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' nahi mila.")
    return jobs[job_id]


@app.get("/api/jobs")
async def list_jobs():
    """Saare jobs ki list — debug ke liye."""
    return {
        "total": len(jobs),
        "processing": len([j for j in jobs.values() if j["status"] == "processing"]),
        "done": len([j for j in jobs.values() if j["status"] == "done"]),
        "error": len([j for j in jobs.values() if j["status"] == "error"]),
        "jobs": jobs,
    }


# ── Summary ────────────────────────────────────────────────────────────────

@app.post("/api/meetings/summary")
async def get_summary(request: SummaryRequest):
    meeting = load_meeting_data(request.meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    summary = generate_summary(transcript=meeting["transcript"], summary_type=request.summary_type)
    return {"meeting_id": request.meeting_id, "summary_type": request.summary_type, "summary": summary}


# ── Meetings ───────────────────────────────────────────────────────────────

@app.get("/api/meetings")
async def list_meetings():
    return {"meetings": get_all_meetings()}

@app.get("/api/meetings/{meeting_id}")
async def get_meeting(meeting_id: str):
    meeting = load_meeting_data(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting

@app.post("/api/meetings/rename-speaker")
async def rename_speaker_endpoint(request: RenameSpeakerRequest):
    meeting = load_meeting_data(request.meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    updated_transcript = rename_speaker(transcript=meeting["transcript"], old_name=request.old_name, new_name=request.new_name)
    meeting["transcript"] = updated_transcript
    save_meeting_data(request.meeting_id, meeting)
    return {"success": True, "message": f"Renamed {request.old_name} -> {request.new_name}"}


# ── Chat ───────────────────────────────────────────────────────────────────

@app.post("/api/chat")
async def chat(request: ChatRequest):
    answer = answer_question(question=request.question, meeting_id=request.meeting_id)
    return {"question": request.question, "answer": answer}


# ── Voice Profiles ─────────────────────────────────────────────────────────

@app.post("/api/voice-profiles/upload")
async def upload_voice_profile(audio_sample: UploadFile = File(...), speaker_name: str = Form(...)):
    audio_path = await save_upload_file(audio_sample)
    profile = save_voice_profile(speaker_name=speaker_name, audio_path=audio_path)
    return {"success": True, "profile": profile}

@app.get("/api/voice-profiles")
async def get_voice_profiles():
    return {"profiles": list_voice_profiles()}

@app.delete("/api/voice-profiles/{profile_id}")
async def remove_voice_profile(profile_id: str):
    success = delete_voice_profile(profile_id)
    if not success:
        raise HTTPException(status_code=404, detail="Voice profile not found")
    return {"success": True}


# ── Analytics ──────────────────────────────────────────────────────────────

@app.get("/api/meetings/{meeting_id}/analytics")
async def get_meeting_analytics(meeting_id: str):
    meeting = load_meeting_data(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    transcript = meeting.get("transcript", [])
    speaker_times = {}
    for segment in transcript:
        name = segment.get("speaker", "Unknown")
        duration = segment.get("duration", 5)
        speaker_times[name] = speaker_times.get(name, 0) + duration
    total_time = sum(speaker_times.values()) or 1
    speaker_stats = [
        {"name": n, "seconds": s, "percentage": round((s / total_time) * 100, 1)}
        for n, s in sorted(speaker_times.items(), key=lambda x: -x[1])
    ]
    return {
        "meeting_id": meeting_id,
        "speaker_stats": speaker_stats,
        "most_active_speaker": speaker_stats[0]["name"] if speaker_stats else None,
        "topic_count": len(meeting.get("topics", [])),
        "task_count": len(meeting.get("tasks", [])),
        "decision_count": len(meeting.get("decisions", [])),
    }


# ── Run ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)