"""Local planning page."""

import html
import os
from collections.abc import Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

import yaml
from markdown_it import MarkdownIt

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.model import STATUS_GLYPHS, label_glyphs, label_text
from chitty.planning import (
    WAITING_STATUSES,
    main_checkout,  # pyright: ignore[reportUnknownVariableType]
    needs_resume,  # pyright: ignore[reportUnknownVariableType]
    plan_directory,  # pyright: ignore[reportUnknownVariableType]
    read_record,  # pyright: ignore[reportUnknownVariableType]
    recovery_command,
)
from chitty.selection import BLOCKER_GLYPH, effective_rank, held_up
from chitty.store import Edit, Repo

# CommonMark with raw HTML escaped: records are written by agents.
MARKDOWN = MarkdownIt("commonmark", {"html": False})

DAISYUI_CSS = "https://cdn.jsdelivr.net/npm/daisyui@5"
DAISYUI_THEMES_CSS = "https://cdn.jsdelivr.net/npm/daisyui@5/themes.css"
TAILWIND_JS = "https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"
DEFAULT_THEME = "night"
LIGHT_THEME = "light"
OUTCOME_BADGES: dict[str, tuple[str, str]] = {
    "questions": ("Questions", "badge-warning"),
    "ready": ("Ready", "badge-success"),
    "drop": ("Recommend drop", "badge-error"),
    "deferred": ("Deferred", "badge-neutral"),
}

THEME_INIT_SCRIPT = (
    "(() => {"
    " const saved = localStorage.getItem('chitty-theme');"
    f" if (saved === '{DEFAULT_THEME}' || saved === '{LIGHT_THEME}') {{"
    "   document.documentElement.dataset.theme = saved;"
    " }"
    "})();"
)

PAGE_STYLE = """
.md-content { overflow-wrap: anywhere; line-height: 1.6; }
.md-content > * + * { margin-top: 0.6rem; }
.md-content ul { list-style: disc; padding-left: 1.4rem; }
.md-content ol { list-style: decimal; padding-left: 1.4rem; }
.md-content li + li { margin-top: 0.25rem; }
.md-content code {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.875em;
  background: color-mix(in oklab, currentColor 10%, transparent);
  padding: 0.1rem 0.35rem;
  border-radius: 0.25rem;
}
.md-content pre {
  overflow-x: auto;
  padding: 0.75rem 1rem;
  border-radius: 0.5rem;
  background: color-mix(in oklab, currentColor 8%, transparent);
}
.md-content pre code { background: transparent; padding: 0; }
.md-content blockquote {
  border-left: 3px solid color-mix(in oklab, currentColor 25%, transparent);
  padding-left: 0.75rem;
  opacity: 0.85;
}
"""

