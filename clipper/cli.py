"""Rich CLI for Clipper - notes, bookmarks, snippets, and quick notes."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich import box

from clipper import __version__, __app_name__
from clipper.storage import Storage

console = Console()
store = Storage()


def _truncate(text: str, length: int = 60) -> str:
    if len(text) <= length:
        return text
    return text[: length - 3] + "..."


def _parse_args(raw: list[str]) -> list[str]:
    """Flatten any accidental extra-splitting of space-separated values."""
    result: list[str] = []
    for a in raw:
        result.extend(a.split())
    return result


def _join_value(args: list[str], start: int, end: int | None = None) -> str:
    """Join args[start:end] back into a single space-joined string."""
    segment = args[start:end] if end is not None else args[start:]
    return " ".join(segment)


# ═══════════════════════════════════════════════════════════════════════
# Notes
# ═══════════════════════════════════════════════════════════════════════

def _find_kv(args: list[str], key: str) -> tuple[str | None, int, int]:
    """Find --key value in args, return (value, start_idx, end_idx).
    Consumes all tokens after the key until the next --flag or end of args."""
    for i, a in enumerate(args):
        if a == key:
            # consume all remaining tokens until next --flag
            end = i + 1
            while end < len(args) and not args[end].startswith("--"):
                end += 1
            return " ".join(args[i + 1 : end]), i, end
        if a.startswith(key + "="):
            return a[len(key) + 1 :], i, i + 1
    return None, -1, -1


def cmd_note_add(args: list[str]) -> None:
    title = ""
    content = ""
    tags = ""
    pinned = False

    title_val, ti, _ = _find_kv(args, "--title")
    if title_val is not None:
        title = title_val
    content_val, ci, _ = _find_kv(args, "--content")
    if content_val is not None:
        content = content_val
    tags_val, tgi, _ = _find_kv(args, "--tags")
    if tags_val is not None:
        tags = tags_val
    if "--pinned" in args:
        pinned = True

    # Positional fallback: first remaining token = title, rest = content
    skip = set()
    for name in ("--title", "--content", "--tags"):
        for i, a in enumerate(args):
            if a == name:
                skip.add(i)
                skip.add(i + 1)
            elif a.startswith(name + "="):
                skip.add(i)
    if "--pinned" in args:
        skip.add(args.index("--pinned"))

    positional = [a for i, a in enumerate(args) if i not in skip]
    if not title and positional:
        title = positional[0]
    if not content and len(positional) > 1:
        content = _join_value(positional, 1)

    if not title:
        console.print("[red]Error:[/] title is required. Use --title or positional args.", highlight=False)
        return

    note = store.add_note(title=title, content=content, tags=tags, pinned=pinned)
    _show_note(note, label="Note added")


def cmd_note_list(args: list[str]) -> None:
    pinned_only = "--pinned" in args
    notes = store.list_notes(pinned_only=pinned_only)
    if not notes:
        console.print("[dim]No notes found.[/]")
        return
    _show_notes_table(notes)


def cmd_note_search(args: list[str]) -> None:
    query = " ".join(args).strip()
    if not query:
        console.print("[red]Error:[/] provide a search query.", highlight=False)
        return
    notes = store.search_notes(query)
    if not notes:
        console.print(f"[dim]No notes matching '[/]{query}[/]'.[/]")
        return
    console.print(f"\n[bold cyan]Notes matching '[/]{query}[/bold cyan]' ({len(notes)}):\n")
    _show_notes_table(notes)


def cmd_note_pin(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide note ID.", highlight=False)
        return
    note_id = int(args[0])
    if store.pin_note(note_id):
        console.print(f"[green]Pinned note {note_id}.[/]")
    else:
        console.print(f"[red]Note {note_id} not found.[/]")


def cmd_note_unpin(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide note ID.", highlight=False)
        return
    note_id = int(args[0])
    if store.unpin_note(note_id):
        console.print(f"[green]Unpinned note {note_id}.[/]")
    else:
        console.print(f"[red]Note {note_id} not found.[/]")


def cmd_note_show(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide note ID.", highlight=False)
        return
    note_id = int(args[0])
    note = store.get_note(note_id)
    if not note:
        console.print(f"[red]Note {note_id} not found.[/]")
        return
    _show_note(note)


def cmd_note_delete(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide note ID.", highlight=False)
        return
    note_id = int(args[0])
    if store.delete_note(note_id):
        console.print(f"[green]Deleted note {note_id}.[/]")
    else:
        console.print(f"[red]Note {note_id} not found.[/]")


# ═══════════════════════════════════════════════════════════════════════
# Bookmarks
# ═══════════════════════════════════════════════════════════════════════

def cmd_bookmark_add(args: list[str]) -> None:
    title = ""
    url = ""
    description = ""
    tags = ""

    title_val, _, _ = _find_kv(args, "--title")
    if title_val is not None:
        title = title_val
    url_val, _, _ = _find_kv(args, "--url")
    if url_val is not None:
        url = url_val
    desc_val, _, _ = _find_kv(args, "--description")
    if desc_val is not None:
        description = desc_val
    tags_val, _, _ = _find_kv(args, "--tags")
    if tags_val is not None:
        tags = tags_val

    positional = [a for a in args if not a.startswith("--")]
    if not title and positional:
        title = positional[0]
    if not url and len(positional) > 1:
        url = positional[1]
    if not description and len(positional) > 2:
        description = _join_value(positional, 2)

    if not title or not url:
        console.print("[red]Error:[/] title and url are required.", highlight=False)
        return

    bm = store.add_bookmark(title=title, url=url, description=description, tags=tags)
    console.print(Panel(
        f"[bold]{bm['title']}[/]\n{bm['url']}",
        title="[green]Bookmark added[/]",
        border_style="green",
    ))


def cmd_bookmark_list(args: list[str]) -> None:
    bookmarks = store.list_bookmarks()
    if not bookmarks:
        console.print("[dim]No bookmarks found.[/]")
        return
    table = Table(
        title="Bookmarks",
        box=box.ROUNDED,
        title_style="bold",
        show_lines=True,
    )
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Title", style="bold")
    table.add_column("URL", style="blue")
    table.add_column("Tags", style="magenta")
    table.add_column("Created", style="dim")
    for bm in bookmarks:
        table.add_row(
            str(bm["id"]),
            _truncate(bm["title"], 30),
            _truncate(bm["url"], 40),
            bm.get("tags", ""),
            bm["created_at"][:10],
        )
    console.print(table)


def cmd_bookmark_search(args: list[str]) -> None:
    query = " ".join(args).strip()
    if not query:
        console.print("[red]Error:[/] provide a search query.", highlight=False)
        return
    bookmarks = store.search_bookmarks(query)
    if not bookmarks:
        console.print(f"[dim]No bookmarks matching '{query}'.[/]")
        return
    console.print(f"\n[bold cyan]Bookmarks matching '{query}' ({len(bookmarks)}):[/bold cyan]\n")
    table = Table(box=box.ROUNDED, show_lines=True)
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Title", style="bold")
    table.add_column("URL", style="blue")
    table.add_column("Tags", style="magenta")
    for bm in bookmarks:
        table.add_row(
            str(bm["id"]),
            _truncate(bm["title"], 30),
            _truncate(bm["url"], 40),
            bm.get("tags", ""),
        )
    console.print(table)


def cmd_bookmark_delete(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide bookmark ID.", highlight=False)
        return
    bm_id = int(args[0])
    if store.delete_bookmark(bm_id):
        console.print(f"[green]Deleted bookmark {bm_id}.[/]")
    else:
        console.print(f"[red]Bookmark {bm_id} not found.[/]")


# ═══════════════════════════════════════════════════════════════════════
# Snippets
# ═══════════════════════════════════════════════════════════════════════

def cmd_snippet_add(args: list[str]) -> None:
    title = ""
    code = ""
    language = ""
    tags = ""

    title_val, _, _ = _find_kv(args, "--title")
    if title_val is not None:
        title = title_val
    code_val, _, _ = _find_kv(args, "--code")
    if code_val is not None:
        code = code_val
    lang_val, _, _ = _find_kv(args, "--lang")
    if lang_val is not None:
        language = lang_val
    tags_val, _, _ = _find_kv(args, "--tags")
    if tags_val is not None:
        tags = tags_val

    positional = [a for a in args if not a.startswith("--")]
    if not title and positional:
        title = positional[0]
    if not code and len(positional) > 1:
        code = " ".join(positional[1:])

    if not title:
        console.print("[red]Error:[/] title is required.", highlight=False)
        return

    snippet = store.add_snippet(title=title, code=code, language=language, tags=tags)
    console.print(Panel(
        f"[bold]{snippet['title']}[/]  [dim]({snippet['language']})[/]\n\n{snippet['code']}",
        title="[green]Snippet added[/]",
        border_style="green",
    ))


def cmd_snippet_list(args: list[str]) -> None:
    language = None
    for i, a in enumerate(args):
        if a.startswith("lang:"):
            language = a[5:]
    snippets = store.list_snippets(language=language)
    if not snippets:
        label = f" (lang={language})" if language else ""
        console.print(f"[dim]No snippets found{label}.[/]")
        return
    table = Table(
        title=f"Snippets{' — ' + language if language else ''}",
        box=box.ROUNDED,
        title_style="bold",
        show_lines=True,
    )
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Title", style="bold")
    table.add_column("Language", style="green")
    table.add_column("Code", style="dim")
    table.add_column("Tags", style="magenta")
    table.add_column("Created", style="dim")
    for s in snippets:
        code_preview = _truncate(s["code"].replace("\n", " "), 40)
        table.add_row(
            str(s["id"]),
            _truncate(s["title"], 30),
            s.get("language", "") or "[dim]—[/]",
            code_preview,
            s.get("tags", ""),
            s["created_at"][:10],
        )
    console.print(table)


def cmd_snippet_search(args: list[str]) -> None:
    query = " ".join(args).strip()
    if not query:
        console.print("[red]Error:[/] provide a search query.", highlight=False)
        return
    snippets = store.search_snippets(query)
    if not snippets:
        console.print(f"[dim]No snippets matching '{query}'.[/]")
        return
    console.print(f"\n[bold cyan]Snippets matching '{query}' ({len(snippets)}):[/bold cyan]\n")
    for s in snippets:
        console.print(Panel(
            f"[bold]{s['title']}[/]  [dim]({s['language']})[/]\n\n{s['code'][:200]}",
            title=f"Snippet #{s['id']}",
            border_style="cyan",
        ))


def cmd_snippet_show(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide snippet ID.", highlight=False)
        return
    snippet_id = int(args[0])
    conn_storage = store
    from clipper.db import get_connection
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM snippets WHERE id = ?", (snippet_id,)).fetchone()
    finally:
        conn.close()
    if not row:
        console.print(f"[red]Snippet {snippet_id} not found.[/]")
        return
    s = dict(row)
    console.print(Panel(
        f"[bold]{s['title']}[/]  [dim]({s['language']})[/]\n[dim]Tags: {s['tags']}[/]\n[dim]Created: {s['created_at']}[/]\n\n{s['code']}",
        title=f"Snippet #{s['id']}",
        border_style="cyan",
        padding=(1, 2),
    ))


def cmd_snippet_delete(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide snippet ID.", highlight=False)
        return
    snippet_id = int(args[0])
    if store.delete_snippet(snippet_id):
        console.print(f"[green]Deleted snippet {snippet_id}.[/]")
    else:
        console.print(f"[red]Snippet {snippet_id} not found.[/]")


# ═══════════════════════════════════════════════════════════════════════
# Quick Notes
# ═══════════════════════════════════════════════════════════════════════

def cmd_quick_add(args: list[str]) -> None:
    content = " ".join(args)
    tags = ""
    tags_val, _, _ = _find_kv(args, "--tags")
    if tags_val is not None:
        tags = tags_val
        content = content.replace("--tags", "").replace(tags_val, "").strip()

    if not content:
        console.print("[red]Error:[/] provide content.", highlight=False)
        return

    qn = store.add_quicknote(content=content, tags=tags)
    console.print(Panel(
        qn["content"],
        title=f"[green]Quick note #{qn['id']} added[/]",
        border_style="green",
    ))


def cmd_quick_list(args: list[str]) -> None:
    notes = store.list_quicknotes()
    if not notes:
        console.print("[dim]No quick notes found.[/]")
        return
    table = Table(title="Quick Notes", box=box.ROUNDED, show_lines=True)
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Content")
    table.add_column("Tags", style="magenta")
    table.add_column("Created", style="dim")
    for q in notes:
        table.add_row(str(q["id"]), _truncate(q["content"], 60), q.get("tags", ""), q["created_at"][:16])
    console.print(table)


def cmd_quick_delete(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide quick note ID.", highlight=False)
        return
    qn_id = int(args[0])
    if store.delete_quicknote(qn_id):
        console.print(f"[green]Deleted quick note {qn_id}.[/]")
    else:
        console.print(f"[red]Quick note {qn_id} not found.[/]")


# ═══════════════════════════════════════════════════════════════════════
# Universal search
# ═══════════════════════════════════════════════════════════════════════

def cmd_search(args: list[str]) -> None:
    query = " ".join(args).strip()
    if not query:
        console.print("[red]Error:[/] provide a search query.", highlight=False)
        return

    results = store.universal_search(query)
    total = sum(len(v) for v in results.values())

    console.print(
        Panel(
            f"[bold]Search for: [cyan]{query}[/cyan]  |  [green]{total}[/green] results across all collections[/]",
            title="[bold]Universal Search[/]",
            border_style="cyan",
        )
    )
    console.print()

    if results["notes"]:
        console.print(f"[bold cyan]Notes ({len(results['notes'])}):[/bold cyan]")
        _show_notes_table(results["notes"])
        console.print()

    if results["bookmarks"]:
        console.print(f"[bold cyan]Bookmarks ({len(results['bookmarks'])}):[/bold cyan]")
        table = Table(box=box.SIMPLE_HEAVY)
        table.add_column("ID", style="cyan", width=5)
        table.add_column("Title", style="bold")
        table.add_column("URL", style="blue")
        for bm in results["bookmarks"]:
            table.add_row(str(bm["id"]), _truncate(bm["title"], 30), _truncate(bm["url"], 40))
        console.print(table)
        console.print()

    if results["snippets"]:
        console.print(f"[bold cyan]Snippets ({len(results['snippets'])}):[/bold cyan]")
        table = Table(box=box.SIMPLE_HEAVY)
        table.add_column("ID", style="cyan", width=5)
        table.add_column("Title", style="bold")
        table.add_column("Language", style="green")
        table.add_column("Code", style="dim")
        for s in results["snippets"]:
            table.add_row(
                str(s["id"]),
                _truncate(s["title"], 30),
                s.get("language", ""),
                _truncate(s["code"].replace("\n", " "), 40),
            )
        console.print(table)
        console.print()

    if results["quicknotes"]:
        console.print(f"[bold cyan]Quick Notes ({len(results['quicknotes'])}):[/bold cyan]")
        table = Table(box=box.SIMPLE_HEAVY)
        table.add_column("ID", style="cyan", width=5)
        table.add_column("Content")
        for q in results["quicknotes"]:
            table.add_row(str(q["id"]), _truncate(q["content"], 60))
        console.print(table)


# ═══════════════════════════════════════════════════════════════════════
# Stats dashboard
# ═══════════════════════════════════════════════════════════════════════

def cmd_stats(args: list[str]) -> None:
    stats = store.get_stats()

    overview = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    overview.add_column("Label", style="dim")
    overview.add_column("Count", style="bold")
    overview.add_row("Notes", f"[cyan]{stats['total_notes']}[/]")
    overview.add_row("  Pinned", f"[yellow]{stats['pinned_notes']}[/]")
    overview.add_row("Bookmarks", f"[blue]{stats['total_bookmarks']}[/]")
    overview.add_row("Snippets", f"[green]{stats['total_snippets']}[/]")
    overview.add_row("Quick Notes", f"[magenta]{stats['total_quicknotes']}[/]")
    overview.add_row("-" * 14, "-" * 6)
    overview.add_row("[bold]Total[/bold]", f"[bold white]{stats['total_all']}[/bold white]")

    console.print(Panel(overview, title="[bold]Clipper Dashboard[/]", border_style="cyan", padding=(1, 2)))

    if stats["languages"]:
        lang_table = Table(title="Top Languages", box=box.SIMPLE, show_lines=False)
        lang_table.add_column("Language", style="green")
        lang_table.add_column("Snippets", style="cyan")
        lang_table.add_column("Bar", style="dim")
        max_cnt = stats["languages"][0]["cnt"] if stats["languages"] else 1
        for lang in stats["languages"]:
            bar_len = int((lang["cnt"] / max_cnt) * 20)
            lang_table.add_row(lang["language"], str(lang["cnt"]), "#" * bar_len)
        console.print(lang_table)
        console.print()

    recent_parts = []
    if stats["recent_notes"]:
        recent_parts.append("[bold cyan]Recent Notes:[/bold cyan]\n" + "\n".join(
            f"  [dim]#[/dim]{n['id']} {n['title']} [dim]({n['updated_at'][:10]})[/dim]"
            for n in stats["recent_notes"]
        ))
    if stats["recent_bookmarks"]:
        recent_parts.append("[bold blue]Recent Bookmarks:[/bold blue]\n" + "\n".join(
            f"  [dim]#[/dim]{b['id']} {b['title']} [dim]({b['created_at'][:10]})[/dim]"
            for b in stats["recent_bookmarks"]
        ))
    if stats["recent_snippets"]:
        recent_parts.append("[bold green]Recent Snippets:[/bold green]\n" + "\n".join(
            f"  [dim]#[/dim]{s['id']} {s['title']} [dim]({s['language']})[/dim]"
            for s in stats["recent_snippets"]
        ))
    if recent_parts:
        console.print(Panel("\n\n".join(recent_parts), title="Recent Items", border_style="dim"))


# ═══════════════════════════════════════════════════════════════════════
# Import / Export
# ═══════════════════════════════════════════════════════════════════════

def cmd_export(args: list[str]) -> None:
    data = store.export_all()
    output_path = args[0] if args else "clipper_export.json"
    Path(output_path).write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")
    total = sum(len(v) for k, v in data.items() if k != "exported_at" and k != "version")
    console.print(f"[green]Exported {total} items to [bold]{output_path}[/bold].[/]")


def cmd_import(args: list[str]) -> None:
    if not args:
        console.print("[red]Error:[/] provide a JSON file path.", highlight=False)
        return
    file_path = Path(args[0])
    if not file_path.exists():
        console.print(f"[red]Error:[/] file not found: {file_path}", highlight=False)
        return
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        console.print(f"[red]Error:[/] invalid JSON: {e}", highlight=False)
        return
    counts = store.import_data(data)
    parts = ", ".join(f"{k}: {v}" for k, v in counts.items())
    console.print(f"[green]Imported: {parts}[/]")


# ═══════════════════════════════════════════════════════════════════════
# Shared rendering helpers
# ═══════════════════════════════════════════════════════════════════════

def _show_notes_table(notes: list[dict[str, Any]]) -> None:
    table = Table(box=box.ROUNDED, show_lines=True)
    table.add_column("ID", style="cyan", width=5)
    table.add_column("Title", style="bold")
    table.add_column("Content", style="dim")
    table.add_column("Tags", style="magenta")
    table.add_column("Pin", style="yellow")
    table.add_column("Updated", style="dim")
    for n in notes:
        pin = "📌" if n.get("pinned") else ""
        table.add_row(
            str(n["id"]),
            _truncate(n["title"], 30),
            _truncate(n.get("content", ""), 40),
            n.get("tags", ""),
            pin,
            (n.get("updated_at") or n.get("created_at", ""))[:10],
        )
    console.print(table)


def _show_note(note: dict[str, Any], label: str = "Note") -> None:
    pin = "  📌 [bold yellow]PINNED[/bold yellow]" if note.get("pinned") else ""
    header = (
        f"[bold]{note['title']}[/]{pin}\n"
        f"[dim]ID: {note['id']}  |  Created: {note['created_at'][:10]}  |  Updated: {note['updated_at'][:10]}[/]\n"
        f"[magenta]Tags: {note.get('tags', '(none)')}[/]"
    )
    content = note.get("content", "")
    body = f"{header}\n\n{content}" if content else header
    console.print(Panel(body, title=f"[green]{label}[/]", border_style="green", padding=(1, 2)))


# ═══════════════════════════════════════════════════════════════════════
# Interactive mode
# ═══════════════════════════════════════════════════════════════════════

HELP_TEXT = """[bold cyan]Clipper Interactive Mode[/bold cyan]
[dim]Type 'help' for commands, 'quit' or 'exit' to leave.[/]

