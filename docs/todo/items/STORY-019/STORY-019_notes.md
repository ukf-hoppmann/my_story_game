# STORY-019 — Extraktionsfehler im Debug-Modus gezielt auswerten

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. (2026-12-26)
- Next step: Keiner. (2026-12-26)
- Open:
  - Bekannte Lücken ohne eigenen Task: Dauer der Schritte ohne Modellaufruf, Ablehnungen in `tools/llm_log_report` (2026-12-26)
- Decided:
  - Abschluss bestätigt; `TASK-078` abgelehnt und nicht mehr erforderlich, Kriterium 4 nennt den Log-Viewer (Owner, 2026-12-26)
  - Erst Logging schärfen, dann Zuverlässigkeit (Freigabe, Retry, Prompt) als Folgearbeit (2026-12-18)
  - Debug-Modus schreibt zwei Dateien: Analyse ohne Text, Inhalt über `content_id` verknüpft (2026-12-18)
  - Technischer Aufbau von Prompts, Antworten und Beziehungen gehört in die Analysedatei; Details in der Spec (2026-12-18)
  - Abgeleitete Prüfungen liefern nur Ja/Nein oder Handles, keine Namen oder Namens-Hashes (2026-12-18)
  - Logging wird Baukasten: einheitlicher Aufruf in der App, Logmodul steckt je Profil Composites zusammen, geschrieben wird über einen parametrisierten Schreiber; Umbau in `TASK-075`, Details in der Spec (2026-12-18)
  - Das Log vom 2026-12-17 stammt von einem Backend ohne `llm.call`; Update erst am 2026-12-18 (2026-12-18)
  - Modell-Refs (auch Namen) stehen weder im prod-Log noch in der Analysedatei, dort nur ihre Form; der Wert nur in der Inhaltsdatei (`TASK-075`) (2026-12-18)
  - Profil hängt am Logmodus, nicht am Level; structlog entfällt im eigenen Code; Infrastruktur meldet über denselben `LogRouter` wie die Application (2026-12-18)
  - Der Logger-Baukasten liegt in `utils/logging` (Architekturregel 11, vom Owner freigegeben); der Port-Adapter bleibt Infrastruktur (2026-12-18)
  - Reihenfolge `TASK-077` vor `TASK-076`; Domänenfehler beim Zusammenbau der Änderungen werden in `TASK-077` zu sauberen Ablehnungen (2026-12-18)
- References: Spec STORY-019_spec.md; `TASK-074`, `TASK-075`, `TASK-076`, `TASK-077`, `TASK-078`; verwandt `TASK-024`, `TASK-042`, `STORY-021`

State confirmed after entry 2026-12-26 — Backlog bereinigt (16442210d0f9)

## 2026-12-18 — Log-Analyse und Logging-Konzept

### Discussed

- Log vom 2026-12-17: häufigste Fehler sind Domänen-Ablehnungen ganzer Vorschläge (4× „Nur Akteure können Gegenstände besitzen“, 2× „Aufenthaltsbeziehung muss auf einen Ort zeigen“, 1× „Bekanntschaften benötigen zwei Akteure“), einmal zehn verworfene Items wegen Refs in Namensform, je einmal abgeschnittene und leere Extraktionsantwort.
- Schwächen des Logs: `run_id` immer `null` (wird ausdrücklich mit `None` überschrieben), kein Hinweis auf das verursachende Item, keine `call_id`, Ref-Werte (Namen) im prod-Log, viel httpx-Rauschen.
- Optionen: A nur prod-Log erweitern (begrenzt, kein Text erlaubt); B Debug-Modus mit einer Datei inklusive Texten (einfach, aber nicht teilbar); C Debug-Modus mit zwei Dateien, Inhalte getrennt über IDs (Analyse teilbar, Texte bei Bedarf).
- Frage des Eigentümers, ob die Analysedatei allein reicht: ja für Muster und Häufigkeiten, wenn der technische Aufbau von Prompt, Antwort und Beziehungen sowie abgeleitete Prüfungen (Ref passt auf Name eines Handles, Duplikat, Beleg in Narration) dort stehen; die Inhaltsdatei braucht es für die inhaltliche Frage, ob das Modell die Geschichte falsch verstanden hat.