PAGE_SCRIPT = """
const HANDLED_STATE = {
  approve: {outcome: 'Approved', badge: 'badge-success', status: 'todo'},
  drop: {outcome: 'Dropped', badge: 'badge-error', status: 'dropped'},
  backlog: {outcome: 'Backlog', badge: 'badge-neutral', status: 'backlog'},
  answers: {outcome: 'Waiting', badge: 'badge-info', status: null},
  feedback: {outcome: 'Waiting', badge: 'badge-info', status: null},
  discuss: {outcome: 'Needs conversation', badge: 'badge-warning', status: null},
};

document.querySelectorAll('article form[data-action]').forEach(form => {
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const confirmLabel = form.dataset.confirm;
    if (confirmLabel && form.dataset.confirmed !== 'true') {
      const btn = form.querySelector('button');
      const original = btn.dataset.originalLabel || btn.textContent.trim();
      btn.dataset.originalLabel = original;
      btn.textContent = confirmLabel;
      btn.classList.remove('btn-outline');
      form.dataset.confirmed = 'true';
      clearTimeout(Number(form.dataset.confirmTimer || 0));
      form.dataset.confirmTimer = String(setTimeout(() => {
        form.dataset.confirmed = 'false';
        btn.textContent = original;
        btn.classList.add('btn-outline');
      }, 4000));
      return;
    }
    const card = form.closest('article');
    const buttons = card.querySelectorAll('button');
    const reply = card.querySelector('.reply');
    const body = new URLSearchParams(new FormData(form));
    buttons.forEach(button => { button.disabled = true; });
    reply.classList.remove('hidden', 'alert-success', 'alert-error');
    reply.classList.add('alert-info');
    reply.textContent = form.querySelector('button').textContent.trim() + '…';
    try {
      const response = await fetch(form.action, {method: 'POST', body});
      reply.textContent = (await response.text()).replace(/\\s+/g, ' ').trim();
      reply.classList.remove('alert-info');
      if (response.ok) {
        reply.classList.add('alert-success');
        const details = card.querySelector('.card-details');
        if (details) details.classList.add('hidden');
        const header = card.querySelector('.card-header');
        if (header) header.classList.remove('pb-2', 'border-b', 'border-base-200');
        const cardBody = card.querySelector('.card-body');
        if (cardBody) {
          cardBody.classList.remove('gap-4');
          cardBody.classList.add('gap-3', 'py-4');
        }
        card.classList.add('opacity-75');
        const handled = HANDLED_STATE[form.dataset.action];
        if (handled) {
          const outcomeBadge = card.querySelector('[data-role="outcome-badge"]');
          if (outcomeBadge) {
            outcomeBadge.className = 'badge ' + handled.badge + ' badge-sm font-medium';
            outcomeBadge.textContent = handled.outcome;
            outcomeBadge.removeAttribute('title');
          }
          const statusBadge = card.querySelector('[data-role="status-badge"]');
          if (statusBadge && handled.status) {
            statusBadge.textContent = 'Status: ' + handled.status;
          }
          const waitingBadge = card.querySelector('[data-role="waiting-badge"]');
          if (waitingBadge) waitingBadge.remove();
        }
      } else {
        reply.classList.add('alert-error');
        buttons.forEach(button => { button.disabled = false; });
      }
    } catch (error) {
      reply.classList.remove('alert-info');
      reply.classList.add('alert-error');
      reply.textContent = String(error);
      buttons.forEach(button => { button.disabled = false; });
    }
  });
});

const themeToggle = document.getElementById('theme-toggle');
if (themeToggle) {
  const syncThemeLabel = () => {
    const isLight = document.documentElement.dataset.theme === 'light';
    themeToggle.textContent = isLight ? 'Night' : 'Light';
  };
  syncThemeLabel();
  themeToggle.addEventListener('click', () => {
    const next = document.documentElement.dataset.theme === 'light' ? 'night' : 'light';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('chitty-theme', next); } catch (_) {}
    syncThemeLabel();
  });
}

document.querySelectorAll('[data-filter]').forEach(tab => {
  tab.addEventListener('click', () => {
    const filter = tab.dataset.filter;
    document.querySelectorAll('[data-filter]').forEach(t => {
      t.classList.toggle('btn-active', t === tab);
      t.classList.toggle('btn-neutral', t === tab);
      t.classList.toggle('btn-ghost', t !== tab);
    });
    document.querySelectorAll('main article[data-category]').forEach(card => {
      const visible = filter === 'all' || card.dataset.category === filter;
      card.classList.toggle('hidden', !visible);
    });
  });
});

document.querySelectorAll('code[data-copy]').forEach(el => {
  el.addEventListener('click', async () => {
    if (!navigator.clipboard) return;
    try {
      await navigator.clipboard.writeText(el.dataset.copy);
      const hint = el.parentElement.querySelector('.copy-hint');
      if (hint) {
        hint.classList.remove('hidden');
        setTimeout(() => hint.classList.add('hidden'), 1500);
      }
    } catch (_) {}
  });
});
"""


def markdown(text: str) -> str:
    """Render an agent's Markdown record text as HTML."""
    return MARKDOWN.render(text)


def _render_section(label: str, body_html: str) -> str:
    return (
        '<section class="space-y-1">'
        f'<h3 class="text-xs font-semibold uppercase tracking-wider text-base-content/60">'
        f"{label}</h3>"
        f'<div class="md-content text-sm">{body_html}</div>'
        "</section>"
    )


def _render_resume_footer(task_id: str) -> str:
    escaped = html.escape(task_id)
    cmd = html.escape(f"chitty join {task_id}", quote=True)
    return (
        '<div class="flex flex-wrap items-center justify-between gap-2 pt-3 '
        'border-t border-base-200 text-xs text-base-content/60">'
        "<span>Resume: "
        f'<code data-copy="{cmd}" title="Click to copy" '
        'class="cursor-pointer rounded bg-base-200 px-1.5 py-0.5 font-mono '
        f'text-base-content hover:bg-base-300 transition-colors">chitty join {escaped}</code>'
        '<span class="copy-hint ml-1.5 text-success font-medium hidden">Copied</span>'
        "</span></div>"
    )


