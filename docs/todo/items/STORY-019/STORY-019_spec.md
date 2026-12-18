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
- Kurze Namen werden nicht gehasht (rückrechenbar); Hashes nur über lange
  Prompt-Abschnitte.

## Aufbau (Baukasten)

- **Aufruf in der App:** einheitlich über den Port `DiagnosticsLog` mit drei
  Kanälen: `record(event)` (Betrieb), `trace(event)` (Analyse, nur
  typisierte Events mit IDs, Zählern, Codes, Längen, Hashes) und
  `content(kind, **texte) -> content_id` (Inhalt). Events liefern ihren Namen,
  ihre Stufe und ihre Felder selbst; es gibt keine zentrale
  `isinstance`-Kette.
- **Schreiber (Leaf):** eine parametrisierte Klasse `JsonlFileSink(pfad,
  max_bytes, backups)` auf Basis von `RotatingFileHandler`, dazu
  `StdoutSink`. Für jede Datei wird dieselbe Klasse mit anderen Parametern
  instanziiert, kein eigener Schreiber je Datei.
- **Verteiler (Composite):** ordnet jedem Kanal eine Liste von Schreibern zu;
  ein Kanal ohne Schreiber wird verworfen. Davor setzt ein Anreicherer
  Zeitstempel, Stufe und die Korrelationsfelder aus Kontextvariablen.
- **Profil (Composition Builder im Logmodul):** `prod` = Betrieb → stdout +
  Betriebsdatei; `debug` = zusätzlich Analyse → Analysedatei, Inhalt →
  Inhaltsdatei. Das Profil hängt am Logmodus, nicht am Loglevel (TASK-024);
  das Level filtert nur innerhalb eines Kanals.
- **Infrastruktur:** Auch der OpenAI-kompatible Client, `response_fingerprint`
  und `wire_link` melden über den Port (Konstruktor-Injektion), nicht mehr
  direkt über structlog. Fremd-Logs (httpx, uvicorn) laufen über die
  Standardbibliothek in den Betriebskanal; httpx ab WARNING.
- Im Code gibt es keine `debug_enabled`-Abfragen mehr; was geschrieben wird,
  entscheidet allein der zusammengesteckte Graph.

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

## Felder der Analysedatei

**Prompt (je Modellaufruf):** Task, Prompt-Paket-ID und -Version,
Direktiven-IDs, Schemaname und Schema-Hash, Modell, `temperature`,
`max_tokens`, `with_evidence`; je Abschnitt (System, Welt, Story, Eingabe)
Zeichenzahl, Token-Schätzung und Hash. Weltprojektion als Struktur: Handles
mit Entitätstyp, Rolle, Akteur-Kennzeichen; Links als Tripel
`(Quelle-Handle, Art, Ziel-Handle)`; Anzahl Fakten; `truncated`.

**Antwort:** `finish_reason`, Token-Zahlen, Reasoning- und Inhaltslänge,
`think`-Tags (wie `llm.call`), zusätzlich der Struktur-Fingerabdruck
(`response_fingerprint`) auch bei Erfolg: Schlüssel, Anzahl Einträge je Feld.

**Vorschlag (je Item):** Bereich (`new_entities`, `entity_updates`,
`added_links`, `removed_links`, `added_facts`, `removed_facts`, `scene`),
Index, Art; je Ref: Form (`handle` wie `e3`/`f13`, `local` wie `ne1`,
`name_like`, `other`), aufgelöst ja/nein, Entitätstyp, Akteur-Kennzeichen,
neu/bestehend. Neue Entitäten: lokale Ref, Typ, Rolle, Anzahl Aliase.
Updates: Namen der geänderten Felder. Links: `quantity`, Beschreibung
vorhanden/Länge. Fakten: Subjekt-Ref, Länge der Aussage.

**Abgeleitete Prüfungen (Application, Freigabe):**
- unbekannte Ref passt auf Name oder Alias einer bekannten Entität → deren
  Handle (sonst `none`, bei Mehrdeutigkeit Anzahl);
- neue Entität hat denselben Namen wie eine bestehende → deren Handle;
- Belegzitat steht wörtlich in der Narration → ja/nein;
- in der Narration namentlich erwähnte Handles; Länge der Narration.

**Ablehnung:** stabiler Code der verletzten Invariante, verursachendes Item
(Bereich, Index), Art, Typen von Quelle und Ziel, neu/bestehend, Anzahl
mitverworfener Items.

**Zugablauf:** je Schritt (Kontextauswahl, Erzählung, Extraktion, Freigabe,
Zusammenfassung, Commit) eine Zeile mit Dauer und Ergebnis;
Weltkennzahlen (Entitäten je Typ, Links je Art, Fakten).

## Domänen-Codes

`World`-Validierung (`Backend/src/story_game/domain/world.py`) meldet je
Invariante einen stabilen Code (z. B. `LOCATED_IN_TARGET_NOT_LOCATION`,
`LOCATED_IN_DUPLICATE`, `POSSESSES_SOURCE_NOT_ACTOR`,
`POSSESSES_TARGET_NOT_ITEM`, `POSSESSES_DUPLICATE_OWNER`,
`CONTAINS_LOCATION_IN_ITEM`, `MEMBER_OF_TARGET_NOT_FACTION`,
`KNOWS_REQUIRES_ACTORS`, `LINK_UNKNOWN_ENTITY`, `FACT_UNKNOWN_SUBJECT`) und
die ID des betroffenen Objekts. Nutzertexte bleiben unverändert.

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
