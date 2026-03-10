"""
meeting_minutes.py
==================
Generates formal meeting minutes documents.

Meeting minutes are the official written record of a meeting.
They typically include: date, attendees, agenda, decisions, action items.

This module:
1. Generates well-structured meeting minutes using Llama-3
2. Formats them as Markdown and HTML
3. Can export to a plain text file for download

The generate_meeting_minutes() function is called automatically
as part of the main upload pipeline in main.py.
"""

import os
from datetime import datetime
from typing import Optional
from llm_analysis import call_llm
from transcription import format_transcript_as_text


def generate_meeting_minutes(
    title: str,
    transcript: list,
    tasks: list,
    decisions: list,
    topics: list,
    summary: str,
    date: Optional[str] = None,
    attendees: Optional[list] = None,
) -> dict:
    """
    Generate complete formal meeting minutes.

    Args:
        title     : Meeting title
        transcript: Full transcript with speaker labels
        tasks     : List of extracted action items
        decisions : List of extracted decisions
        topics    : List of detected discussion topics
        summary   : Short meeting summary
        date      : Meeting date (defaults to today)
        attendees : List of attendee names (auto-detected if None)

    Returns:
        {
            "markdown": "# Meeting Minutes\n...",
            "html": "<html>...",
            "plain_text": "MEETING MINUTES\n...",
            "metadata": { title, date, attendees, duration, ... }
        }
    """
    # Use today if no date provided
    if date is None:
        date = datetime.now().strftime("%B %d, %Y")

    # Auto-detect attendees from speaker labels if not provided
    if attendees is None:
        attendees = _extract_attendees(transcript)

    # Generate the discussion section using LLM
    discussion_text = _generate_discussion_section(transcript)

    # Build all output formats
    markdown = _format_as_markdown(
        title=title,
        date=date,
        attendees=attendees,
        summary=summary,
        discussion=discussion_text,
        decisions=decisions,
        tasks=tasks,
        topics=topics,
    )

    html = _format_as_html(
        title=title,
        date=date,
        attendees=attendees,
        summary=summary,
        discussion=discussion_text,
        decisions=decisions,
        tasks=tasks,
        topics=topics,
    )

    plain_text = _format_as_plain_text(
        title=title,
        date=date,
        attendees=attendees,
        summary=summary,
        decisions=decisions,
        tasks=tasks,
    )

    return {
        "markdown": markdown,
        "html": html,
        "plain_text": plain_text,
        "metadata": {
            "title": title,
            "date": date,
            "attendees": attendees,
            "attendee_count": len(attendees),
            "topic_count": len(topics),
            "task_count": len(tasks),
            "decision_count": len(decisions),
            "generated_at": datetime.now().isoformat(),
        },
    }


# ── Discussion Section ─────────────────────────────────────────────────────

def _generate_discussion_section(transcript: list) -> str:
    """
    Generate a narrative discussion section for the minutes.

    This uses the LLM to write a flowing paragraph describing
    what was discussed, without just listing bullet points.
    """
    transcript_text = format_transcript_as_text(transcript)

    # Limit to first 6000 characters to avoid context overflow
    if len(transcript_text) > 6000:
        transcript_text = transcript_text[:6000] + "\n[... transcript continues ...]"

    prompt = f"""Based on this meeting transcript:

{transcript_text}

Write a DISCUSSION SUMMARY section for formal meeting minutes.

Write 2-3 paragraphs describing what was discussed. Use professional language
suitable for official meeting minutes. Include who raised key points where relevant.
Do not use bullet points — write in paragraph form."""

    return call_llm(
        prompt=prompt,
        system_prompt="You write formal meeting minutes in professional corporate style.",
    )


# ── Format as Markdown ─────────────────────────────────────────────────────

def _format_as_markdown(
    title, date, attendees, summary, discussion, decisions, tasks, topics
) -> str:
    """Build a Markdown-formatted meeting minutes document."""

    lines = []

    lines.append(f"# Meeting Minutes: {title}")
    lines.append(f"\n**Date:** {date}  ")
    lines.append(f"**Attendees:** {', '.join(attendees)}  ")
    lines.append(f"**Topics Covered:** {len(topics)}")

    lines.append("\n---\n")

    lines.append("## Overview\n")
    lines.append(summary)

    lines.append("\n\n## Discussion\n")
    lines.append(discussion)

    if decisions:
        lines.append("\n\n## Decisions Made\n")
        for i, decision in enumerate(decisions, 1):
            lines.append(f"{i}. {decision}")

    if tasks:
        lines.append("\n\n## Action Items\n")
        lines.append("| Task | Assignee | Due Date | Priority |")
        lines.append("|------|----------|----------|----------|")
        for task in tasks:
            task_name = task.get("task", "")
            assignee = task.get("assignee", "Unassigned")
            due = task.get("due_date", "TBD")
            priority = task.get("priority", "medium").capitalize()
            lines.append(f"| {task_name} | {assignee} | {due} | {priority} |")

    if topics:
        lines.append("\n\n## Topics Timeline\n")
        for topic in topics:
            name = topic.get("name", "")
            start = topic.get("start_time", "")
            duration = topic.get("duration_minutes", 0)
            topic_summary = topic.get("summary", "")
            lines.append(f"- **{name}** ({start}, {duration} min) — {topic_summary}")

    lines.append("\n\n---")
    lines.append("*Generated by AI Meeting Intelligence Platform*")

    return "\n".join(lines)


