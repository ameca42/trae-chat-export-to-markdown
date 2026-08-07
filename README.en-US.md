

# Trae Chat History Export Tool (Python)

A script designed to batch extract chat sessions from local workspace databases (`state.vscdb`) of Trae/Trae CN, and generate Markdown files grouped by workspace along with a summary report.

## Features
- Automatically scans the local Trae/Trae CN workspace `storage` directory to collect all `state.vscdb` files.
- Supports pre-filtering candidate database paths from EFU/CSV files (e.g., lists exported from Everything), with automatic fallback to local scanning.
- Parses chat data and outputs it in a directory structure formatted as `workspaceID/session_title.md`.
- Strict filename sanitization: removes invalid characters, collapses whitespace (newlines/tabs), limits length, and avoids Windows reserved names to prevent path invalidation and write failures.
- Generates a summary report: `trae_extraction_report.md`, containing statistics for each workspace.

## Requirements
- Operating System: Windows (default scan paths are based on the Windows user directory).
- Python: 3.8+ (3.10/3.11 recommended).
- Dependencies: Uses only the standard library (`sqlite3`, `json`, `argparse`, `csv`, etc.); no third-party packages required.

## Directory Structure (Example)
```
trae-chat-export-to-markdown/
├─ extract_all_trae_chats.py
├─ trae_extraction_report.md
└─ trae_all_chats/
   ├─ <workspace_ID>/
   │  ├─ <session_title>.md
   │  ├─ <session_title>_1.md
   │  └─ ...
   └─ ...
```

## Usage
1) Basic usage (directly scan local Trae workspace directory)
```
python extract_all_trae_chats.py
```
2) Use EFU/CSV pre-filtering (prioritize exporting from paths found in the file)
```
python extract_all_trae_chats.py --efu "C:\\path\\to\\chat_history.efu"
```
- The script will attempt to automatically recognize `Filename` or `Path` columns in the header; if no header is present, it also supports plain path lists.

Upon completion, you will see output similar to:
```
Starting scan for Trae workspace databases...
Found 8 workspace databases
Processing workspace: 31ecbedaeac68074add25c0a80b83f06 (size: 454656 bytes)
  Extracted 1 session with 12 messages
...
Extraction complete!
- Processed 8 workspaces
- Extracted 6 chat sessions from 5 workspaces
- Generated 6 Markdown files
- Detailed report saved to: trae_extraction_report.md
```

## Output Description
- Session file naming: Uses `session_title.md`. If duplicate names occur, `_1/_2 ...` is automatically appended.
- Session file content: Includes session metadata (session ID, workspace ID, title, creation/update time) along with individual messages (role, timestamp, body).
- Timestamp format: Parsed as milliseconds if > 1e12, otherwise written as-is.
- Images/Multimedia: Currently extracts only "text content" as much as possible. If image URLs are in the message body (e.g., Markdown `![](url)`), they are preserved as-is; the script does not download or embed image files.

## Frequently Asked Questions (FAQ)
1) Why were some sessions not exported?
- The database may not contain matching chat data keys (the script primarily matches keys related to `memento/icube-ai-agent-storage`). If you use a different storage key, please provide feedback or extend the query conditions yourself.

2) Why are some filenames long or contain underscores?
- For Windows file system compatibility, the script will:
  - Replace invalid characters (`<>:"/\|?*` and control characters),
  - Collapse whitespace (including newlines/tabs) into underscores,
  - Limit the maximum length (default 120),
  - Avoid reserved names (`CON/PRN/AUX/NUL/COM*/LPT*`).

3) Why do nested fragments like `# Trae Chat Session ...` appear in the generated Markdown?
- If you pasted export examples or code blocks from other sessions during your chat, the script preserves them verbatim, causing similar paragraphs to appear in the body. This is normal behavior.

## Extension Suggestions (Optional)
- Image saving: Add an option like `--save-media` to download media locally and reference it relatively, facilitating offline viewing.
- Role filtering: Export only specific roles like `user`/`assistant`.
- Content cleaning: Automatically remove repeated "export header fragments" embedded in messages, or collapse excessively long code blocks.

## Developer Guide (Overview)
- Entry file: `extract_all_trae_chats.py`
- Key functions:
  - `get_all_workspace_databases`: Scans local Trae workspace directories.
  - `get_databases_from_efu`: Filters valid `state.vscdb` paths from EFU/CSV files.
  - `parse_single_database`: Reads SQLite and parses chat storage keys.
  - `extract_message_text`: Extracts message text from complex structures as best as possible.
  - `generate_markdown_file`: Generates Markdown for a single session.

If you need custom behavior (e.g., adding parameters, renaming rules, image downloading), feel free to modify the functions above or submit your requirements.
