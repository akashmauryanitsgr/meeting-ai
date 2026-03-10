# 🎙 AI Meeting Intelligence Platform

> Transform raw meeting audio into structured intelligence — automatically.
> Built with **Whisper · Llama-3 · pyannote · BGE · Chroma**

![Color Scheme](https://img.shields.io/badge/style-rose%20%2B%20violet%20%2B%20navy-E8284A?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=for-the-badge&logo=fastapi)
![Next.js](https://img.shields.io/badge/Next.js-14-black?style=for-the-badge&logo=next.js)

---

## 🚀 What It Does

Upload a meeting recording and get back:

| Output | Model Used |
|--------|------------|
| Full transcript | Whisper large-v3 |
| Speaker labels | pyannote 3.0 |
| Short / Long / Technical summary | Llama-3 (Ollama) |
| Action items with assignees | Llama-3 |
| Key decisions | Llama-3 |
| Topic timeline | Llama-3 |
| Meeting minutes document | Llama-3 |
| Semantic search / RAG chat | BGE-small + Chroma |

---

## 🏗 System Architecture

```
Meeting Audio
     ↓
Whisper large-v3  ──────────────────────── Speech-to-Text
     ↓
pyannote 3.0  ──────────────────────────── Speaker Diarization (optional)
     ↓
Transcript Storage  ────────────────────── JSON + Chroma
     ↓
Llama-3 Analysis Layer
  ├─ generate_summary()     ← Short / Long / Technical
  ├─ extract_tasks()        ← Action items with assignees
  ├─ extract_decisions()    ← Key decisions
  ├─ detect_topics()        ← Timeline with timestamps
  └─ generate_meeting_minutes()
     ↓
BGE-small-en-v1.5  ─────────────────────── Embeddings
     ↓
Chroma Vector DB  ──────────────────────── Storage + Search
     ↓
RAG Chat  ──────────────────────────────── Q&A over meetings
     ↓
Next.js Frontend Dashboard
```

---

## 📁 Project Structure

```
meeting-ai/
├── backend/
│   ├── main.py                # FastAPI app + all API routes
│   ├── transcription.py       # Whisper speech-to-text
│   ├── speaker_detection.py   # pyannote diarization + speaker renaming
│   ├── llm_analysis.py        # Llama-3 via Ollama: summary, tasks, decisions
│   ├── summary_generator.py   # Summary caching + chunked long transcripts
│   ├── meeting_minutes.py     # Formal meeting minutes generator
│   ├── embeddings.py          # BGE text + voice embeddings
│   ├── vector_store.py        # Chroma DB: store, search, retrieve
│   ├── rag_chat.py            # RAG pipeline: embed → search → answer
│   ├── voice_profiles.py      # Speaker voice profile management
│   ├── utils.py               # File handling, data persistence, validation
│   ├── requirements.txt       # Python dependencies
│   └── .env.example           # Environment variable template
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx         # Root layout with sidebar
│   │   │   ├── globals.css        # Global styles + design system
│   │   │   ├── page.tsx           # Landing / home page
│   │   │   ├── dashboard/page.tsx # Upload + analysis results
│   │   │   ├── insights/page.tsx  # Analytics dashboard
│   │   │   ├── chat/page.tsx      # RAG meeting chat
│   │   │   ├── history/page.tsx   # Meeting history list
│   │   │   ├── minutes/page.tsx   # Meeting minutes viewer
│   │   │   └── voices/page.tsx    # Voice profiles manager
│   │   ├── components/
│   │   │   └── Sidebar.tsx        # Navigation sidebar
│   │   └── lib/
│   │       └── api.ts             # Typed API client (axios)
│   ├── package.json
│   └── tailwind.config.js
│
└── README.md
```

---

## ⚡ Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- [Ollama](https://ollama.ai) for local Llama-3

---

### 1. Clone the repo

```bash
git clone https://github.com/yourusername/meeting-ai.git
cd meeting-ai
```

---

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and edit environment variables
cp .env.example .env
```

Edit `.env`:
```env
WHISPER_MODEL=large-v3          # or "base" for faster processing
HUGGINGFACE_TOKEN=your_token    # for pyannote diarization
OLLAMA_MODEL=llama3             # must match what you pull
```

---

### 3. Set Up Ollama (Local LLM)

```bash
# Install Ollama: https://ollama.ai

# Pull Llama-3
ollama pull llama3

# Start Ollama server (leave running)
ollama serve
```

---

### 4. Set Up pyannote (Optional — Speaker Detection)

```bash
# 1. Get a free HuggingFace account: https://huggingface.co
# 2. Go to: https://huggingface.co/pyannote/speaker-diarization-3.0
# 3. Accept the user agreement
# 4. Get your token from: https://huggingface.co/settings/tokens
# 5. Add to .env: HUGGINGFACE_TOKEN=your_token
```

---

### 5. Start the Backend

```bash
cd backend
uvicorn main:app --reload --port 8000
```

API docs available at: `http://localhost:8000/docs`

---

### 6. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open: `http://localhost:3000`

---

## 🎛 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/meetings/upload` | Upload audio + run full pipeline |
| `POST` | `/api/meetings/summary` | Get summary (short/long/technical) |
| `GET`  | `/api/meetings` | List all meetings |
| `GET`  | `/api/meetings/{id}` | Get single meeting |
| `POST` | `/api/meetings/rename-speaker` | Rename Speaker_1 → Akash |
| `POST` | `/api/chat` | RAG chat question |
| `GET`  | `/api/meetings/{id}/analytics` | Speaking time stats |
| `POST` | `/api/voice-profiles/upload` | Create voice profile |
| `GET`  | `/api/voice-profiles` | List voice profiles |
| `DELETE` | `/api/voice-profiles/{id}` | Delete voice profile |

---

## 🎨 Design System

Color palette:
```
Rose Red    #E8284A    ← Primary accent
Hot Pink    #FF3C7E    ← Highlights
Dusty Pink  #F472A0    ← Text accents
Violet      #8B3CF7    ← Secondary accent
Deep Violet #6D28D9    ← Dark violet
Navy        #1A1F6E    ← Card backgrounds
Deep Navy   #0D1147    ← Deeper backgrounds
Darkest     #080B2A    ← App background
Elec. Blue  #3B82F6    ← Info accents
```

---

## 🔧 Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `WHISPER_MODEL` | `large-v3` | Whisper model size |
| `HUGGINGFACE_TOKEN` | — | Required for pyannote |
| `OLLAMA_MODEL` | `llama3` | Local LLM model |
| `USE_OPENAI` | `false` | Switch to OpenAI API |
| `OPENAI_API_KEY` | — | OpenAI key (if USE_OPENAI=true) |
| `BGE_MODEL` | `BAAI/bge-small-en-v1.5` | Embedding model |
| `CHROMA_DB_PATH` | `./chroma_db` | Vector DB storage path |
| `VOICE_MATCH_THRESHOLD` | `0.82` | Speaker recognition sensitivity |

---

## 🧠 AI Model Details

### Whisper (Speech Recognition)
- Model: `openai/whisper-large-v3`
- Best accuracy on technical vocabulary
- Supports 100+ languages
- Word-level timestamps

### pyannote (Speaker Diarization)
- Model: `pyannote/speaker-diarization-3.0`
- Segments audio by speaker
- Supports overlapping speech
- Optional HuggingFace token required

### Llama-3 (Meeting Analysis)
- Accessed via Ollama (local, free)
- Used for: summary, task extraction, decision detection, topic detection
- Temperature: 0.3 (focused, accurate responses)

### BGE-small-en (Embeddings)
- Model: `BAAI/bge-small-en-v1.5`
- 384-dimensional vectors
- Optimized for English retrieval tasks
- Used for: transcript chunks + RAG search queries

### Chroma (Vector Database)
- Persistent local storage
- Collections: `meeting_transcripts`, `voice_profiles`
- Cosine similarity search

---

## 📄 License

MIT License — free for personal and commercial use.

---

*Built with ❤️ as a portfolio project demonstrating modern AI engineering: LLMs, speech recognition, speaker diarization, RAG pipelines, and vector databases.*