### Decided

- Option C, Begründung des Eigentümers: Log darf ausführlich sein, Prompts und Story-Texte nur in einer getrennten, über IDs verknüpften Datei.
- Technische Teile von Prompts und Beziehungen kommen in die Analysedatei.
- Aufteilung: eine Story unter `EPIC-002` mit fünf Tasks (Korrelation, zwei Dateien, Struktur, Ablehnungscodes, Ablauf und Auswertung).

### Open

- Ob das gelieferte Log vom aktuellen Stand stammt (fehlende `llm.call`-Zeilen).

## 2026-12-18 — Aufbau des Loggings

### Discussed

- Frage des Eigentümers: Ist der Logaufruf immer gleich und schaltet nur das Logmodul je Modus Funktionen zu (Baukasten), oder sind die Funktionen fest verdrahtet?
- Ist-Stand: Die Application ruft einheitlich den Port `DiagnosticsLog` (`record()` für typisierte Events, `trace()` für freie Debug-Felder). Dahinter ist es fest verdrahtet: der Adapter rendert über eine `isinstance`-Kette, der OpenAI-kompatible Client loggt an der Port-Grenze vorbei direkt mit structlog und prüft selbst ein `debug_enabled`-Flag, `logging_config` wählt den Renderer per `if`. Im Modus `debug` schreibt die Logdatei farbige Konsolenausgabe.
- Vorschlag Baukasten: drei Kanäle (Betrieb, Analyse, Inhalt); Events rendern sich selbst; Senken (Datei + Format + Kanalfilter) werden im Composition Root je Profil zusammengesteckt; Korrelation über Kontextvariablen; auch der Client meldet über dieselben Kanäle statt eigener Debug-Schalter.

### Decided

- Noch nichts.

### Open

- Freigabe des Baukasten-Umbaus als Teil von `TASK-075`.

## 2026-12-18 — Baukasten bestätigt

### Discussed

- Bild des Eigentümers: in der App ein einheitlicher Logaufruf; im Logmodul werden abhängig vom Profil verschiedene Composites zusammengesteckt (Wiederverwendbarkeit); geschrieben wird über eine parametrisierte Klasse statt über je einen eigenen Schreiber.
- Abgleich mit dem Vorschlag: deckt sich. Ein Schreiber `JsonlFileSink(pfad, max_bytes, backups)` wird mehrfach instanziiert (Betrieb, Analyse, Inhalt); ein Verteiler (Composite) ordnet Kanäle den Schreibern zu; ein Anreicherer setzt Zeitstempel und Korrelationsfelder; ein Builder im Logmodul baut je Profil den Graphen.
- Präzisierung: Das Profil sollte am Logmodus (`prod`/`debug`) hängen, nicht am Loglevel. Grund: TASK-024 hat den Modus bewusst als eigenen Schalter eingeführt, damit ein falsch gesetztes Level nie Inhalte schreibt. Das Level filtert nur innerhalb eines Kanals.
- Der OpenAI-kompatible Client, `response_fingerprint` und `wire_link` loggen heute direkt mit structlog; sie bekommen den Port per Konstruktor (17 Aufrufstellen, mechanisch).

### Decided

- Baukasten wie oben, Umbau in `TASK-075` (Abschlusskriterium 5 ergänzt).
- Open vom 2026-12-18 (llm.call im alten Log) erledigt: Backend wurde erst heute aktualisiert, das alte Log konnte `llm.call` nicht enthalten.

### Open

- Bestätigung: Profilwahl über den Modus, nicht über das Level.

## 2026-12-18 — Ref-Werte im prod-Log

### Discussed

