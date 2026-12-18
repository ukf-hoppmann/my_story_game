# STORY-019 — Spezifikation

## Zweck

Extraktionsvorschläge eines Zugs werden häufig verworfen (Log vom
2026-12-17: „Nur Akteure können Gegenstände besitzen“, „Eine
Aufenthaltsbeziehung muss auf einen Ort zeigen“, „Bekanntschaften benötigen
zwei Akteure“, Ref-Werte in Namensform, abgeschnittene oder leere
Antworten). Das heutige Log reicht nicht, um die Ursache zu finden. Ziel ist
ein Debug-Log, mit dem Muster gezählt und Prompt, Schema und Freigabe gezielt
nachgeschärft werden können. Verhaltensänderungen an Freigabe, Retry oder
Prompt gehören nicht in diese Story.

## Zwei Dateien (nur Modus `debug`)

| Datei | Default-Pfad | Inhalt |
|---|---|---|
| Analyse | `logs/story-game.debug.jsonl` | IDs, Zähler, Typen, Codes, Längen, Hashes, Handles; **kein** Prompt-, Story- oder Modelltext, keine Namen, keine Ref-Werte aus Modelltext |
| Inhalt | `logs/story-game.content.jsonl` | vollständige Prompt-Nachrichten, Roh-Antwort samt Reasoning, Narration, Spielereingabe, Weltprojektion, Werte unbekannter Refs, Belegzitate |

- Jeder Eintrag der Inhaltsdatei hat eine `content_id`; die Analysedatei
  verweist nur über diese ID darauf. Beide tragen dieselben Korrelationsfelder.
- Im Modus `prod` wird keine der beiden Dateien geschrieben; das normale Log
  bleibt wie heute, ohne Story-Inhalte.
- Konfiguration in `Backend/configs/app.toml` `[logging]`: Pfade und Rotation
  je Datei (Inhalt größer, z. B. 50 MiB × 5). Umgebungsvariablen dürfen wie
  heute überschreiben.
- Kurze Namen werden nicht gehasht (rückrechenbar); Hashes nur über ganze
  Nachrichten bzw. Abschnitte, nie über Namen.

## Aufbau (Baukasten, umgesetzt mit `TASK-075`)

- **Ort:** Der technische Logger liegt unter `Backend/src/story_game/utils/logging/` (Architekturregel 11, Scope `utils`), damit API, Infrastruktur und Composition Root ihn nutzen können, ohne die Schichtregeln zu brechen. Der Adapter des Application-Ports (`RouterDiagnosticsLog`) bleibt in der Infrastruktur.
- **Aufruf in der App:** einheitlich über den Port `DiagnosticsLog` mit drei Kanälen: `record(event)` (Betrieb; `LogEvent` liefert Namen, Stufe und Felder selbst), `trace(step, **sichere_felder)` (Analyse; nur `int`, `float`, `bool`, `None`, `StableId`/`UUID`, `Enum`, `Ident`, `ContentRef` und Tupel/Listen davon; ein normaler `str` ist ein `TypeError`) und `content(kind, **texte) -> ContentRef` (Inhalt).
- **Schreiber (Leaf):** `JsonlFileSink(pfad, max_bytes, backups)` auf Basis von `RotatingFileHandler`, dazu `StdoutSink` (JSON oder Konsole) und `MemorySink` für Tests. Für jede Datei wird dieselbe Klasse mit anderen Parametern instanziiert.
- **Verteiler (Composite):** `LogRouter` ordnet jedem Kanal (`OPERATIONAL`, `ANALYSIS`, `CONTENT`) eine Liste von Schreibern zu, ergänzt `event`, `level`, `timestamp` und die Kontext-IDs (`log_context`), filtert nach Mindest-Level; ein Kanal ohne Schreiber wird verworfen.
- **Profil (Composition Builder):** `build_log_router(settings)`: `prod` = Betrieb → stdout (JSON) + `story-game.log`; `debug` = Betrieb → stdout (Konsole) + Datei, Analyse → Analysedatei, Inhalt → Inhaltsdatei. Das Profil hängt am Logmodus, nicht am Level (TASK-024); im Modus `debug` gilt immer `DEBUG`.
- **Infrastruktur:** Der OpenAI-kompatible Client, `response_fingerprint`, `wire_link` und die 15 Provider-Adapter bekommen denselben `LogRouter` per Konstruktor. Ihre Zeilen (`llm.call`, `llm.response_invalid`, `openai_compatible.link_quantity_dropped`) sind typisierte Events mit unveränderten Namen und Feldern. Roh-Request und -Antwort gehen mit `call_id` in den Inhaltskanal; die Analyse bekommt nur den Verweis per `content_id`. Fremd-Logs (uvicorn, httpx ab WARNING) laufen über die Standardbibliothek in den Betriebskanal.
- structlog wird nicht mehr verwendet; im Code gibt es keine `debug_enabled`-Abfragen.
- **Wächtertest:** `Backend/tests/api/test_log_channel_separation.py` prüft für Zug und Spielstart, dass Marker in Prosa, Eingabe und Figurennamen weder in Betriebs- noch in Analysedatei stehen, jede `content_id` der Analysedatei in der Inhaltsdatei vorkommt und `prod` keine Debug-Datei schreibt.