Commands:
  [bold]note add --title T --content C [--tags TAG] [--pinned][/]
  [bold]note list [--pinned][/]
  [bold]note search QUERY[/]
  [bold]note show ID[/]
  [bold]note pin ID[/]
  [bold]note unpin ID[/]
  [bold]note delete ID[/]

  [bold]bookmark add --title T --url U [--description D] [--tags TAG][/]
  [bold]bookmark list[/]
  [bold]bookmark search QUERY[/]
  [bold]bookmark delete ID[/]

  [bold]snippet add --title T --code C [--lang LANG] [--tags TAG][/]
  [bold]snippet list [lang:LANG][/]
  [bold]snippet search QUERY[/]
  [bold]snippet show ID[/]
  [bold]snippet delete ID[/]

  [bold]quick CONTENT [--tags TAG][/]
  [bold]quick list[/]
  [bold]quick delete ID[/]

  [bold]search QUERY[/]
  [bold]stats[/]
  [bold]export [file.json][/]
  [bold]import file.json[/]
  [bold]clear[/]
  [bold]help[/]
  [bold]quit[/]
"""


def _dispatch(parts: list[str]) -> None:
    if not parts:
        return

    cmd = parts[0].lower()
    rest = parts[1:]

    if cmd == "help":
        console.print(HELP_TEXT)
    elif cmd == "note":
        _dispatch_note(rest)
    elif cmd == "bookmark":
        _dispatch_bookmark(rest)
    elif cmd == "snippet":
        _dispatch_snippet(rest)
    elif cmd in ("quick", "q"):
        if rest and rest[0] == "list":
            cmd_quick_list(rest[1:])
        elif rest and rest[0] == "delete":
            cmd_quick_delete(rest[1:])
        else:
            cmd_quick_add(rest)
    elif cmd == "search":
        cmd_search(rest)
    elif cmd == "stats":
        cmd_stats(rest)
    elif cmd == "export":
        cmd_export(rest)
    elif cmd == "import":
        cmd_import(rest)
    elif cmd in ("clear", "cls"):
        console.clear()
    elif cmd in ("quit", "exit", "q"):
        raise SystemExit(0)
    else:
        console.print(f"[red]Unknown command:[/] {cmd}. Type 'help' for usage.")


def _dispatch_note(args: list[str]) -> None:
    if not args:
        cmd_note_list([])
        return
    sub = args[0].lower()
    rest = args[1:]
    if sub == "add":
        cmd_note_add(rest)
    elif sub == "list":
        cmd_note_list(rest)
    elif sub == "search":
        cmd_note_search(rest)
    elif sub == "show":
        cmd_note_show(rest)
    elif sub == "pin":
        cmd_note_pin(rest)
    elif sub == "unpin":
        cmd_note_unpin(rest)
    elif sub == "delete":
        cmd_note_delete(rest)
    else:
        console.print(f"[red]Unknown note subcommand:[/] {sub}")


def _dispatch_bookmark(args: list[str]) -> None:
    if not args:
        cmd_bookmark_list([])
        return
    sub = args[0].lower()
    rest = args[1:]
    if sub == "add":
        cmd_bookmark_add(rest)
    elif sub == "list":
        cmd_bookmark_list(rest)
    elif sub == "search":
        cmd_bookmark_search(rest)
    elif sub == "delete":
        cmd_bookmark_delete(rest)
    else:
        console.print(f"[red]Unknown bookmark subcommand:[/] {sub}")


def _dispatch_snippet(args: list[str]) -> None:
    if not args:
        cmd_snippet_list([])
        return
    sub = args[0].lower()
    rest = args[1:]
    if sub == "add":
        cmd_snippet_add(rest)
    elif sub == "list":
        cmd_snippet_list(rest)
    elif sub == "search":
        cmd_snippet_search(rest)
    elif sub == "show":
        cmd_snippet_show(rest)
    elif sub == "delete":
        cmd_snippet_delete(rest)
    else:
        console.print(f"[red]Unknown snippet subcommand:[/] {sub}")


def interactive_mode() -> None:
    banner = Panel(
        "[bold cyan]Clipper[/bold cyan]  [dim]v" + __version__ + "[/]\n[dim]A CLI productivity tool for notes, bookmarks, and snippets[/]\n\n[dim]Type 'help' for commands, 'quit' to exit[/]",
        border_style="cyan",
        padding=(1, 2),
    )
    console.print(banner)
    while True:
        try:
            line = console.input("[bold green]>[/] ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye![/]")
            break
        if not line:
            continue
        parts = line.split()
        try:
            _dispatch(parts)
        except SystemExit:
            console.print("[dim]Goodbye![/]")
            break
        except Exception as e:
            console.print(f"[red]Error:[/] {e}")


# ═══════════════════════════════════════════════════════════════════════
# CLI entry point
# ═══════════════════════════════════════════════════════════════════════

USAGE = """[bold cyan]Clipper[/bold cyan]  [dim]v""" + __version__ + """[/] — CLI productivity tool