# ── Format as HTML ─────────────────────────────────────────────────────────

def _format_as_html(
    title, date, attendees, summary, discussion, decisions, tasks, topics
) -> str:
    """Build an HTML-formatted meeting minutes document."""

    # Build decisions HTML
    decisions_html = ""
    if decisions:
        items = "".join(f"<li>{d}</li>" for d in decisions)
        decisions_html = f"<h2>Decisions Made</h2><ol>{items}</ol>"

    # Build tasks HTML
    tasks_html = ""
    if tasks:
        rows = ""
        for task in tasks:
            rows += f"""<tr>
                <td>{task.get('task', '')}</td>
                <td>{task.get('assignee', 'Unassigned')}</td>
                <td>{task.get('due_date', 'TBD')}</td>
                <td>{task.get('priority', 'medium').capitalize()}</td>
            </tr>"""
        tasks_html = f"""<h2>Action Items</h2>
        <table border="1" cellpadding="6" cellspacing="0">
            <tr><th>Task</th><th>Assignee</th><th>Due Date</th><th>Priority</th></tr>
            {rows}
        </table>"""

    # Build topics HTML
    topics_html = ""
    if topics:
        items = "".join(
            f"<li><strong>{t.get('name', '')}</strong> — {t.get('start_time', '')} | {t.get('duration_minutes', 0)} min — {t.get('summary', '')}</li>"
            for t in topics
        )
        topics_html = f"<h2>Topics Timeline</h2><ul>{items}</ul>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Meeting Minutes: {title}</title>
    <style>
        body {{ font-family: Georgia, serif; max-width: 800px; margin: 40px auto; padding: 20px; color: #222; }}
        h1 {{ color: #1a1a2e; border-bottom: 2px solid #e8284a; padding-bottom: 10px; }}
        h2 {{ color: #1a1f6e; margin-top: 30px; }}
        .meta {{ background: #f8f8ff; padding: 12px 16px; border-radius: 6px; margin: 16px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
        th {{ background: #1a1f6e; color: white; padding: 8px; }}
        td {{ padding: 8px; border: 1px solid #ddd; }}
        tr:nth-child(even) {{ background: #f9f9f9; }}
        .footer {{ margin-top: 40px; font-size: 12px; color: #999; border-top: 1px solid #eee; padding-top: 10px; }}
    </style>
</head>
<body>
    <h1>Meeting Minutes: {title}</h1>
    <div class="meta">
        <strong>Date:</strong> {date}<br>
        <strong>Attendees:</strong> {', '.join(attendees)}
    </div>

    <h2>Overview</h2>
    <p>{summary}</p>

    <h2>Discussion</h2>
    <p>{discussion.replace(chr(10), '</p><p>')}</p>

    {decisions_html}
    {tasks_html}
    {topics_html}

    <div class="footer">Generated by AI Meeting Intelligence Platform</div>
</body>
</html>"""


# ── Format as Plain Text ───────────────────────────────────────────────────

def _format_as_plain_text(
    title, date, attendees, summary, decisions, tasks
) -> str:
    """Build a plain text meeting minutes document."""

    lines = [
        "=" * 60,
        f"MEETING MINUTES: {title.upper()}",
        "=" * 60,
        f"Date: {date}",
        f"Attendees: {', '.join(attendees)}",
        "",
        "OVERVIEW",
        "-" * 40,
        summary,
        "",
    ]

    if decisions:
        lines += ["DECISIONS MADE", "-" * 40]
        for i, d in enumerate(decisions, 1):
            lines.append(f"{i}. {d}")
        lines.append("")

    if tasks:
        lines += ["ACTION ITEMS", "-" * 40]
        for task in tasks:
            lines.append(
                f"[ ] {task.get('task', '')} — {task.get('assignee', 'Unassigned')} — {task.get('due_date', 'TBD')}"
            )
        lines.append("")

    lines += [
        "-" * 60,
        "Generated by AI Meeting Intelligence Platform",
    ]

    return "\n".join(lines)


# ── Helpers ────────────────────────────────────────────────────────────────

def _extract_attendees(transcript: list) -> list:
    """
    Extract unique speaker names from the transcript as attendees.

    Args:
        transcript: List of transcript segments

    Returns:
        Sorted list of unique speaker names.
    """
    speakers = set()
    for segment in transcript:
        speaker = segment.get("speaker", "")
        if speaker:
            speakers.add(speaker)

    return sorted(list(speakers))


def save_minutes_to_file(minutes: dict, output_path: str, format: str = "markdown") -> str:
    """
    Save meeting minutes to a file.

    Args:
        minutes     : Minutes dict from generate_meeting_minutes()
        output_path : Directory to save to
        format      : "markdown", "html", or "plain_text"

    Returns:
        Path to the saved file.
    """
    format_map = {
        "markdown": ("markdown", ".md"),
        "html": ("html", ".html"),
        "plain_text": ("plain_text", ".txt"),
    }

    content_key, extension = format_map.get(format, ("plain_text", ".txt"))
    content = minutes.get(content_key, "")

    os.makedirs(output_path, exist_ok=True)
    title_slug = minutes["metadata"]["title"].replace(" ", "_").lower()[:30]
    filename = f"minutes_{title_slug}{extension}"
    filepath = os.path.join(output_path, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"[Minutes] Saved to: {filepath}")
    return filepath