def _render_invalid_card(task_id: str, error: str) -> str:
    escaped_id = html.escape(task_id)
    return (
        f'<article id="{html.escape(task_id, quote=True)}" data-category="invalid" '
        'class="card bg-base-100 border border-error/40 shadow-sm">'
        '<div class="card-body gap-3">'
        '<div class="flex flex-wrap items-center justify-between gap-2">'
        f'<h2 class="card-title text-lg"><span class="font-mono">{escaped_id}:</span> '
        "invalid record</h2>"
        '<span class="badge badge-error badge-sm">Invalid</span>'
        "</div>"
        f'<div class="alert alert-error alert-soft text-sm"><span>{html.escape(error)}</span></div>'
        f"{_render_resume_footer(task_id)}"
        "</div></article>"
    )


def _render_actions(path: str, record: dict[str, Any] | None, status: str) -> str:
    if record is None:
        return (
            '<div class="flex flex-wrap items-center gap-2 pt-1">'
            + "".join(
                f'<form method="post" action="{path}/{action}" data-action="{action}"'
                f'{confirm} class="inline"><button type="submit" class="btn btn-sm">'
                f"{label}</button></form>"
                for action, label, confirm in (
                    ("approve", "Approve", ""),
                    ("backlog", "Back to backlog", ""),
                    ("drop", "Drop", ' data-confirm="Confirm drop?"'),
                )
            )
            + "</div>"
        )
    if needs_resume(record):
        command = recovery_command(record)
        if command:
            escaped = html.escape(command, quote=True)
            return (
                '<div class="alert alert-soft alert-info text-sm"><span>'
                "Can't be resumed automatically. Recover the worktree, "
                "then the planner resumes it: "
                f'<code data-copy="{escaped}" title="Click to copy" '
                'class="cursor-pointer rounded bg-base-200 px-1.5 py-0.5 font-mono '
                f'text-base-content hover:bg-base-300 transition-colors">{escaped}</code>'
                '<span class="copy-hint ml-1.5 text-success font-medium hidden">Copied</span>'
                "</span></div>"
            )
        return (
            '<div class="alert alert-soft alert-info text-sm">'
            "<span>Waiting for the planner</span></div>"
        )
    questions_html = "".join(
        '<label class="block space-y-2">'
        f'<div class="md-content text-sm">{markdown(question)}</div>'
        f'<textarea name="answer-{i}" rows="3" required placeholder="Type your answer…" '
        'class="textarea textarea-bordered w-full bg-base-100 text-sm"></textarea>'
        "</label>"
        for i, question in enumerate(record["questions"], 1)
    )
    answers_form = (
        f'<form method="post" action="{path}/answers" data-action="answers" '
        'class="bg-warning/10 border border-warning/30 rounded-box p-4 space-y-4">'
        '<div class="text-xs font-semibold uppercase tracking-wider '
        'text-base-content/70">Questions</div>'
        f"{questions_html}"
        '<div><button type="submit" class="btn btn-primary btn-sm">Send answers</button></div>'
        "</form>"
        if questions_html
        else ""
    )
    approve_form = (
        f'<form method="post" action="{path}/approve" data-action="approve" class="inline">'
        '<button type="submit" class="btn btn-success btn-sm">Approve</button></form>'
        if status == "to-approve"
        else ""
    )
    action_bar = (
        '<div class="flex flex-wrap items-center gap-2 pt-1">'
        f"{approve_form}"
        f'<form method="post" action="{path}/backlog" data-action="backlog" class="inline">'
        '<button type="submit" class="btn btn-outline btn-sm">Back to backlog</button></form>'
        f'<form method="post" action="{path}/discuss" data-action="discuss" class="inline">'
        '<button type="submit" class="btn btn-outline btn-sm">Needs conversation</button></form>'
        f'<form method="post" action="{path}/drop" data-action="drop" '
        'data-confirm="Confirm drop?" class="inline sm:ml-auto">'
        '<button type="submit" class="btn btn-error btn-outline btn-sm">Drop</button></form>'
        "</div>"
    )
    feedback_box = (
        '<details class="collapse collapse-arrow bg-base-200/40 border border-base-300">'
        '<summary class="collapse-title text-sm font-medium min-h-0 py-2">'
        "Send back with feedback</summary>"
        '<div class="collapse-content pt-1">'
        f'<form method="post" action="{path}/feedback" data-action="feedback" class="space-y-3">'
        '<label class="block space-y-1.5">'
        '<span class="text-xs font-semibold uppercase tracking-wider '
        'text-base-content/60">Feedback</span>'
        '<textarea name="feedback" rows="3" required placeholder="What should the planner change?" '
        'class="textarea textarea-bordered w-full bg-base-100 text-sm"></textarea>'
        "</label>"
        '<button type="submit" class="btn btn-warning btn-sm">Send back</button>'
        "</form></div></details>"
    )
    return f"{answers_form}{action_bar}{feedback_box}"