[bold]Usage:[/]
  [bold]clip[/]                            Interactive mode
  [bold]clip note add --title T --content C[/]
  [bold]clip note list [--pinned][/]
  [bold]clip note search QUERY[/]
  [bold]clip note show ID[/]
  [bold]clip note pin ID[/]
  [bold]clip note unpin ID[/]
  [bold]clip note delete ID[/]

  [bold]clip bookmark add --title T --url U[/]
  [bold]clip bookmark list[/]
  [bold]clip bookmark search QUERY[/]
  [bold]clip bookmark delete ID[/]

  [bold]clip snippet add --title T --code C [--lang python][/]
  [bold]clip snippet list [lang:python][/]
  [bold]clip snippet search QUERY[/]
  [bold]clip snippet show ID[/]
  [bold]clip snippet delete ID[/]

  [bold]clip quick CONTENT [--tags TAGS][/]
  [bold]clip quick list[/]
  [bold]clip quick delete ID[/]

  [bold]clip search QUERY[/]
  [bold]clip stats[/]
  [bold]clip export [file.json][/]
  [bold]clip import file.json[/]
  [bold]clip --version[/]
  [bold]clip --help[/]
"""


def main() -> None:
    args = sys.argv[1:]

    if not args:
        interactive_mode()
        return

    if args[0] in ("--version", "-v"):
        console.print(f"{__app_name__} v{__version__}")
        return

    if args[0] in ("--help", "-h"):
        console.print(USAGE)
        return

    parts = _parse_args(args)

    cmd = parts[0].lower()
    rest = parts[1:]

    if cmd == "note":
        _dispatch_note(rest)
    elif cmd == "bookmark":
        _dispatch_bookmark(rest)
    elif cmd == "snippet":
        _dispatch_snippet(rest)
    elif cmd in ("quick", "q"):
        if rest and rest[0] == "list":
            cmd_quick_list(rest[1:])
        elif rest and rest[0] == "delete":
            cmd_quick_delete(rest[1:])
        else:
            cmd_quick_add(rest)
    elif cmd == "search":
        cmd_search(rest)
    elif cmd == "stats":
        cmd_stats(rest)
    elif cmd == "export":
        cmd_export(rest)
    elif cmd == "import":
        cmd_import(rest)
    else:
        console.print(f"[red]Unknown command:[/] {cmd}\n")
        console.print("[dim]Run 'clip --help' for usage.[/]")


if __name__ == "__main__":
    main()
