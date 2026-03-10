/**
 * api.ts
 * ======
 * API client for communicating with the FastAPI backend.
 *
 * BACKGROUND JOBS:
 *   uploadMeeting()  -> job_id milega (turant, 0.1s)
 *   pollJob()        -> har 2.5s mein status check karo
 *   waitForJob()     -> automatically poll karta hai aur done pe resolve karta hai
 */

import axios from "axios";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000, // 30s — sirf file transfer ke liye, processing nahi
});

// ── Types ──────────────────────────────────────────────────────────────────

export interface TranscriptSegment {
  speaker: string;
  start: number;
  end: number;
  duration: number;
  text: string;
}

export interface Task {
  task: string;
  assignee: string;
  due_date: string;
  priority: "high" | "medium" | "low";
}

export interface Topic {
  name: string;
  start_time: string;
  duration_minutes: number;
  summary: string;
}

export interface Meeting {
  meeting_id: string;
  title: string;
  transcript: TranscriptSegment[];
  summary: string;
  tasks: Task[];
  decisions: string[];
  topics: Topic[];
  minutes: { markdown: string; html: string; plain_text: string };
  duration: number;
  speaker_count: number;
  created_at?: string;
}

export interface MeetingListItem {
  meeting_id: string;
  title: string;
  summary: string;
  created_at: string;
  task_count: number;
  decision_count: number;
  speaker_count: number;
  duration: number;
}

export interface JobStatus {
  status: "queued" | "processing" | "done" | "error";
  step: string;
  step_index: number;
  progress: number;       // 0-100
  meeting_id: string | null;
  meeting_title: string;
  filename: string;
  error: string | null;
  created_at: string;
}

export interface UploadResponse {
  job_id: string;
  status: string;
  message: string;
  filename: string;
}

export interface ChatResponse {
  question: string;
  answer: string;
}

export interface VoiceProfile {
  profile_id: string;
  speaker_name: string;
  sample_file: string;
  created_at: string;
  meeting_count: number;
}

export interface Analytics {
  meeting_id: string;
  speaker_stats: Array<{ name: string; seconds: number; percentage: number }>;
  most_active_speaker: string;
  topic_count: number;
  task_count: number;
  decision_count: number;
}


// ── Upload — Turant job_id milega ──────────────────────────────────────────

/**
 * Audio file upload karo.
 * TURANT return hota hai — processing background mein hoti hai.
 * Returned job_id se pollJob() ya waitForJob() use karo.
 */
export async function uploadMeeting(
  audioFile: File,
  title: string = "Untitled Meeting",
  enableDiarization: boolean = true,
  diarizationMode: string = "basic",
  onUploadProgress?: (percent: number) => void
): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("audio_file", audioFile);
  formData.append("meeting_title", title);
  formData.append("enable_diarization", String(enableDiarization));
  formData.append("diarization_mode", diarizationMode);

  const response = await api.post<UploadResponse>(
    "/api/meetings/upload",
    formData,
    {
      headers: { "Content-Type": "multipart/form-data" },
      timeout: 60000, // 1 min for file transfer only
      onUploadProgress: (e) => {
        if (e.total && onUploadProgress) {
          onUploadProgress(Math.round((e.loaded * 100) / e.total));
        }
      },
    }
  );

  return response.data;
}


// ── Job Polling ────────────────────────────────────────────────────────────

/**
 * Ek baar job status check karo.
 */
export async function pollJob(jobId: string): Promise<JobStatus> {
  const response = await api.get<JobStatus>(`/api/jobs/${jobId}`);
  return response.data;
}

/**
 * Automatically poll karta rahe jab tak done/error na ho.
 *
 * @param jobId        - Job ID from uploadMeeting()
 * @param onUpdate     - Har status update pe yeh callback chalega
 * @param intervalMs   - Kitni baar check karo (default: 2500ms)
 * @returns            - Final JobStatus (done ya error)
 *
 * Usage:
 *   const job = await uploadMeeting(file, title)
 *   const result = await waitForJob(job.job_id, (status) => {
 *     setProgress(status.progress)
 *     setStep(status.step)
 *   })
 *   if (result.status === "done") {
 *     const meeting = await getMeeting(result.meeting_id!)
 *   }
 */
export function waitForJob(
  jobId: string,
  onUpdate?: (status: JobStatus) => void,
  intervalMs: number = 2500
): Promise<JobStatus> {
  return new Promise((resolve, reject) => {
    const poll = setInterval(async () => {
      try {
        const status = await pollJob(jobId);

        // Callback ko status do
        onUpdate?.(status);

        // Done ya error pe resolve/reject
        if (status.status === "done") {
          clearInterval(poll);
          resolve(status);
        } else if (status.status === "error") {
          clearInterval(poll);
          reject(new Error(status.error || "Processing failed"));
        }
      } catch (err) {
        clearInterval(poll);
        reject(err);
      }
    }, intervalMs);
  });
}


// ── Summary ────────────────────────────────────────────────────────────────

export async function getMeetingSummary(
  meetingId: string,
  summaryType: "short" | "long" | "technical"
): Promise<string> {
  const response = await api.post("/api/meetings/summary", {
    meeting_id: meetingId,
    summary_type: summaryType,
  });
  return response.data.summary;
}


// ── Meetings ───────────────────────────────────────────────────────────────

export async function getMeetings(): Promise<MeetingListItem[]> {
  const response = await api.get("/api/meetings");
  return response.data.meetings;
}

export async function getMeeting(meetingId: string): Promise<Meeting> {
  const response = await api.get<Meeting>(`/api/meetings/${meetingId}`);
  return response.data;
}

export async function renameSpeaker(
  meetingId: string,
  oldName: string,
  newName: string
): Promise<void> {
  await api.post("/api/meetings/rename-speaker", {
    meeting_id: meetingId,
    old_name: oldName,
    new_name: newName,
  });
}


// ── Chat ───────────────────────────────────────────────────────────────────

export async function chatWithMeeting(
  question: string,
  meetingId: string | null = null
): Promise<ChatResponse> {
  const response = await api.post<ChatResponse>("/api/chat", {
    question,
    meeting_id: meetingId,
  });
  return response.data;
}


// ── Analytics ──────────────────────────────────────────────────────────────

export async function getMeetingAnalytics(meetingId: string): Promise<Analytics> {
  const response = await api.get<Analytics>(`/api/meetings/${meetingId}/analytics`);
  return response.data;
}


// ── Voice Profiles ─────────────────────────────────────────────────────────

export async function uploadVoiceProfile(
  audioFile: File,
  speakerName: string
): Promise<VoiceProfile> {
  const formData = new FormData();
  formData.append("audio_sample", audioFile);
  formData.append("speaker_name", speakerName);
  const response = await api.post<{ profile: VoiceProfile }>(
    "/api/voice-profiles/upload",
    formData,
    { headers: { "Content-Type": "multipart/form-data" } }
  );
  return response.data.profile;
}

export async function getVoiceProfiles(): Promise<VoiceProfile[]> {
  const response = await api.get("/api/voice-profiles");
  return response.data.profiles;
}

export async function deleteVoiceProfile(profileId: string): Promise<void> {
  await api.delete(`/api/voice-profiles/${profileId}`);
}