def _render_ticket_details(ticket: dict[str, Any]) -> str:
    escape = html.escape
    description = str(ticket.get("description") or "").strip()
    criteria: list[dict[str, Any]] = ticket.get("acceptance_criteria") or []
    raw_labels: list[Any] = ticket.get("labels") or []
    raw_depends: list[Any] = ticket.get("depends_on") or []
    labels = [str(label) for label in raw_labels]
    depends_on = [str(dep) for dep in raw_depends]
    if not (description or criteria or labels or depends_on):
        return ""
    parts: list[str] = []
    if labels or depends_on:
        meta_items = [
            f'<span class="badge badge-ghost badge-xs">{escape(label)}</span>' for label in labels
        ]
        if depends_on:
            deps = ", ".join(
                f'<code class="rounded bg-base-200 px-1 py-0.5 font-mono">{escape(dep)}</code>'
                for dep in depends_on
            )
            meta_items.append(
                f'<span class="text-xs text-base-content/70">Depends on: {deps}</span>'
            )
        parts.append(
            f'<div class="flex flex-wrap items-center gap-1.5">{"".join(meta_items)}</div>'
        )
    if description:
        parts.append(_render_section("Description", markdown(description)))
    if criteria:
        items = "".join(
            '<li class="flex items-start gap-2">'
            f'<span class="font-mono text-xs mt-0.5 '
            f'{"text-success" if item.get("checked") else "text-base-content/50"}">'
            f"{'[x]' if item.get('checked') else '[ ]'} {int(item.get('index', idx))}.</span>"
            f'<div class="md-content text-sm flex-1">{markdown(str(item.get("text", "")))}</div>'
            "</li>"
            for idx, item in enumerate(criteria, 1)
        )
        parts.append(
            '<section class="space-y-1.5">'
            '<h3 class="text-xs font-semibold uppercase tracking-wider text-base-content/60">'
            "Acceptance criteria</h3>"
            f'<ol class="space-y-2">{items}</ol></section>'
        )
    count_badge = (
        f' <span class="badge badge-ghost badge-xs ml-1">{len(criteria)} '
        f"{'criterion' if len(criteria) == 1 else 'criteria'}</span>"
        if criteria
        else ""
    )
    return (
        '<details class="collapse collapse-arrow bg-base-200/50 border border-base-300">'
        '<summary class="collapse-title text-sm font-medium min-h-0 py-2.5">'
        f"Full ticket{count_badge}</summary>"
        f'<div class="collapse-content space-y-4 pt-1">{"".join(parts)}</div>'
        "</details>"
    )


