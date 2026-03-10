"""
rag_chat.py
===========
RAG (Retrieval-Augmented Generation) chat system.

RAG = Retrieval-Augmented Generation

How it works:
    1. User asks a question: "What was decided about the backend?"
    2. We embed the question using BGE: question → vector
    3. We search Chroma for the most similar transcript chunks
    4. We pass the question + relevant chunks to Llama-3
    5. Llama-3 generates an answer grounded in the actual meeting content

This is much better than asking Llama-3 directly because:
    - Llama-3 doesn't know your meetings (private data)
    - RAG grounds answers in actual transcript content
    - We can cite specific meeting moments in answers
    - Works across ALL your past meetings simultaneously

The pipeline is:
    Question
    → BGE Embedding
    → Chroma Similarity Search
    → Relevant Chunks
    → Llama-3 Prompt with Context
    → Grounded Answer
"""

from typing import Optional
from embeddings import embed_query
from vector_store import search_meetings
from llm_analysis import call_llm


def answer_question(question: str, meeting_id: Optional[str] = None) -> str:
    """
    Answer a question about meetings using RAG.

    Main entry point for the chat feature.

    Args:
        question   : User's natural language question
        meeting_id : If set, restrict search to this meeting only.
                     If None, search across all stored meetings.

    Returns:
        Answer string from Llama-3, grounded in meeting transcripts.

    Example:
        answer_question("What tasks were assigned to Akash?")
        → "Based on the Q4 Planning meeting, Akash was assigned to:
           1. Draft the technical spec for Auth v2 (due March 14)
           2. ..."
    """
    print(f"[RAG] Question: {question}")

    # Step 1: Embed the question for similarity search
    query_embedding = embed_query(question)

    # Step 2: Search Chroma for relevant transcript chunks
    relevant_chunks = search_meetings(
        query_embedding=query_embedding,
        meeting_id=meeting_id,
        n_results=6,  # retrieve top 6 most relevant chunks
    )

    if not relevant_chunks:
        return (
            "I couldn't find any relevant information in the meeting transcripts. "
            "Make sure you've uploaded and processed at least one meeting first."
        )

    print(f"[RAG] Found {len(relevant_chunks)} relevant chunks")

    # Step 3: Build context string from retrieved chunks
    context = _build_context_string(relevant_chunks)

    # Step 4: Create the RAG prompt for Llama-3
    prompt = _build_rag_prompt(question=question, context=context)

    # Step 5: Get grounded answer from Llama-3
    answer = call_llm(
        prompt=prompt,
        system_prompt=_get_system_prompt(),
    )

    print(f"[RAG] Answer generated ({len(answer)} chars)")
    return answer


def search_transcript(query: str, meeting_id: Optional[str] = None, n_results: int = 5) -> list:
    """
    Search meeting transcripts for relevant content without generating an answer.

    Useful for:
    - Showing the user which transcript parts match their search
    - Debugging the RAG pipeline
    - Building custom answer interfaces

    Args:
        query      : Search query text
        meeting_id : Optional meeting to restrict search to
        n_results  : Number of results to return

    Returns:
        List of relevant transcript chunks with similarity scores.
    """
    query_embedding = embed_query(query)
    return search_meetings(
        query_embedding=query_embedding,
        meeting_id=meeting_id,
        n_results=n_results,
    )


def get_meeting_context(meeting_id: str, topic: str) -> str:
    """
    Get all transcript context about a specific topic from one meeting.

    Useful for deep-dive analysis of a particular discussion.

    Args:
        meeting_id : Which meeting to search
        topic      : The topic to find context about

    Returns:
        Concatenated transcript sections about the topic.
    """
    query_embedding = embed_query(topic)
    chunks = search_meetings(
        query_embedding=query_embedding,
        meeting_id=meeting_id,
        n_results=10,
    )

    if not chunks:
        return f"No transcript content found about '{topic}'"

    context_parts = [chunk["text"] for chunk in chunks]
    return "\n\n".join(context_parts)


# ── Prompt Building ────────────────────────────────────────────────────────