- Frage des Owners: Ist ein einfacher Name im normalen Log ein Risiko? Anlass: `openai_compatible.link_quantity_dropped` loggte `source_ref`/`target_ref` im Klartext, nachdem `ProposalItemDropped` und `ProposalRejected` bereits auf die Form umgestellt waren (`TASK-074`).
- Abwägung: Mit der neuen `run_id` lässt sich eine Logzeile einem Spiel und damit einem Spieler zuordnen, ein Name wird so personenbezogen. Der Analysewert liegt in der Form (`handle`, `local`, `name_like`, `other`), nicht im Wert. Dazu kommt Einheitlichkeit mit den übrigen Events.

### Decided

- Im prod-Log und in der Analysedatei steht von einer Modell-Ref nur ihre Form; der Wert nur in der Inhaltsdatei (`TASK-075`).
- `link_quantity_dropped` loggt `source_ref_shape`/`target_ref_shape` und die `call_id` des Modellaufrufs (umgesetzt in `TASK-074`).

## 2026-12-18 — TASK-074 abgeschlossen

### Discussed

- `TASK-074` ist auf `main` (Merge `9d02c66`), inklusive `link_quantity_dropped` nur mit Ref-Form und `call_id`.

### Decided

- Owner bestätigt `TASK-074` als abgeschlossen; Eintrag ins Archiv verschoben.

### Open

- Keine neuen Punkte.

## 2026-12-18 — Plan für TASK-075 freigegeben

### Discussed

- Plan mit neun Abschnitten: Kontext-Modul, Schreiber (Leaf), Verteiler (Composite), Builder je Profil, Port und Adapter, Umschalten, Application umstellen, Wächtertest, Doku und Integration. Haltepunkt nach Abschnitt 5, falls eine Sitzung nicht reicht.

### Decided

- Owner gibt den Plan frei; Umsetzung in einer Sonnet-Sitzung.
- Open vom 2026-12-18 (Profilwahl) erledigt: Das Profil hängt am Logmodus; das Level filtert nur innerhalb eines Kanals. Der Owner hat dem Plan, der das festlegt, ohne Einwand zugestimmt.
- structlog wird im eigenen Code nicht mehr verwendet; Kontext über ein eigenes Modul, Schreiben über `RotatingFileHandler`, Fremd-Logs über eine Brücke in den Betriebskanal.
- Infrastruktur (Client, Fingerprint, `wire_link`, Adapter) bekommt den `LogRouter` per Konstruktor; die Application bleibt beim Port `DiagnosticsLog`.
- Betriebszeilen behalten Namen und Felder, damit `tools/llm_log_report` weiter funktioniert.

### Open

- Keine.

## 2026-12-18 — TASK-075 umgesetzt (Branch, nicht gemergt)

### Discussed

- Beim Umsetzen von Abschnitt 1 zeigte sich ein Regelkonflikt: Der Plan ließ `api/request_context.py` und `api/background_turns.py` das Kontext-Modul aus `infrastructure/` importieren; Architekturregel 3 erlaubt der API Infrastruktur-Importe nur im Composition Root. Optionen: injizierter Binder (kleinste Änderung, keine Regeländerung), neutrales Modul außerhalb der Schichten, Ausnahme in Regel 3.

### Decided

- Owner entscheidet: der Logger kommt in einen neutralen Bereich `utils`; der Adapter des Ports bleibt in der Infrastruktur. Regel 11 (Utils) und der Scope `utils` sind vom Owner freigegeben und mit `tests/architecture/test_utils_is_leaf.py` abgesichert.
- Abweichung vom Plan: Die Abschnitte 6 und 7 wurden zusammen umgesetzt, weil die `trace()`-Sperre (nur sichere Werte) die alten `trace()`-Aufrufe mit Prosa sonst sofort gebrochen hätte.
- `LoggingSettings`/`LoggingMode` liegen jetzt in `utils/logging/settings.py`; `resolve_logging_settings` (Datei + Umgebungsvariablen) in `infrastructure/configuration/app_config.py`.
- Im Modus `debug` gilt immer `DEBUG`; Betrieb geht dort als Konsole auf stdout, Analyse und Inhalt nur in ihre Dateien.