## Korrelation

- `run_id`, `input_id` (Hintergrund-Zug), Zugnummer und Basis-Revision in
  jeder Zeile eines Zugs; `proposal_id` im Startfluss.
- `call_id` je Modellaufruf, in `llm.call`, `llm.response_invalid` und den
  Inhalts-Einträgen des Aufrufs.
- Modell-Refs (auch Namen) erscheinen in prod-Log und Analysedatei nur als Form (`ref_shape`); der Wert steht nur in der Inhaltsdatei. Gilt auch für `link_quantity_dropped` (`source_ref_shape`, `target_ref_shape`, `call_id`).
- Fehler heute: `ModelCallFailed`, `ProposalRejected` u. a. setzen
  `run_id=None` ausdrücklich und überschreiben damit die Kontext-`run_id`
  (`structlog.contextvars.merge_contextvars`). `None` darf Kontextwerte nicht
  überschreiben.
- httpx-Logger nur ab WARNING (heute dominieren `HTTP Request: …`-Zeilen).

## Felder der Analysedatei (umgesetzt mit `TASK-076`, Zugablauf folgt mit `TASK-078`)

Alle Zeilen laufen über `trace()` bzw. in der Infrastruktur über den
Analysekanal des `LogRouter`; Felder und Beispiele stehen in
`docs/techdocs/operations/logging.md` („Analysezeilen“).

**Prompt (je Modellaufruf):**
- `llm.request_shape` (Client): `call_id`, Modell, `temperature`, `max_tokens`,
  Schemaname und -Hash, je Nachricht Rolle, Zeichen, Token-Schätzung
  (Zeichen / 4, aufgerundet) und Hash (12 Hex-Zeichen SHA-256).
- `prompt_origin` (Application): Paket-ID und -Version, Aufgaben- und
  Direktiven-IDs (nicht passende IDs als Hash), Länge je Abschnitt (System,
  Konfiguration, Welt, Story, Erzählung, Eingabe – je nach Aufruf).
- `turn_projection` (Zug-Extraktion): Handles mit Entitätstyp, Rolle,
  Akteur-Kennzeichen; Links als Tripel `(Handle, Quelle-Handle, Art,
  Ziel-Handle)`; Anzahl Fakten; `truncated`.

**Antwort:** `llm.call` und `llm.response_invalid` wie bisher; zusätzlich
`llm.response_shape` bei Erfolg: bei strukturierter Antwort Schlüssel und Anzahl
Einträge je Feld (Namen zusätzlicher Schlüssel stehen nicht drin, nur ihre
Anzahl), bei Text die Länge.

**Vorschlag:** `proposal_item` je Item und `proposal_summary` (Anzahl je
Bereich). Je Referenz: Form (`handle`, `local`, `name_like`, `other`), aufgelöst
ja/nein, Entitätstyp, Akteur-Kennzeichen, neu/bestehend. Neue Entitäten: Typ,
Anzahl Aliase (Rolle immer `null`, weil die Extraktion keine Rolle vorschlägt
und `CreateEntity` ohne Akteursprofil angelegt wird). Updates: Namen der
geänderten Felder. Links: `quantity`, Länge der Beschreibung. Fakten: Subjekt-Ref,
Länge der Aussage.

**Abgeleitete Prüfungen (Application):**
- unbekannte Ref passt auf Name oder Alias einer Entität der Welt → Handle,
  falls im Kontext; sonst `matched_outside_context`; Anzahl der Treffer;