def _build_context_string(chunks: list) -> str:
    """
    Format retrieved transcript chunks into a context string for the LLM.

    Each chunk includes its meeting title and timestamp so the LLM
    can cite specific meeting moments in its answer.

    Args:
        chunks: List of retrieved chunks from Chroma search

    Returns:
        Formatted context string with source attribution.
    """
    context_parts = []

    for i, chunk in enumerate(chunks, 1):
        meeting_title = chunk.get("meeting_title", "Unknown Meeting")
        start_time = chunk.get("start_time", 0)

        # Format timestamp as MM:SS
        minutes = int(start_time) // 60
        seconds = int(start_time) % 60
        timestamp = f"{minutes:02d}:{seconds:02d}"

        # Format this chunk with source info
        context_parts.append(
            f"[Source {i}: {meeting_title}, timestamp {timestamp}]\n{chunk['text']}"
        )

    return "\n\n---\n\n".join(context_parts)


def _build_rag_prompt(question: str, context: str) -> str:
    """
    Build the full RAG prompt combining context + question.

    The key to good RAG is the prompt structure:
    1. Instruct the LLM to use ONLY the provided context
    2. Give the context (retrieved chunks)
    3. Ask the question

    Args:
        question : User's question
        context  : Retrieved transcript chunks

    Returns:
        Full prompt string for Llama-3
    """
    return f"""Here are relevant excerpts from meeting transcripts:

{context}

---

Based ONLY on the meeting transcript excerpts above, answer this question:

{question}

Guidelines:
- Answer based on what was actually said in the meetings
- If the answer isn't clear from the transcripts, say so
- Mention which meeting or timestamp the information comes from when possible
- Be concise and direct
- If tasks or names are mentioned, include them specifically"""


def _get_system_prompt() -> str:
    """
    System prompt that defines the RAG assistant's behavior.

    Returns:
        System prompt string for Llama-3
    """
    return (
        "You are a helpful meeting assistant. You answer questions about meetings "
        "based strictly on the transcript excerpts provided. "
        "You are accurate, concise, and cite specific meetings when possible. "
        "If the answer cannot be found in the provided context, you say so clearly "
        "rather than making something up."
    )


# ── Multi-Turn Conversation ────────────────────────────────────────────────

class MeetingChatSession:
    """
    A stateful chat session that maintains conversation history.

    This allows multi-turn conversations where the LLM remembers
    previous questions and answers.

    Usage:
        session = MeetingChatSession(meeting_id="abc123")
        answer1 = session.chat("What tasks were assigned?")
        answer2 = session.chat("Who is responsible for the first one?")
        # Second question uses context from first answer
    """

    def __init__(self, meeting_id: Optional[str] = None):
        self.meeting_id = meeting_id
        self.history = []  # list of (question, answer) tuples
        self.max_history = 10  # keep last 10 turns in context

    def chat(self, question: str) -> str:
        """
        Ask a question, maintaining conversation history.

        Args:
            question: User's question

        Returns:
            Answer string
        """
        # Build a context-aware question using history
        if self.history:
            question_with_history = self._add_history_to_question(question)
        else:
            question_with_history = question

        # Get answer using RAG
        answer = answer_question(
            question=question_with_history,
            meeting_id=self.meeting_id,
        )

        # Store this turn in history
        self.history.append((question, answer))
        if len(self.history) > self.max_history:
            self.history.pop(0)  # remove oldest turn

        return answer

    def _add_history_to_question(self, new_question: str) -> str:
        """
        Add recent conversation history to the question for context.
        """
        recent_turns = self.history[-3:]  # last 3 turns only

        history_text = "\n".join(
            f"User: {q}\nAssistant: {a}"
            for q, a in recent_turns
        )

        return (
            f"Previous conversation:\n{history_text}\n\n"
            f"Current question: {new_question}"
        )

    def clear_history(self):
        """Reset the conversation history."""
        self.history = []
        print("[RAG] Chat history cleared")


# ── Active Sessions Store ──────────────────────────────────────────────────
# Keep active chat sessions in memory (keyed by session ID)
_active_sessions: dict = {}


def get_or_create_session(session_id: str, meeting_id: Optional[str] = None) -> MeetingChatSession:
    """
    Get an existing chat session or create a new one.

    Args:
        session_id : Unique session identifier (e.g. user ID + meeting ID)
        meeting_id : Optional meeting scope for the session

    Returns:
        MeetingChatSession instance
    """
    if session_id not in _active_sessions:
        _active_sessions[session_id] = MeetingChatSession(meeting_id=meeting_id)
        print(f"[RAG] Created new chat session: {session_id}")

    return _active_sessions[session_id]