### Open

- Kein Lauf gegen echte Modelle und keine PostgreSQL-Tests (kein DSN); Bestätigung und Merge durch den Owner.

## 2026-12-18 — TASK-075 bestätigt und gemergt

### Decided

- Owner bestätigt `TASK-075` als abgeschlossen; Branch wird nach `main` gemergt, Eintrag ins Archiv verschoben.

### Open

- Keine neuen Punkte.

## 2026-12-18 — Pläne für TASK-077 und TASK-076 freigegeben

### Discussed

- Beim Planen gefunden: Domänenfehler beim Zusammenbau einer Änderung (z. B. Beziehung auf sich selbst, unerlaubte Menge) fängt die Freigabe nicht ab; der Zug scheitert mit einer unerwarteten Ausnahme statt mit einer Ablehnung.
- `TASK-077`: Codes und betroffene ID aus der Domäne, Behebung des Fehlers, Zuordnung zum Vorschlags-Item; die Felder sind textfrei und stehen deshalb auch im Betriebslog.
- `TASK-076`: `llm.request_shape`/`llm.response_shape` im Client, Prompt-Herkunft und Abschnittslängen in der Application, Struktur der Weltprojektion, jedes Vorschlags-Item, abgeleitete Prüfungen (Namenstreffer, Duplikat, Beleg in Narration, erwähnte Handles).

### Decided

- Owner gibt beide Pläne frei; Umsetzung nacheinander in Sonnet-Sitzungen, erst `TASK-077`, dann `TASK-076` (beide ändern die Freigabe).
- Der gefundene Fehler wird in `TASK-077` behoben.
- Namensvergleich ohne Groß-/Kleinschreibung und Randleerzeichen; Belegprüfung mit vereinheitlichten Leerzeichen, ohne Groß-/Kleinschreibung; Token-Schätzung Zeichen/4; Hashes 12 Hex-Zeichen nur über ganze Nachrichten bzw. Abschnitte.

### Open

- Keine.

## 2026-12-18 — TASK-077 umgesetzt (Branch, nicht gemergt)

### Discussed

- Umgesetzt nach Plan in drei Commits: `InvariantCode` mit `code`/`subject_id` an `ValidationError`; Domänenfehler beim Zusammenbau (Beziehung auf sich selbst, unerlaubte Menge) sind normale Ablehnungen; die Freigabe merkt sich je ID Bereich und Position und loggt `code`, `area`, `index`, Beziehungsart, Typen, neu/bestehend und `lost_items` in `proposal_rejected`.
- Die Initial-Extraktion (`_build_world`) hatte den Fehler nicht (sie fängt `DomainError` schon); nur ein Test ergänzt.
- Der Update-Pfad (`replace(current, …)`) ist durch den gleichen Fang abgedeckt; ein eigener Test war nicht möglich, weil `CandidateEntityUpdate` doppelte Aliase schon selbst abweist.

### Decided

- `lost_items` zählt die übrigen Items des Vorschlags (ohne das verursachende; ist es unbekannt, alle Items).
- Der strukturelle Wächtertest der Ereignisfelder erlaubt jetzt zusätzlich geschlossene Enums, Zahlen und Flags (kein Freitext).

### Open

- Keine Läufe gegen echte Modelle oder PostgreSQL; Bestätigung und Merge durch den Owner.

## 2026-12-18 — TASK-077 abgeschlossen

### Discussed

- Prüfung des Branches `claude/task-077-domain-codes`: Merge mit `main` ohne Konflikt, 1330 Tests grün. Typen von Quelle und Ziel stehen nur bei Ablehnungen durch neue Beziehungen; die Initial-Extraktion loggt bei Domänen-Ablehnung weiter nur den Grund (möglicher Folgepunkt).

### Decided

