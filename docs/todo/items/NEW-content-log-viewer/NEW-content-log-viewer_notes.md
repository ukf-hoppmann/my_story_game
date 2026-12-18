# NEW-content-log-viewer – Notizen

## Umgesetzt (2026-12-18)

- `tools/content_log_view.py` (nur stdlib; nutzt `log_files` aus
  `tools.llm_log_report`): Kopf je Eintrag, Request mit Rollen-Abschnitten und
  Schema-Kurzzeile (`--schema` für das volle Schema), Rohantwort mit
  ausgepacktem `content` (JSON eingerückt), Reasoning, Usage; generische
  Ausgabe für alle anderen Arten (Strings, JSON-Strings, repr-Strings,
  Listen/Dicts).
- Filter `--run-id/--call-id/--input-id/--request-id/--content-id`, `--kind`
  (mehrfach), `--last`, `--list`; `--max-chars`, `--format markdown`
  (Fences länger als jede Backtick-Folge im Inhalt), `-o`.
- Kaputte Zeilen: Hinweis „Zeile N: kein JSON“ auf stderr, weiter. Fehlende
  Datei: Exitcode 2.
- Test `test_backend_does_not_import_tools` prüft, dass `Backend/src` das Tool
  nicht importiert.
- Doku: Abschnitt in `docs/techdocs/operations/logging.md`.

## Tests

- `python -m pytest tools/tests -q`: 33 passed (davon 14 neu).
- Backend: `cd Backend && python -m pytest -q`: 1358 passed, 111 skipped
  (PostgreSQL-Tests ohne DSN).

Status: Awaiting confirmation.
