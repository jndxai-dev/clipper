<div align="center">

# Clipper

**A powerful CLI productivity tool for managing notes, bookmarks, code snippets, and quick notes.**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://opensource.org/licenses/MIT)
[![Rich](https://img.shields.io/badge/built%20with-Rich-cyan.svg)](https://github.com/Textualize/rich)

```
 ██████╗██╗     ██████╗ ███████╗████████╗██████╗  ██████╗ ████████╗███████╗
██╔════╝██║     ██╔══██╗██╔════╝╚══██╔══╝██╔══██╗██╔═══██╗╚══██╔══╝██╔════╝
██║     ██║     ██████╔╝█████╗     ██║   ██████╔╝██║   ██║   ██║   █████╗
██║     ██║     ██╔══██╗██╔══╝     ██║   ██╔══██╗██║   ██║   ██║   ██╔══╝
╚██████╗███████╗██████╔╝███████╗   ██║   ██║  ██║╚██████╔╝   ██║   ███████╗
 ╚═════╝╚══════╝╚═════╝ ╚══════╝   ╚═╝   ╚═╝  ╚═╝ ╚═════╝    ╚═╝   ╚══════╝
```

<!-- ![Screenshot](screenshot.png) -->

</div>

---

## Features

- **Notes** — Full-featured notes with titles, content, tags, and pin support
- **Bookmarks** — Save and organize URLs with descriptions
- **Code Snippets** — Store code with language tags and syntax previews
- **Quick Notes** — Fast capture for fleeting thoughts
- **Universal Search** — Full-text search across all collections (FTS5 powered)
- **Rich Terminal UI** — Beautiful tables, panels, and colors everywhere
- **Interactive Mode** — REPL-style mode when run without arguments
- **Pin System** — Pin important notes to keep them at the top
- **Import/Export** — JSON backup and restore of all data
- **Stats Dashboard** — Visual overview of your collections
- **SQLite Backend** — Fast, reliable, single-file storage
- **Clipboard Ready** — Built-in clipboard integration

## Installation

```bash
# Clone and install in development mode
git clone <repo-url> clipper
cd clipper
pip install -e .
```

## Quick Start

```bash
# Launch interactive mode
clip

# Or use single commands directly
clip note add --title "My First Note" --content "Hello from Clipper!"
clip bookmark add --title "Python" --url "https://python.org"
clip snippet add --title "Hello World" --code "print('Hello, World!')" --lang python
clip quick "Remember to buy milk"
clip stats
```

## Usage

### Notes

```bash
# Add a note
clip note add --title "Meeting Notes" --content "Discuss Q4 roadmap" --tags "work,meeting"

# Pin a note to keep it at the top
clip note pin 1

# List all notes (pinned first)
clip note list
clip note list --pinned

# Search notes
clip note search "meeting"

# Show full note details
clip note show 1

# Delete a note
clip note delete 1
```

### Bookmarks

```bash
# Add a bookmark
clip bookmark add --title "GitHub" --url "https://github.com" --tags "dev,git"

# List bookmarks
clip bookmark list

# Search bookmarks
clip bookmark search "github"

# Delete a bookmark
clip bookmark delete 1
```

### Code Snippets

```bash
# Add a snippet with language tag
clip snippet add --title "Sort Array" --code "arr.sort()" --lang javascript --tags "algorithms"

# List all snippets
clip snippet list

# Filter by language
clip snippet list lang:python

# Show full snippet
clip snippet show 1

# Search snippets
clip snippet search "sort"
```

### Quick Notes

```bash
# Add a quick note
clip quick "Fix the login bug"
clip quick "Buy groceries --tags personal"

# List quick notes
clip quick list

# Delete a quick note
clip quick delete 1
```

### Universal Search

```bash
# Search across ALL collections
clip search "python"
```

### Dashboard

```bash
# View stats with counts, language distribution, and recent items
clip stats
```

### Import / Export

```bash
# Export all data to JSON
clip export my_backup.json

# Import from JSON
clip import my_backup.json
```

### Interactive Mode

```bash
# Launch the interactive REPL
clip
```

## Data Storage

All data is stored in a SQLite database at `~/.clipper/data.db`. The database uses WAL mode for concurrent performance and FTS5 for full-text search.

## Tech Stack

| Component | Technology |
|-----------|------------|
| Language  | Python 3.9+ |
| CLI Framework | Custom (argparse-style) |
| Terminal UI | [Rich](https://github.com/Textualize/rich) |
| Database | SQLite 3 with FTS5 |
| Clipboard | [pyperclip](https://github.com/asweigart/pyperclip) |

## License

MIT License — see [LICENSE](LICENSE) for details.