- Owner bestätigt `TASK-077`; auf `main` gemergt und archiviert. Nächster Schritt `TASK-076`.

### Open

- Ob die Initial-Extraktion bei Domänen-Ablehnung ebenfalls Code und Item loggen soll.

## 2026-12-18 — TASK-076 umgesetzt (Branch, nicht gemergt)

### Discussed

- Umgesetzt nach Plan in Abschnitten auf `claude/task-076-analysis-log`: Client-Zeilen `llm.request_shape`/`llm.response_shape`; `prompt_origin` in den fünf modellgestützten Aufrufen; Struktur der Weltprojektion (`TurnExtractionProjection` liefert `entity_shapes`, `link_shapes`, `truncated`); `proposal_item`/`proposal_summary` je Item; abgeleitete Prüfungen (Namenstreffer, Namensdublette, Beleg in der Erzählung, erwähnte Handles); Wächtertest um Marker in Namen, Aliasen und Belegen und den Fall „lotta“ erweitert.
- Die Extraktion schlägt keine Rolle vor und `CreateEntity` legt neue Entitäten ohne Akteursprofil an: bei neuen Entitäten stehen `role=null` und `actor=false`. Das passt zu den Ablehnungen „Nur Akteure können Gegenstände besitzen“ und ist ein möglicher Ansatz für Prompt und Schema.

### Decided

- Abweichung vom Plan: Die Belegprüfung läuft als eigene Zeile `evidence_check` in der Extraktion (dort liegt die Erzählung vor), nicht als Feld von `proposal_item`.
- Die Namen zusätzlicher Schlüssel einer Modellantwort stehen nicht in der Analyse, nur ihre Anzahl (`keys_extra_count`), weil sie Modelltext sind.
- `with_evidence` steht zusätzlich in `prompt_origin` der Extraktion.

### Open

- Kein Lauf gegen echte Modelle; Bestätigung und Merge durch den Owner. `TASK-078` baut darauf auf.

## 2026-12-18 — TASK-076 abgeschlossen, Befund Akteursrolle

### Discussed

- Prüfung des Branches `claude/task-076-analysis-log`: keine Texte über `Ident` in der Analysedatei (nur Handles, Bereichs- und Feldnamen), Merge ohne Konflikt, 1358 Tests grün; Release `v0.3.4`.
- Befund aus der Umsetzung, im Code bestätigt: Die Freigabe legt neue Entitäten aus der Zug-Extraktion ohne Akteursprofil an (`CreateEntity` ohne `actor`). Neue Figuren können daher nichts besitzen und niemanden kennen; `possesses_source_not_actor` und `knows_requires_actors` verwerfen dann den ganzen Zug. Wahrscheinlich die Hauptursache der häufigsten Ablehnungen im Log vom 2026-12-17.

### Decided

- Owner bestätigt `TASK-076`; archiviert.
- Owner stimmt einer eigenen Task für den Befund zu: `TASK-081` unter `EPIC-002` (nicht unter dieser Story, weil es um Verhalten geht, nicht um Logging).

### Open

- Keine neuen.

## 2026-12-26 — Backlog bereinigt

### Discussed

- `TASK-078` war erforderlich und ist nicht umgesetzt. Seit `STORY-021` zeigt der Log-Viewer Ablauf, Ergebnis und verworfene Einträge je Zug, nach Code und Bereich gefiltert. Ein zweiter Bericht in `tools/llm_log_report` lohnt nicht.
- Damit die Story schließen kann: `TASK-078` wird `Required for parent: No`, und Kriterium 4 verweist auf den Log-Viewer statt auf `tools/llm_log_report`.
- Open from 2026-12-18 (Initial-Extraktion loggt Ablehnungen ohne Code) resolved: Der Spielstart nutzt seit `TASK-114` dieselbe Freigabe Eintrag für Eintrag.

### Decided

- `TASK-078` ablehnen, Kriterium 4 anpassen, Story abschließen (Owner).

### Open

- Siehe Kopf.