def _render_card(
    record: dict[str, Any] | None, ticket: dict[str, Any], rank: tuple[int, int, bool]
) -> str:
    escape = html.escape
    task_id = record["id"] if record is not None else ticket["id"]
    path = "/tickets/" + quote(task_id, safe="")
    _, count, open_questions = rank
    labels = ticket.get("labels", [])

    def span(glyph: str, title: str) -> str:
        return f'<span title="{escape(title, quote=True)}">{escape(glyph)}</span>'

    status = span(STATUS_GLYPHS[ticket["status"]], f"Status: {ticket['status']}")
    label_spans = "".join(
        span(glyph, title) for glyph, title in label_glyphs(labels, open_questions=open_questions)
    )
    blocker = span(f"{BLOCKER_GLYPH}{count}", f"Tickets waiting: {count}") if count else ""
    glyphs = " ".join(
        part for part in (status, label_spans, escape(label_text(labels)), blocker) if part
    )
    if record is None:
        return (
            f'<article id="{escape(task_id, quote=True)}" data-category="ready" '
            'class="card bg-base-100 border border-base-300 shadow-sm">'
            '<div class="card-body gap-4"><h2 class="card-title">'
            f"{escape(task_id)}: {escape(ticket['title'])} {glyphs}</h2>"
            '<div class="card-details space-y-4">'
            f"{_render_ticket_details(ticket)}{_render_actions(path, None, ticket['status'])}"
            '</div><p class="reply hidden alert text-sm py-2" role="status"></p>'
            "</div></article>"
        )
    outcome = record["outcome"]
    outcome_label, outcome_class = OUTCOME_BADGES[outcome]
    category = "waiting" if needs_resume(record) else outcome
    primary_fields = (
        [("Summary", "summary")]
        if "summary" in record
        else [("Problem", "problem"), ("Solution", "solution"), ("Why", "why")]
    )
    primary_html = "".join(
        _render_section(label, markdown(record[key])) for label, key in primary_fields
    )
    secondary_html = (
        '<details class="collapse collapse-arrow bg-base-200/50 border border-base-300">'
        '<summary class="collapse-title text-sm font-medium min-h-0 py-2.5">'
        "Changes &amp; cold read</summary>"
        '<div class="collapse-content space-y-4 pt-1">'
        f"{_render_section('Changes', markdown(record['changes']))}"
        f"{_render_section('Cold read', markdown(record['cold_read']))}"
        "</div></details>"
    )
    waiting_badge = (
        '<span data-role="waiting-badge" class="badge badge-info badge-soft badge-sm">'
        "Waiting</span>"
        if category == "waiting"
        else ""
    )
    return (
        f'<article id="{escape(task_id, quote=True)}" data-category="{category}" '
        'class="card bg-base-100 border border-base-300 shadow-sm transition-opacity">'
        '<div class="card-body gap-4">'
        '<div class="card-header flex flex-wrap items-start justify-between gap-2 pb-2 '
        'border-b border-base-200">'
        '<h2 class="card-title text-lg leading-snug">'
        f'<span class="font-mono text-base-content/70">{escape(task_id)}:</span> '
        f"{escape(ticket['title'])} {glyphs}</h2>"
        '<div class="flex flex-wrap items-center gap-1.5">'
        f'<span data-role="outcome-badge" class="badge {outcome_class} badge-sm font-medium" '
        f'title="Outcome: {escape(outcome, quote=True)}">{outcome_label}</span>'
        '<span data-role="status-badge" class="badge badge-outline badge-sm">'
        f"Status: {escape(ticket['status'])}</span>"
        f"{waiting_badge}"
        "</div></div>"
        '<div class="card-details space-y-4">'
        f'<div class="space-y-4">{primary_html}</div>'
        f"{_render_ticket_details(ticket)}"
        f"{secondary_html}"
        f"{_render_actions(path, record, ticket['status'])}"
        f"{_render_resume_footer(task_id)}"
        "</div>"
        '<p class="reply hidden alert text-sm py-2" role="status"></p>'
        "</div></article>"
    )


def _render_header(waiting: list[dict[str, Any]], invalid_count: int, unrecorded: int) -> str:
    counts = {
        "questions": 0,
        "ready": unrecorded,
        "drop": 0,
        "deferred": 0,
        "waiting": 0,
        "invalid": invalid_count,
    }
    for record in waiting:
        key = "waiting" if needs_resume(record) else record["outcome"]
        counts[key] += 1
    total = len(waiting) + invalid_count + unrecorded
    filters = [
        ("all", "All", total),
        ("questions", "Questions", counts["questions"]),
        ("ready", "Ready", counts["ready"]),
        ("drop", "Drop", counts["drop"]),
        ("deferred", "Deferred", counts["deferred"]),
        ("waiting", "Waiting", counts["waiting"]),
        ("invalid", "Invalid", counts["invalid"]),
    ]
    filter_buttons = "".join(
        f'<button type="button" data-filter="{key}" '
        f'class="btn btn-xs {"btn-neutral btn-active" if key == "all" else "btn-ghost"}">'
        f'{label} <span class="badge badge-xs badge-soft ml-0.5">{count}</span></button>'
        for key, label, count in filters
        if key == "all" or count > 0
    )
    filter_bar = (
        f'<div class="flex flex-wrap items-center gap-1.5">{filter_buttons}</div>'
        if total > 0
        else ""
    )
    return (
        '<header class="sticky top-0 z-10 bg-base-100/95 backdrop-blur '
        'border-b border-base-300">'
        '<div class="max-w-4xl mx-auto px-4 py-3 flex flex-wrap items-center '
        'justify-between gap-3">'
        '<div class="flex items-center gap-3">'
        '<h1 class="text-lg font-bold tracking-tight">Planning</h1>'
        '<a href="/review" class="btn btn-ghost btn-xs">Review</a>'
        f"{filter_bar}"
        "</div>"
        '<div class="flex items-center gap-1">'
        '<button type="button" id="theme-toggle" class="btn btn-ghost btn-xs" '
        'aria-label="Toggle color theme">Light</button>'
        '<a href="/" class="btn btn-ghost btn-xs">Refresh</a>'
        "</div>"
        "</div></header>"
    )