- neue Entität hat denselben Namen wie eine bestehende → deren Handle bzw.
  `same_name_outside_context`;
- Belegzitat steht wörtlich in der Narration (`evidence_check`);
- in der Narration namentlich erwähnte Handles und Länge der Narration
  (`narration_mentions`).

Vergleiche: Namen ohne Groß-/Kleinschreibung und ohne Randleerzeichen; Belege und
Namensnennungen mit vereinheitlichten Leerzeichen und ohne Groß-/Kleinschreibung.

**Ablehnung:** stabiler Code der verletzten Invariante, verursachendes Item
(Bereich, Index), Art, Typen von Quelle und Ziel, neu/bestehend, Anzahl
mitverworfener Items (umgesetzt mit `TASK-077`, im Betriebskanal).

**Zugablauf (`TASK-078`):** je Schritt (Kontextauswahl, Erzählung, Extraktion,
Freigabe, Zusammenfassung, Commit) eine Zeile mit Dauer und Ergebnis;
Weltkennzahlen (Entitäten je Typ, Links je Art, Fakten).

## Domänen-Codes

`World`-Validierung (`Backend/src/story_game/domain/world.py`) meldet je
Invariante einen stabilen Code (z. B. `LOCATED_IN_TARGET_NOT_LOCATION`,
`LOCATED_IN_DUPLICATE`, `POSSESSES_SOURCE_NOT_ACTOR`,
`POSSESSES_TARGET_NOT_ITEM`, `POSSESSES_DUPLICATE_OWNER`,
`CONTAINS_LOCATION_IN_ITEM`, `MEMBER_OF_TARGET_NOT_FACTION`,
`KNOWS_REQUIRES_ACTORS`, `LINK_UNKNOWN_ENTITY`, `FACT_UNKNOWN_SUBJECT`) und
die ID des betroffenen Objekts (`ValidationError.code`/`subject_id`,
umgesetzt mit `TASK-077`; Liste siehe `docs/techdocs/operations/logging.md`).
Nutzertexte bleiben unverändert.

Die Freigabe ordnet die ID dem Vorschlags-Item zu und loggt in
`proposal_rejected` die textfreien Felder `code`, `area`, `index`,
`link_kind`, `source_kind`, `target_kind`, `source_new`, `target_new` und
`lost_items` im Betriebskanal (umgesetzt mit `TASK-077`). Domänenfehler beim
Zusammenbau einer Operation (Beziehung auf sich selbst, unerlaubte Menge)
sind normale Ablehnungen (`domain_rejection`). Die Initial-Extraktion fing
diese Fehler schon und loggt weiterhin nur `reason`; Code und Item dort sind
nicht Teil von `TASK-077`.

## Schnittstellen und betroffene Dateien

- Port `DiagnosticsLog` (`application/diagnostics.py`): zusätzliche Methode
  für Inhalte, liefert `content_id`; `NullDiagnosticsLog` entsprechend.
- Adapter `infrastructure/diagnostics/structlog_diagnostics.py`,
  `infrastructure/logging_config.py` (zweiter Handler, eigener Logger),
  `infrastructure/configuration/app_config.py`.
- `infrastructure/llm/openai_compatible/client.py` (Roh-Logging in die
  Inhaltsdatei, `call_id`), `response_fingerprint.py`.
- `application/approve_story_turn_changes.py`, `extract_story_turn_changes.py`,
  `play_story_turn.py`, `initial_world_extraction.py` und weitere
  `trace()`-Aufrufer mit Prosa.
- `domain/world.py` und Domänenfehler (Code + ID).
- `tools/llm_log_report.py`, `docs/techdocs/operations/logging.md`.

## Randbedingungen

- Architektur: Domäne und Application importieren keine Infrastruktur; der
  Adapter entscheidet je Profil, was geschrieben wird (TASK-024).
- Adapter wählen keine Spieldaten aus (llm-integration §2); strukturelle
  Ableitungen über die Weltprojektion gehören in die Application.
- Freigabe bleibt unverändert all-or-nothing (story-turn Regel 4); Änderungen
  daran sind Folgearbeit, ebenso `TASK-042`.

## Abnahme

Siehe Abschlusskriterien der Story und ihrer Tasks; insbesondere ein
Wächtertest, der in der Analysedatei eines Fake-Spiels keine Prosa- oder
Namensmarker findet.
