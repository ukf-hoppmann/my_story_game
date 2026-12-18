"""Show the debug content file in a human-readable form.

Reads ``story-game.content.jsonl`` (JSON lines, including its rotated ``.1``,
``.2``, ... files, oldest first) and prints every entry with a header (time,
kind, IDs), prompt messages by role with real line breaks, unpacked and
indented model responses and reasoning as its own section.

The output contains prompts and story text. It is for the owner only and must
not be passed on. The tool only reads.

Usage, from the repository root::

    python -m tools.content_log_view [Backend/logs/story-game.content.jsonl]
    python -m tools.content_log_view --list --run-id <id>
    python -m tools.content_log_view --last 2 --format markdown -o out.md
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path

from tools.llm_log_report import log_files

DEFAULT_LOG = Path("Backend/logs/story-game.content.jsonl")
ID_FIELDS = ("call_id", "run_id", "input_id", "request_id", "content_id")
HEADER_FIELDS = {"event", "level", "timestamp", *ID_FIELDS}
REPR_PATTERN = re.compile(r"[A-Za-z_][\w.]*\(.*=.*\)", re.DOTALL)

SCHEMA_TAG = "Schema: "

# A section is (title, body, is_json).
Section = tuple[str, str, bool]


def read_entries(files: Sequence[Path]) -> Iterator[dict[str, object]]:
    for file in files:
        suffix = "" if len(files) == 1 else f" ({file.name})"
        with file.open(encoding="utf-8", errors="replace") as handle:
            for number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    entry = None
                if not isinstance(entry, dict):
                    print(f"Zeile {number}: kein JSON{suffix}", file=sys.stderr)
                    continue
                yield entry


def indent_repr(text: str) -> str:
    """Indent ``Name(field=..., ...)`` by brackets, keeping quoted strings intact."""

    out: list[str] = []
    depth = 0
    quote = ""
    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < len(text):
                i += 1
                out.append(text[i])
            elif ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
            out.append(ch)
        elif ch in "([{":
            if i + 1 < len(text) and text[i + 1] in ")]}":
                out.append(ch + text[i + 1])
                i += 1
            else:
                depth += 1
                out.append(ch + "\n" + "  " * depth)
        elif ch in ")]}":
            depth = max(depth - 1, 0)
            out.append("\n" + "  " * depth + ch)
        elif ch == ",":
            out.append(",\n" + "  " * depth)
            while i + 1 < len(text) and text[i + 1] == " ":
                i += 1
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def pretty(value: object) -> tuple[str, bool]:
    """Readable text for a value and whether it is JSON."""

    if isinstance(value, str):
        stripped = value.strip()
        if stripped[:1] in "{[":
            try:
                return json.dumps(json.loads(stripped), indent=2, ensure_ascii=False), True
            except json.JSONDecodeError:
                pass
        if REPR_PATTERN.fullmatch(stripped):
            return indent_repr(stripped), False
        return value, False
    if isinstance(value, (dict, list)):
        return json.dumps(value, indent=2, ensure_ascii=False, default=str), True
    return str(value), False


def generic_sections(fields: dict[str, object]) -> list[Section]:
    sections: list[Section] = []
    for name, value in fields.items():
        if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
            for index, item in enumerate(value, start=1):
                body, is_json = pretty(item)
                sections.append((f"{name} {index}/{len(value)}", body, is_json))
        else:
            body, is_json = pretty(value)
            sections.append((name, body, is_json))
    return sections


def request_sections(entry: dict[str, object]) -> list[Section]:
    payload = entry.get("payload")
    if not isinstance(payload, dict):
        return generic_sections({k: v for k, v in entry.items() if k not in HEADER_FIELDS})
    sections: list[Section] = []
    skip = {"messages", "response_format"}
    params = " ".join(f"{k}={v}" for k, v in payload.items() if k not in skip)
    sections.append(("Modell und Parameter", params, False))
    messages = payload.get("messages")
    for message in messages if isinstance(messages, list) else []:
        if not isinstance(message, dict):
            body, is_json = pretty(message)
            sections.append(("message", body, is_json))
            continue
        body, is_json = pretty(message.get("content", ""))
        sections.append((str(message.get("role", "?")), body, is_json))
    schema_info = payload.get("response_format")
    if isinstance(schema_info, dict):
        json_schema = schema_info.get("json_schema")
        json_schema = json_schema if isinstance(json_schema, dict) else {}
        schema = json_schema.get("schema")
        name = json_schema.get("name", schema_info.get("type", "?"))
        dumped = json.dumps(schema, indent=2, ensure_ascii=False)
        sections.append((f"{SCHEMA_TAG}{name}", dumped, True))
    extra = {k: v for k, v in entry.items() if k not in HEADER_FIELDS | {"payload"}}
    return sections + generic_sections(extra)


def response_sections(entry: dict[str, object]) -> list[Section]:
    sections: list[Section] = []
    if "status_code" in entry:
        sections.append(("Status", str(entry["status_code"]), False))
    body = entry.get("body")
    try:
        parsed = json.loads(body) if isinstance(body, str) else body
    except json.JSONDecodeError:
        parsed = None
    choices = parsed.get("choices") if isinstance(parsed, dict) else None
    if not (isinstance(choices, list) and choices and isinstance(choices[0], dict)):
        if body is not None:
            text, is_json = pretty(body)
            sections.append(("body", text, is_json))
    else:
        message = choices[0].get("message")
        message = message if isinstance(message, dict) else {}
        text, is_json = pretty(message.get("content", ""))
        sections.append(("content", text, is_json))
        for key in ("reasoning_content", "reasoning"):
            if message.get(key):
                sections.append(("Reasoning", str(message[key]), False))
                break
        usage = parsed.get("usage") if isinstance(parsed, dict) else None
        if isinstance(usage, dict):
            line = " ".join(f"{k}={v}" for k, v in usage.items() if not isinstance(v, dict))
            sections.append(("Usage", line, False))
    extra = {
        k: v for k, v in entry.items() if k not in HEADER_FIELDS | {"status_code", "body"}
    }
    return sections + generic_sections(extra)


def sections_for(entry: dict[str, object], show_schema: bool = False) -> list[Section]:
    sections = _sections_for(entry)
    if show_schema:
        return sections
    return [
        (f"{t}, {len(b)} Zeichen", "", False) if t.startswith(SCHEMA_TAG) else (t, b, j)
        for t, b, j in sections
    ]


def _sections_for(entry: dict[str, object]) -> list[Section]:
    kind = str(entry.get("event", ""))
    if kind == "openai_compatible.request":
        return request_sections(entry)
    if kind == "openai_compatible.raw_response":
        return response_sections(entry)
    return generic_sections({k: v for k, v in entry.items() if k not in HEADER_FIELDS})


def id_line(entry: dict[str, object]) -> str:
    return " ".join(f"{k}={entry[k]}" for k in ID_FIELDS if entry.get(k) not in (None, ""))


def list_line(entry: dict[str, object]) -> str:
    return f"{entry.get('timestamp', '?')}  {entry.get('event', '?')}  {id_line(entry)}"


def truncate(text: str, limit: int | None) -> str:
    if limit is None or len(text) <= limit:
        return text
    return f"{text[:limit]}\n… [gekürzt, {len(text)} Zeichen]"


def fence(text: str) -> str:
    longest = max((len(m) for m in re.findall(r"`+", text)), default=0)
    ticks = "`" * max(3, longest + 1)
    return f"{ticks}\n{text}\n{ticks}"


def render_text(entry: dict[str, object], limit: int | None, show_schema: bool) -> str:
    lines = [
        "═" * 72,
        f"{entry.get('timestamp', '?')}  {entry.get('event', '?')}  [{entry.get('level', '?')}]",
        id_line(entry),
        "═" * 72,
    ]
    for title, body, _ in sections_for(entry, show_schema):
        if not body and title.startswith(SCHEMA_TAG):
            lines.append(title)
            continue
        lines.append(f"── {title} ──")
        lines.append(truncate(body, limit))
    return "\n".join(lines) + "\n"


def render_markdown(entry: dict[str, object], limit: int | None, show_schema: bool) -> str:
    lines = [f"## {entry.get('event', '?')} · {entry.get('timestamp', '?')}", "", id_line(entry), ""]
    for title, body, _ in sections_for(entry, show_schema):
        if not body and title.startswith(SCHEMA_TAG):
            lines.extend([title, ""])
            continue
        lines.append(f"### {title}")
        lines.append("")
        lines.append(fence(truncate(body, limit)))
        lines.append("")
    return "\n".join(lines) + "\n"


def matches(entry: dict[str, object], arguments: argparse.Namespace) -> bool:
    for field in ID_FIELDS:
        wanted = getattr(arguments, field)
        if wanted is not None and str(entry.get(field)) != wanted:
            return False
    if arguments.kind:
        kind = str(entry.get("event", ""))
        if not any(part in kind for part in arguments.kind):
            return False
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("log", nargs="?", type=Path, default=DEFAULT_LOG)
    for field in ID_FIELDS:
        parser.add_argument(f"--{field.replace('_', '-')}", dest=field, default=None)
    parser.add_argument("--kind", action="append", help="Teilstring der Art, mehrfach erlaubt")
    parser.add_argument("--last", type=int, metavar="N")
    parser.add_argument("--list", action="store_true", help="eine Zeile je Eintrag")
    parser.add_argument("--schema", action="store_true", help="JSON-Schema ausgeben")
    parser.add_argument("--max-chars", type=int, metavar="N", help="Felder kürzen")
    parser.add_argument("--format", choices=("text", "markdown"), default="text")
    parser.add_argument("-o", "--output", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    files = log_files(arguments.log)
    if not files:
        print(f"Keine Inhaltsdatei gefunden: {arguments.log}", file=sys.stderr)
        return 2
    entries = [e for e in read_entries(files) if matches(e, arguments)]
    if arguments.last is not None:
        entries = entries[-arguments.last :] if arguments.last > 0 else []
    if arguments.list:
        text = "".join(list_line(e) + "\n" for e in entries)
    else:
        render = render_markdown if arguments.format == "markdown" else render_text
        text = "".join(render(e, arguments.max_chars, arguments.schema) for e in entries)
    if arguments.output:
        arguments.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