def render_page(
    records: list[Any],
    tickets: dict[str, Any],
    invalid: list[tuple[str, str]],
    ranks: dict[str, tuple[int, int, bool]],
) -> str:
    """Render waiting records, and (ID, error) pairs for records that failed to load."""
    invalid_cards = [_render_invalid_card(task_id, error) for task_id, error in invalid]
    waiting = sorted(
        (
            r
            for r in records
            if r["id"] in tickets and tickets[r["id"]]["status"] in WAITING_STATUSES
        ),
        key=lambda r: (ranks[r["id"]][0], -ranks[r["id"]][1], TaskId.parse(r["id"])),
    )
    record_ids = {r["id"] for r in records} | {task_id for task_id, _ in invalid}
    unrecorded = [
        task_id
        for task_id, ticket in tickets.items()
        if ticket["status"] == "to-approve" and task_id not in record_ids
    ]
    by_id = {r["id"]: r for r in waiting}
    ordered = sorted(
        [*by_id, *unrecorded],
        key=lambda task_id: (ranks[task_id][0], -ranks[task_id][1], TaskId.parse(task_id)),
    )
    cards = [
        *invalid_cards,
        *(
            _render_card(by_id.get(task_id), dict(tickets[task_id], id=task_id), ranks[task_id])
            for task_id in ordered
        ),
    ]
    if cards:
        body = "".join(cards)
    else:
        body = (
            '<div class="card bg-base-100 border border-base-300 shadow-sm">'
            '<div class="card-body items-center text-center py-12 gap-2">'
            '<h2 class="card-title text-base">Nothing waiting for review</h2>'
            '<p class="text-sm text-base-content/70">'
            "Run <code>chitty run --mode plan</code> to plan more tickets.</p>"
            "</div></div>"
        )
    return (
        f'<!doctype html><html lang="en" data-theme="{DEFAULT_THEME}"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Planning · Chitty</title>"
        f"<script>{THEME_INIT_SCRIPT}</script>"
        f'<link href="{DAISYUI_CSS}" rel="stylesheet" type="text/css">'
        f'<link href="{DAISYUI_THEMES_CSS}" rel="stylesheet" type="text/css">'
        f'<script src="{TAILWIND_JS}"></script>'
        f"<style>{PAGE_STYLE}</style>"
        '</head><body class="min-h-screen bg-base-200 text-base-content">'
        f"{_render_header(waiting, len(invalid), len(unrecorded))}"
        f'<main class="max-w-4xl mx-auto px-4 py-6 space-y-5">{body}</main>'
        f"<script>{PAGE_SCRIPT}</script>"
        "</body></html>"
    )


def render_review_page(tickets: list[dict[str, Any]]) -> str:
    cards: list[str] = []
    for ticket in tickets:
        task_id = html.escape(ticket["id"], quote=True)
        criteria = "".join(
            f"<li>{markdown(item['text'])}</li>" for item in ticket["acceptance_criteria"]
        )
        diff = ticket["diff"]
        diff_html = (
            "<details><summary>Diff</summary>"
            f'<pre class="overflow-auto">{html.escape(diff)}</pre></details>'
            if diff is not None
            else f"No branch {html.escape(ticket['review_branch'])}"
        )
        cards.append(
            f'<article id="{task_id}" class="card bg-base-100 border border-base-300">'
            '<div class="card-body gap-3">'
            f'<h2 class="card-title">{task_id}: {html.escape(ticket["title"])}</h2>'
            f"{_render_section('Description', markdown(ticket.get('description') or ''))}"
            f"{_render_section('Criteria', f'<ol>{criteria}</ol>')}"
            f"{_render_section('Notes', markdown(ticket['review_notes']))}"
            f"{diff_html}"
            f'<form method="post" action="/review/{task_id}/approve">'
            '<button class="btn btn-primary">Approve</button></form>'
            f'<form method="post" action="/review/{task_id}/changes">'
            '<textarea name="feedback" class="textarea textarea-bordered" required></textarea>'
            '<button class="btn">Suggest changes</button></form>'
            f"{_render_resume_footer(ticket['id'])}"
            "</div></article>"
        )
    body = "".join(cards) or "Nothing waiting for review"
    return (
        f'<!doctype html><html lang="en" data-theme="{DEFAULT_THEME}"><head>'
        '<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Review · Chitty</title>"
        f'<script>{THEME_INIT_SCRIPT}</script><link href="{DAISYUI_CSS}" rel="stylesheet">'
        f'<link href="{DAISYUI_THEMES_CSS}" rel="stylesheet"><script src="{TAILWIND_JS}"></script>'
        f"<style>{PAGE_STYLE}</style></head>"
        '<body class="min-h-screen bg-base-200 text-base-content">'
        '<header class="bg-base-100 border-b border-base-300">'
        '<div class="max-w-4xl mx-auto px-4 py-3">'
        '<a href="/" class="btn btn-ghost btn-xs">Planning</a> '
        "<strong>Review</strong></div></header>"
        f'<main class="max-w-4xl mx-auto px-4 py-6 space-y-5">{body}</main>'
        f"<script>{PAGE_SCRIPT}</script></body></html>"
    )


def button_reply(action: str, task_id: str, error: str | None) -> tuple[int, str]:
    if error is not None:
        return 409, error
    return 200, {
        "approve": "Approved: now `todo`",
        "drop": "Dropped",
        "backlog": "Sent to backlog",
        "answers": "Answers sent: the loop resumes it next",
        "feedback": "Feedback sent: the loop resumes it next",
        "discuss": f"Needs conversation: run `chitty join {task_id}`",
    }[action]


def page_edit(action: str, record: dict[str, Any] | None, owner: str | None) -> Edit:
    if action == "approve":
        return Edit(status="todo", owner=None, human=True)
    if action not in {"drop", "backlog"}:
        raise ValueError(f"Unknown edit action: {action}")
    if record is None:
        if action == "drop":
            return Edit(status="dropped", summary="Dropped from the planning page", human=True)
        return Edit(status="backlog", owner="", human=True)
    summary = (
        record["summary"]
        if "summary" in record
        else "\n\n".join(record[key] for key in ("problem", "solution", "why"))
    )
    if action == "drop":
        return Edit(status="dropped", summary=summary, human=True)
    return Edit(
        status="backlog",
        owner="",
        note="Sent back to backlog from planning. Planner's summary:\n\n" + summary,
        human=True,
    )


def answers_from_form(body: str, questions: list[str]) -> list[str] | None:
    fields = parse_qs(body, keep_blank_values=True)
    answers = [fields.get(f"answer-{i}", [""])[0] for i in range(1, len(questions) + 1)]
    return answers if answers and all(answer.strip() for answer in answers) else None


def feedback_from_form(body: str) -> str | None:
    feedback = parse_qs(body, keep_blank_values=True).get("feedback", [""])[0].strip()
    return feedback or None


def serve_port(environ: Mapping[str, str]) -> int:
    value = environ.get("CHITTY_SERVE_PORT")
    if value is None:
        return 0
    digits = value.lstrip("0")
    if not value or not value.isascii() or not value.isdigit() or len(digits) > 5:
        raise ChittyError("CHITTY_SERVE_PORT must be ASCII digits from 0 to 65535")
    port = int(digits or "0")
    if port > 65535:
        raise ChittyError("CHITTY_SERVE_PORT must be ASCII digits from 0 to 65535")
    return port


def serve() -> None:
    env = os.environ.copy()
    port = serve_port(env)
    main = main_checkout(env)
    directory = plan_directory(main)

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status: int, body: str, content_type: str = "text/plain") -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode())

        def do_GET(self) -> None:
            if self.path == "/review":
                try:
                    tickets = Repo.open(main).review_tickets()
                except ChittyError as exc:
                    self.reply(409, str(exc))
                    return
                self.reply(200, render_review_page(tickets), "text/html")
                return
            if self.path != "/":
                self.reply(404, "Not found")
                return
            records: list[Any] = []
            invalid: list[tuple[str, str]] = []
            for path in sorted(directory.glob("*.yaml")):
                try:
                    records.append(read_record(path, path.stem))
                except ValueError as exc:
                    invalid.append((path.stem, str(exc)))
            try:
                repo = Repo.open(main)
                waiting = [
                    task
                    for context in repo.discovered_contexts()
                    for task in repo.tasks(context, "active")
                    if task.task.frontmatter.status in WAITING_STATUSES
                ]
                tickets = {str(task.id): task.as_dict() for task in waiting}
                facts = repo.selection_facts()
                by_id = {fact.id: fact for fact in facts}
                held = held_up(facts)
                priority_of = {fact.id: fact.priority for fact in facts}
                ranks = {
                    str(task.id): (
                        effective_rank(
                            by_id[str(task.id)], held, priority_of, repo.config.priority_names
                        ),
                        len(held[str(task.id)]),
                        bool(task.task.open_questions),
                    )
                    for task in waiting
                }
            except ChittyError as exc:
                self.reply(409, str(exc))
                return
            self.reply(200, render_page(records, tickets, invalid, ranks), "text/html")

        def do_POST(self) -> None:
            parts = urlsplit(self.path).path.split("/")
            if len(parts) == 4 and parts[1] == "review" and parts[3] in {"approve", "changes"}:
                length = int(self.headers.get("Content-Length", "0"))
                feedback = feedback_from_form(self.rfile.read(length).decode())
                if parts[3] == "changes" and not feedback:
                    self.reply(400, "Feedback is required")
                    return
                try:
                    repo = Repo.open(main)
                    repo.review_page_edit(repo.resolve(parts[2]), parts[3], feedback)
                except (ChittyError, ValueError) as exc:
                    self.reply(409, str(exc))
                    return
                self.send_response(303)
                self.send_header("Location", "/review")
                self.end_headers()
                return
            if (
                len(parts) != 4
                or parts[1] != "tickets"
                or parts[3] not in {"approve", "drop", "backlog", "answers", "feedback", "discuss"}
            ):
                self.reply(404, "Not found")
                return
            task_id, action = parts[2:]
            if not task_id or Path(task_id).name != task_id:
                self.reply(404, "Not found")
                return
            path = directory / f"{task_id}.yaml"
            record = read_record(path, task_id) if path.is_file() else None
            if record is None and action not in {"approve", "drop", "backlog"}:
                self.reply(404, "Not found")
                return
            if action in {"approve", "drop", "backlog"}:
                try:
                    repo = Repo.open(main)
                    resolved_id = repo.resolve(task_id)
                    owner = None
                    if action == "approve" or record is None:
                        shown = repo.find_for_show(resolved_id).task.frontmatter
                        if shown.status != "to-approve":
                            self.reply(*button_reply(action, task_id, "Ticket is not to-approve"))
                            return
                        owner = shown.owner
                    repo.for_human_edit(resolved_id).edit(
                        resolved_id, page_edit(action, record, owner)
                    )
                except ChittyError as exc:
                    self.reply(*button_reply(action, task_id, str(exc)))
                    return
                if record is not None:
                    path.unlink()
            else:
                assert record is not None
                if action == "answers":
                    length = int(self.headers.get("Content-Length", "0"))
                    answers = answers_from_form(
                        self.rfile.read(length).decode(), record["questions"]
                    )
                    if answers is None:
                        self.reply(400, "Every question needs an answer")
                        return
                    record["answers"] = answers
                elif action == "feedback":
                    length = int(self.headers.get("Content-Length", "0"))
                    feedback = feedback_from_form(self.rfile.read(length).decode())
                    if feedback is None:
                        self.reply(400, "Feedback is required")
                        return
                    record["feedback"] = feedback
                    record.pop("discuss", None)
                else:
                    record["discuss"] = True
                path.write_text(yaml.safe_dump(record, allow_unicode=True, sort_keys=False))
            self.reply(*button_reply(action, task_id, None))

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()
