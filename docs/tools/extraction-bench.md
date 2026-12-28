# Vergleichs-Tool für Extraktionsvarianten

`tools/extraction_bench/` (Aufruf `python -m tools.extraction_bench`, vom
Repository-Root) spielt gespeicherte Zug-Extraktionen gegen das lokale Modell
nach und schreibt textfreie Benchmarks. Damit lässt sich auf **gleicher
Eingabe** messen, welche Variante schneller ist und gleich gute Änderungen
liefert (Anlass: `TASK-083`, Spec: `STORY-020`).

Stand: Varianten **V0** bis **V5** (siehe [Varianten](#varianten)); Messung,
Freigabe-Prüfung, Vergleich und Report sind für alle gleich.

Das Tool ändert weder Spielstände noch das Prompt-Paket. Die Datenbank wird nur
gelesen (schreibgeschützte Verbindung). Das Backend importiert das Tool nicht.

## Schnellstart mit dem Story-Starter

```bash
./story-starter start                      # Postgres muss laufen; LM Studio mit dem Modell starten
./story-starter bench list
./story-starter bench run --last 1 --variants V0,V1 --repeat 1
./story-starter bench report --format markdown -o bench-report.md
```

Der Starter nutzt `.venv`, setzt DSN und LM-Studio-URL selbst (überschreibbar
über `STORY_GAME_POSTGRES_DSN`, `--lmstudio-url`, `STORY_GAME_BENCH_LMSTUDIO_URL`)
und reicht alle Optionen durch. Nicht gleichzeitig spielen und messen. Details:
[Story-Starter](../techdocs/operations/story-starter.md#extraktions-vergleichstool-bench).

## Voraussetzungen

- Backend installiert: `cd Backend && pip install -e .`
- `STORY_GAME_POSTGRES_DSN` gesetzt (oder `--dsn`); Compose stellt Postgres auf
  Port `5433` bereit, z. B. `postgresql://story_game:story_game_dev@localhost:5433/story_game`.
- LM Studio läuft mit dem Extraktionsmodell. Die Basis-URL kommt aus
  `Backend/configs/llm.toml` (`host.docker.internal`); außerhalb von Docker ggf.
  `--lmstudio-url http://localhost:1234/v1`.
- **Nicht gleichzeitig spielen und messen:** LM Studio wird geteilt, die Zeiten
  würden verfälscht.
- Das Spiel läuft im Modus `debug`, damit Inhalts- und Analysedatei existieren
  (`Backend/logs/story-game.content.jsonl`, `…debug.jsonl`).

## Befehle

```bash
python -m tools.extraction_bench list                        # gespeicherte Züge
python -m tools.extraction_bench run --last 5 --variants V0,V1,V2,V3 --repeat 2
python -m tools.extraction_bench run --last 5 --max-tokens 8192
python -m tools.extraction_bench report [--format markdown] [-o report.md]
python -m tools.extraction_bench compare --variants V4,V5 [--bench …] [-o datei.md]
```

- `list`: Zeit, Lauf, Eingabe, Versuch (Inhalts-ID der Extraktions-Anfrage),
  Länge der Erzählung, Basisrevision (aus dem Log oder „–“). Filter `--last N`
  (neueste) oder `--first N` (älteste), `--run-id`, `--input-id`, `--content-id`
  (Anfang der ID genügt). Wird ein Zug im Spiel neu erzeugt, hat er dieselbe
  Lauf- und Eingabe-ID, aber einen neuen Versuch; `--content-id` wählt genau einen.
  Der Bericht nennt je Zug Lauf/Eingabe/Versuch.
- `run`: je Zug × Variante × Wiederholung ein Modellaufruf. `--repeat N`
  (Standard 2), `--variants V0,…` (V0 läuft je Wiederholung zuerst und ist die
  Vergleichsbasis), `--max-tokens` überschreibt das Limit des Spiels,
  `--timeout SEKUNDEN` nur für die Messung die Wartezeit je Modellaufruf aus
  `llm.toml` (z. B. `--timeout 1800` für lange Denkphasen; das Spiel bleibt
  unberührt). `--reasoning none|low|medium|high` sendet bei jedem Modellaufruf
  `reasoning_effort` (bei LM Studio getestet: `none` schaltet das Denken ab);
  `--reasoning-events` (V3 Schritt 1) und `--reasoning-extraction` (Zuordnung:
  V0–V2 und V3 Schritt 2) gehen `--reasoning` vor. Ohne Angabe wird nichts
  gesendet, also wie im Spiel. Die Einstellung ist Teil der Messung wie das
  Limit (eigene Läufe, Bericht z. B. `V2 denken=none`, V3 `denken=none/low`).
  `--matrix` misst je Variante mehrere Denk-Einstellungen in einem Lauf:
  V0–V2 an (wie im Spiel), `none`, `low`; V3 (Ereignisse/Zuordnung) an/an,
  `none/none`, `none/low`, `none/an`. V0 mit Denken läuft zuerst und ist die
  Vergleichsbasis; Gemessenes wird übersprungen. Nicht zusammen mit
  `--reasoning…`. Der Bericht zeigt dann den Abschnitt „Denk-Matrix“: je
  Variante und Einstellung Läufe, gültig, angenommen, Dauer, Denk-Token und die
  Übereinstimmung mit V0 mit Denken (gleich / zu viel / fehlt).
  Modell,
  Temperatur und Limit kommen wie im Spiel aus den gespeicherten
  Modelleinstellungen (Datenbank) und `llm.toml`; Prompts aus dem Prompt-Katalog
  der Datenbank. Bereits gemessene Läufe (Zug, Variante, Wiederholung, Limit)
  werden übersprungen; Abbrechen (Strg+C) ist jederzeit möglich, geschriebene
  Läufe bleiben gültig.
- `report`: je Variante Läufe, Erfolgsquote, Mittelwert und Spannweite von
  Denk-Token und Dauer, Anteil angenommener Ergebnisse, Belege gefunden,
  Größe des Ausschnitts (voll/Namensliste, Namenstreffer), Änderungen je Bereich, Übereinstimmung mit V0 und mit dem Spiel, Referenz-Änderungen außerhalb des Ausschnitts, Ablehnungen;
  je Zug eine Zeile pro Variante. Läufe mit `--max-tokens` stehen getrennt
  (`V0 @8192`). Je Variante steht auch „Englische Texte: m von n“
  ([Kennzahl](#kennzahl-englische-texte)).
- `compare`: schreibt die Vorschläge zweier Varianten zum Lesen nebeneinander
  ([Gegenüberstellung](#gegenüberstellung-compare)).

## Varianten

Alle Varianten liefern dasselbe Antwortschema `turn_changes`, nutzen dasselbe
Modell, dieselbe Temperatur und dasselbe Limit; Handles und Belege folgen
denselben Regeln (V4 und V5 teilen das Schema auf). V0 bis V2 sind ein
Modellaufruf, V3 sind zwei nacheinander, V4 und V5 sind drei gleichzeitige. Es
unterscheiden sich Ausschnitt und Vorgehensweise.

| ID | Weltausschnitt | Prompt |
|---|---|---|
| V0 | wie heute (Extraktions-Ausschnitt des Spiels: `[register]` und Einzelheiten) | Aufgabe `worldstate_extraction` des Prompt-Pakets |
| V1 | wie V0 | [`prompts/v1.md`](../../tools/extraction_bench/prompts/v1.md): erst Ereignisse aus der Erzählung, dann nur dafür die Handles, dann die Antwort |
| V2 | zugeschnitten (unten) | V1 plus [`prompts/v2_zusatz.md`](../../tools/extraction_bench/prompts/v2_zusatz.md) |
| V3 | zweistufig: Register, dann Nachschlagen (unten) | Schritt 1 [`prompts/v3_schritt1.md`](../../tools/extraction_bench/prompts/v3_schritt1.md); Schritt 2 V1 plus [`prompts/v3_schritt2.md`](../../tools/extraction_bench/prompts/v3_schritt2.md) |
| V4 | je Teil nur seine Abschnitte | wie im Spiel mit `[extraction] parts = 3`: die drei Aufgaben `worldstate_extraction_<Teil>`; `duration_s` ist die gemessene Gesamtzeit |
| V5 | wie V4 | wie V4, Anweisungen auf Englisch ([`prompts/en/`](../../tools/extraction_bench/prompts/en)) |

V1 und V2 ersetzen nur den Aufgabentext. Die Prompt-Option `extraction.combined`
und die Direktiven des Pakets bleiben wie im Spiel. Die inhaltlichen Regeln
(Handles, `local_ref`, Beziehungsregeln, Bewegung, Fakten ersetzen, Belege
wörtlich) sind aus dem Spiel-Prompt übernommen; ein Test prüft die Kernsätze.
Geändert ist die Vorgehensweise: der neue Absatz „Vorgehen“ und der Satz, die
Zeilen des Ausschnitts nicht einzeln zu prüfen oder zu begründen.

V1 bis V3 haben das Feld `same_as` im Antwortschema, ihre Prompts erklären es
aber nicht (nur die Feldbeschreibung im Schema); das kann den Vergleich mit V0
beeinflussen.

### V5: V4 auf Englisch

V5 misst nur den Einfluss der Anweisungssprache. Gleich wie V4 sind
Weltausschnitt, Erzählung, Antwortschema, Direktiven und Ablauf. Ersetzt werden
nur die Aufgaben `worldstate_extraction_entities`, `…_relations`, `…_facts` und
die Beschreibung der Option `extraction.combined`. Die Übersetzungen folgen den
deutschen Texten Regel für Regel. Die einzige Ergänzung: alle frei formulierten
Texte (Namen, Beschreibungen, Aliase, Zustände, Profil, Fakten) stehen in der
Sprache der Erzählung, Belege bleiben wörtliche Zitate. Deutsch bleiben die
Beispiele aus der Erzählung und die festen Antwortwörter des Schemas (z. B.
`dauerhaft`, `kulisse`, `männlich`), jeweils auf Englisch erklärt.

**Hinweis bei Abweichung:** Das Tool lädt die Prompts aus der Datenbank, die in
der App geändert werden können. `prompts/en/source.json` hält den Fingerabdruck
der deutschen Texte, aus denen übersetzt wurde (Leerraum zählt nicht). Weichen
die geladenen ab, nennt `run` die betroffenen Aufgaben (`extraction_combined`
steht für die Options-Beschreibung) und läuft weiter. Dann misst V5 nicht mehr
nur die Sprache: erst Übersetzung und Fingerabdruck nachziehen.

### Zuschnitt von V2 (ohne Modell)

`excerpt.py` (`trim_excerpt`) wählt aus dem Extraktions-Ausschnitt des Spiels.
Wozu dieser keine Einzelheiten hat, steht auch hier nur in der Namensliste; der
Abschnitt `[register]` entfällt, die Namensliste ersetzt ihn:

- **voll:** Spielerfigur(en), aktueller Ort (Szene), alle Entitäten, die
  `ResolveMentionedEntities` (nur die Erzählung, ganze Wörter, Labels und Aliase)
  nennt, deren direkte Beziehungen samt der Entität am anderen Ende (eine Stufe)
  und Tatsachen mit einer enthaltenen Entität als Subjekt (Tatsachen ohne Subjekt
  entfallen).
- **Namensliste:** alle übrigen Entitäten als `eN Name` im Abschnitt
  `[other_names]`, ohne Beschreibung, Beziehungen und Tatsachen.

Die Handles bleiben die der vollen Projektion (`e3` ist in jeder Variante
dieselbe Entität). Statt eine zweite Projektion zu bauen, behält das Tool die
fertigen Zeilen der Projektion des Spiels und lässt Nicht-Enthaltenes weg; nur
die Namensliste ist neu. Die Rückübersetzung und die Freigabe-Prüfung laufen
deshalb mit der vollen Projektion.

### Prompt V1 (`prompts/v1.md`)

```text
Prüfe den erzeugten Storytext gegen den bereitgestellten aktuellen WorldState
und schlage ausschließlich Änderungen vor, die in der Erzählung tatsächlich
beobachtbar sind. Die Erzählung ist der Goldstandard. Erfinde nichts aus Genre,
Ton oder typischer Fantasy-Logik und schreibe niemals kanonischen Zustand; alles
bleibt ein unbestätigter Vorschlag. Ändert ein Zug nichts, gib überall leere
Listen zurück.

Vorgehen, in dieser Reihenfolge:

1. Lies zuerst nur die Erzählung und sammle für dich knapp die beobachtbaren
   Ereignisse: wer tut was, wer bewegt sich wohin, wer nimmt oder verliert etwas,
   was entsteht neu, welche Beziehung oder Tatsache ändert sich. Ein Ereignis
   braucht eine Stelle in der Erzählung, die es zeigt.
2. Suche danach nur für diese Ereignisse die betroffenen Einträge im
   Weltausschnitt (Handles) und bestimme die Art der Änderung (neu, ändern,
   Beziehung hinzufügen oder entfernen, Tatsache hinzufügen oder entfernen,
   Szene).
3. Schreibe dann die Antwort.

Gehe den Weltausschnitt nicht Zeile für Zeile durch. Einträge, die die
Erzählung nicht berührt, prüfst und begründest du nicht einzeln; sie bleiben
unverändert und kommen in der Antwort nicht vor.

Bestehende Objekte sprichst du ausschließlich über die Handles an, die im
Weltausschnitt vor jeder Zeile stehen: e für Entitäten, l für Beziehungen, f
für Tatsachen. Erfinde keine Handles und verwende nur solche, die im Ausschnitt
wirklich vorkommen. Für etwas neu Entstandenes vergibst du in new_entities eine
eigene kurze local_ref, die sich von allen Handles unterscheidet. In
source_ref, target_ref, subject_ref und in jedem Eintrag von scene steht
jeweils genau eine einzelne Referenz, entweder ein Handle oder eine local_ref;
kombiniere niemals mehrere.

Bewegt sich jemand, entferne die alte located_in-Beziehung über
removed_links und lege die neue in added_links an. Eine Entität besitzt
immer nur einen aktuellen Aufenthaltsort. Gilt eine Tatsache nach dem Zug nicht
mehr, entferne sie über removed_facts, statt eine widersprechende
danebenzustellen. entity_updates ändert nur Zustände oder Aliase; Art,
Bezeichnung und Beschreibung einer bestehenden Entität bleiben unverändert.

Beziehungsregeln: located_in zeigt immer auf eine location, für verschachtelte
Orte ebenfalls located_in und niemals contains. possesses beginnt bei einem
Charakter und zeigt auf ein item. contains darf nicht auf eine location zeigen.
member_of zeigt auf eine faction. knows verbindet zwei Charaktere.

Verlangt das Schema zu einer Änderung ein evidence-Feld, zitiere dort wörtlich
die Stelle der Erzählung, die diese Änderung zeigt. Gib den Wortlaut exakt
wieder, formuliere ihn nicht um und erfinde ihn nicht. Findest du keine Stelle,
die eine Änderung belegt, gehört die Änderung nicht in den Vorschlag.

Weltregeln, Ziele und Wissen gehören nicht in diese Extraktion.
```

### Zusatz V2 (`prompts/v2_zusatz.md`, wird an V1 angehängt)

```text
Der Weltausschnitt ist zugeschnitten: Volle Einträge stehen nur für die
Spielerfigur, den aktuellen Ort, die in der Erzählung genannten Einträge und
deren direkte Beziehungen. Alle übrigen Entitäten stehen im Abschnitt
[other_names] nur mit Handle und Name; sie sind gültige Handles, du kennst von
ihnen aber nichts weiter. Nutze sie nur, wenn die Erzählung sie eindeutig
betrifft.
```

### Ablauf von V3 (zweistufig, `register.py`, `excerpt.py`)

1. **Schritt 1 (Modell, `step: events`):** Eingabe sind die Erzählung und das
   **Register**: je Entität der vollen Projektion eine Zeile `eN Art Name | Alias; Alias`
   (ohne Beschreibung, Beziehungen, Tatsachen). Antwort im eigenen Schema
   `turn_events`: `events` mit `title` (kurze Bezeichnung), `handles` (Handles
   aus dem Register), `new` (kommt etwas Neues vor) und `evidence` (wörtliches
   Zitat). Modell, Temperatur, Limit und Denkmodus wie die anderen Varianten.
2. **Nachschlagen (ohne Modell):** `trim_excerpt` mit den genannten Handles als
   zusätzlichen Startpunkten: voll sind die Einträge aus Schritt 1, die
   Namenstreffer der Erzählung, Spielerfigur und aktueller Ort, dazu deren
   direkte Beziehungen samt Gegenstück und die Tatsachen zu diesen Einträgen;
   übrige Entitäten stehen als Namensliste (`[other_names]`). Die Handles bleiben
   die der vollen Projektion. Handles, die nicht zu einer Entität des Registers
   gehören (erfunden, `l…`/`f…`), werden ignoriert und gezählt. Einschränkung:
   Zu einem genannten Eintrag, für den der Ausschnitt des Spiels keine
   Einzelheiten gewählt hat, kann das Nachschlagen nichts ergänzen; er bleibt in
   der Namensliste.
3. **Schritt 2 (Modell, `step: extraction`):** Prompt V1 plus `v3_schritt2.md`;
   Eingabe ist der Ausschnitt, dahinter der Abschnitt `[events]` (je Ereignis
   Bezeichnung, Handles, neu ja/nein; ohne Zitat). Antwort im Schema
   `turn_changes`, danach Belege- und Freigabe-Prüfung wie bei den anderen.

Scheitert Schritt 1 (Limit, ungültiges JSON, Transportfehler), ist der Lauf
fehlgeschlagen (`result.error` mit der Fehlerart, nur der Aufruf `events` in
`calls`); es gibt keinen stillen Rückfall auf eine andere Variante. Liefert
Schritt 1 keine Ereignisse, läuft Schritt 2 mit der Meldung „keine Ereignisse“.

Beispiel (synthetisch): Register `e1 character Maren`, `e2 character Bertram | der Wirt`,
`e3 location Wirtshaus`, `e4 location Schwarzwald`, `e5 item Silberschwert`,
`e6 character Ilse`. Erzählung: „Maren nimmt das Brot vom Tisch und grüßt den
Wirt.“ Schritt 1: `[{"title": "Maren nimmt Brot", "handles": ["e1"], "new": true}, {"title": "Maren grüßt den Wirt", "handles": ["e1", "e2"], "new": false}]`.
Ausschnitt für Schritt 2: voll `e1`, `e2`, `e3`, `e5` mit ihren Beziehungen und
der Tatsache zum Wirtshaus; `[other_names]` mit `e4 Schwarzwald` und `e6 Ilse`
(auch wenn Schritt 1 `e6` genannt hätte, siehe Einschränkung oben);
darunter `[events]` mit zwei Zeilen.

### Prompt V3 Schritt 1 (`prompts/v3_schritt1.md`)

```text
Zerlege den erzeugten Storytext in die Ereignisse, die in der Erzählung
tatsächlich beobachtbar sind, und nenne zu jedem Ereignis die betroffenen
Einträge des Registers. Die Erzählung ist der Goldstandard. Erfinde nichts aus
Genre, Ton oder typischer Fantasy-Logik. Du schlägst hier noch keine Änderungen
vor; du sortierst nur, was geschieht und wen es betrifft.

Das Register ist eine Liste aller bekannten Einträge der Welt, eine Zeile je
Eintrag: Handle, Art, Name und gegebenenfalls Aliase nach einem senkrechten
Strich. Mehr weißt du über die Einträge nicht.

Vorgehen:

1. Lies die Erzählung und bilde die Ereignisse: wer tut was, wer bewegt sich
   wohin, wer nimmt, gibt oder verliert etwas, was entsteht oder kommt neu
   hinzu, welche Beziehung oder Tatsache ändert sich. Ein Ereignis braucht
   eine Stelle in der Erzählung, die es zeigt. Reine Stimmung, Gedanken ohne
   Folgen und Wiederholungen von Bekanntem sind keine Ereignisse.
2. Nenne je Ereignis in handles alle Einträge des Registers, die das Ereignis
   betrifft: Handelnde, Beteiligte, Orte, Gegenstände. Erkenne sie auch an
   Aliasen und Umschreibungen („der Alte“, „die Wirtin“, „sie“), wenn der
   Eintrag eindeutig ist. Ist er nicht eindeutig, nenne ihn nicht.
3. Setze new auf true, wenn das Ereignis etwas enthält, das im Register fehlt
   (eine neue Figur, ein neuer Gegenstand, ein neuer Ort); sonst false. Ein
   Ereignis kann zugleich bekannte Handles nennen und new sein.

Verwende ausschließlich Handles, die im Register stehen, genau so geschrieben,
und erfinde keine. Nenne lieber einen Eintrag zu viel als einen zu wenig: Alles,
was du nicht nennst, sieht der nächste Schritt nicht im Detail.

In title steht eine kurze Bezeichnung des Ereignisses (wenige Wörter). In
evidence steht die Stelle der Erzählung, die das Ereignis zeigt, wörtlich
zitiert und nicht umformuliert.

Geschieht nichts Beobachtbares, gib eine leere Liste events zurück.
```

### Zusatz V3 Schritt 2 (`prompts/v3_schritt2.md`, wird an V1 angehängt)

```text
Dies ist der zweite Schritt eines zweistufigen Vorgehens. Ein erster Schritt
hat die Erzählung bereits in Ereignisse zerlegt und die betroffenen Einträge
genannt. Du bekommst diese Ereignisse im Abschnitt [events] am Ende des
Weltausschnitts: je Ereignis eine Zeile mit Bezeichnung, den genannten Handles
und der Angabe, ob etwas Neues vorkommt.

Der Weltausschnitt ist zugeschnitten: Volle Einträge stehen nur für die in
[events] genannten Einträge, die Spielerfigur, den aktuellen Ort, die in der
Erzählung genannten Einträge und deren direkte Beziehungen. Alle übrigen
Entitäten stehen im Abschnitt [other_names] nur mit Handle und Name; sie sind
gültige Handles, du kennst von ihnen aber nichts weiter. Nutze sie nur, wenn
die Erzählung sie eindeutig betrifft.

Gehe die Ereignisse der Reihe nach durch und bestimme für jedes die Änderungen.
Die Ereignisliste ist eine Hilfe, kein Auftrag: Prüfe jedes Ereignis an der
Erzählung, ergänze, was die Liste übersehen hat, und lasse weg, was die
Erzählung nicht trägt. Belege und Regeln gelten unverändert; die Ereignisliste
ist kein Beleg.
```

## Eingabe und Basisrevision

Erzählung, Weltausschnitt-Text, `run_id` und `input_id` kommen aus den
Einträgen `extract_story_turn_changes.request` der Inhaltsdatei (rotierte
Dateien eingeschlossen). Die Basisrevision steht in der Analysezeile
desselben Zugs (`base_revision`, siehe [Logging](../techdocs/operations/logging.md)).
Fehlt sie (ältere Züge), nimmt das Tool die jüngste Revision des Laufs vor dem
Zeitpunkt des Eintrags; der Report markiert das mit `*`. Zur Kontrolle vergleicht
das Tool den nachgebauten Weltausschnitt mit dem im Log (`world_matches_log`).

Ausschnitt und Projektion baut das Tool mit den Klassen des Spiels
(`SelectExtractionExcerpt`, `extraction_projection`, Prompt-Auflösung,
`build_request`/`parse_response` des Wire-Schemas) aus der Welt der Revision,
der Erzählung und den gesteuerten Figuren des Mitglieds. Züge aus älteren Logs
haben einen anderen Weltausschnitt; die Meldung dazu ist dann richtig.

## Dateien

`Backend/logs/bench/bench.jsonl` (Pfad: `--bench`) – eine Zeile je Lauf, **nie
Text**; `bench.content.jsonl` daneben – Prompts, Antworten, Denken, verknüpft
über `bench_id`. Beide sind lokal und nicht im Repository.

Felder von `bench.jsonl`:

| Feld | Inhalt |
|---|---|
| `bench_id`, `session`, `timestamp` | Lauf-ID (Verknüpfung zur Inhaltsdatei), Aufruf von `run`, Zeit |
| `run_id`, `input_id`, `source_content_id` | der Zug (und der Eintrag in der Inhaltsdatei des Spiels) |
| `variant`, `repeat`, `limit_override` | Variante, Wiederholung, Wert von `--max-tokens` (`null` = wie im Spiel) |
| `reasoning_override` | Denk-Einstellung aus `--reasoning…` (`null` = wie im Spiel; V3 mit verschiedenen Schritten `events/zuordnung`, z. B. `none/low`, `an` = ohne Angabe, also wie im Spiel) |
| `generation` | `provider`, `model`, `temperature`, `max_tokens` (wirksam) |
| `turn` | `narration_chars`, `base_revision`, `base_revision_estimated`, `world_matches_log`, `game_reference` (Zug im Spiel festgeschrieben) |
| `excerpt` | `entities`, `links`, `facts` (voll im Ausschnitt), `name_list` (nur als Name: Register bzw. Namensliste), `truncated`, `name_hits` (Namenstreffer in der Erzählung) |
| `two_step` | nur V3: `events`, `new_events`, `handles` (genannt), `unknown_handles`, `register_entries` |
| `calls` | je Modellaufruf (V3: `events`, `extraction`): `step`, `duration_s`, `prompt_tokens`, `completion_tokens`, `reasoning_tokens`, `finish_reason`, `error_kind`, `http_status`, `reasoning` (Messung wie `llm.reasoning_shape`), `reasoning_effort` (gesendeter Wert oder `null`) |
| `duration_s` | Summe der Aufrufe (Denk-Token: Summe über `calls`) |
| `result` | `valid`, `error`, `changes_by_area`, `language` (`texts`, `english`), `evidence` (`items`, `with_evidence`, `found`), `approved`, `rejection` (Code der Freigabe-Prüfung) |
| `agreement` | `with_v0` (gegen V0 **ohne** Denk-Einstellung, also mit Denken wie im Spiel; gleiches Limit bevorzugt, sonst ein V0 mit anderem Limit; auch V0 mit Denk-Einstellung wird so verglichen), `with_game` (je `same`, `only_variant`, `only_reference`), `reference_outside_excerpt` (Referenz-Änderungen mit Handles, die die Variante nicht voll sah; Einträge, die nur im Register oder in der Namensliste stehen, zählen dazu) |
| `changes` | die Änderungen als Tupel `[Bereich, Art, [Handles], neu]` |

Beispielzeile (synthetisch, gekürzt):

```json
{"event": "bench.run", "bench_id": "c3f4de23051d41e580f2784a3e06154e", "run_id": "1111…", "input_id": "2222…", "variant": "V0", "repeat": 1, "limit_override": null, "generation": {"provider": "lmstudio", "model": "fake-model", "temperature": 0.3, "max_tokens": 8192}, "turn": {"narration_chars": 63, "base_revision": 1, "base_revision_estimated": false, "world_matches_log": true, "game_reference": true}, "excerpt": {"entities": 4, "links": 3, "facts": 1, "truncated": false, "name_hits": 2, "name_list": 1}, "calls": [{"step": "extraction", "duration_s": 0.0, "prompt_tokens": 1800, "completion_tokens": 900, "reasoning_tokens": 700, "finish_reason": "stop", "error_kind": null, "http_status": 200}], "duration_s": 0.0, "result": {"valid": true, "error": null, "changes_by_area": {"new_entities": 1, "added_links": 1}, "evidence": {"items": 2, "with_evidence": 2, "found": 2}, "approved": true, "rejection": null}, "agreement": {"with_v0": null, "with_game": {"same": 2, "only_variant": 0, "only_reference": 0}, "reference_outside_excerpt": 0}, "changes": [["new_entities", "item", [], true], ["added_links", "possesses", ["e1", "+item"], true]]}
```

## Übereinstimmung ohne Text

Eine Änderung ist ein Tupel aus Bereich, Art (Entitäts- bzw. Beziehungsart),
Handles und „neu“. Neue Fakten tragen als Art ihre Lebensdauer: `fact`
(dauerhaft), `fact_scene` (Szene) oder `fact_momentary` (momentan). Momentanes
speichert das Spiel nicht; es erscheint nur im Vorschlag. Szenen-Fakten, die beim
Szenenwechsel automatisch ablaufen, sind keine Änderung des Modells und zählen
nicht als `removed_facts`. Neue Einträge heißen `+<Art>`, Einträge außerhalb der
Projektion `x<Kürzel>`. Verglichen wird als Mehrfachmenge. Der Vorschlag ist das
Modellergebnis; die **Referenz „Spiel“** ist der Unterschied zwischen der Welt
der Basisrevision und der Folgerevision des festgeschriebenen Zugs (die
freigegebenen Änderungen selbst werden nicht gespeichert). Ohne festgeschriebenen
Zug ist `with_game` leer; `run` nennt dann den Grund (Eingabe im Spiel nicht
festgeschrieben oder auf einer anderen Revision festgeschrieben). Eine wiederholte, unveränderte Szene zählt nicht als
Änderung. Grenzen: Texte von Fakten und Beschreibungen werden nicht verglichen,
und eine Aktualisierung, die nichts ändert, erscheint nur im Vorschlag.

## Kennzahl „englische Texte“

Je Lauf zählt das Tool für alle Varianten die frei formulierten Texte des
Vorschlags und wie viele davon englisch aussehen (`result.language`). Gezählt
werden Namen, Beschreibungen, Aliase, Zustände, Profiltexte,
Beziehungsbeschreibungen und Fakten; Belege und feste Antwortwörter nicht. Es ist
eine **Näherung**: Ein Text gilt als englisch, wenn er ein eindeutig englisches
Funktionswort enthält (`language.py`; Wörter wie „in“, „war“, „die“ fehlen
absichtlich). Einzelne englische Wörter ohne Funktionswort („sleeping“) erkennt
sie nicht; die Gegenüberstellung bleibt dafür nötig. Ältere Zeilen ohne das Feld
zeigt der Report als „–“.

## Gegenüberstellung (`compare`)

```bash
./story-starter bench compare --variants V4,V5
```

Liest `bench.jsonl` und `bench.content.jsonl` und schreibt Markdown (Standard:
`compare-V4-V5.md` neben der Benchmark-Datei, also unter `Backend/logs/bench/`,
von Git ignoriert). Je Zug und Wiederholung stehen die Erzählung und je Bereich
eine Tabelle mit beiden Varianten: `=` gleich, `≠` beide, aber verschieden, `◀`
nur links, `▶` nur rechts. Handles stehen mit dem Namen aus dem Weltausschnitt.
Fehlgeschlagene Läufe stehen mit Fehlerart da, fehlende als „nicht gemessen“.
Die Zuordnung der Zeilen ist einfach (gleicher Text, sonst gleiches Objekt); ein
umbenannter neuer Eintrag erscheint als `◀` und `▶`.

**Die Datei enthält Spieltexte.** Nicht weitergeben oder einchecken.

Warum lesen statt nur zählen: Der Report vergleicht keine Texte, und
„Übereinstimmung mit Spiel“ bevorzugt Deutsch, weil deutsche Prompts diese
Referenz erzeugt haben.

## Messung Englisch gegen Deutsch (V4 gegen V5)

LM Studio mit dem Extraktionsmodell starten, nicht gleichzeitig spielen:

```bash
./story-starter bench run --last 10 --variants V4,V5 --repeat 3
```

```bash
./story-starter bench report --format markdown -o Backend/logs/bench/report.md
```

```bash
./story-starter bench compare --variants V4,V5
```

**Entscheidungsregel (vorab festgelegt):** Englisch gewinnt nur, wenn V5 nicht
mehr ungültige Ergebnisse oder verworfene Einträge hat als V4, praktisch keine
englischen Texte liefert und in der Gegenüberstellung erkennbar besser ist. Bei
Gleichstand bleibt es bei Deutsch. Eine Übernahme ins Spiel wäre ein eigener
Schritt.

## Erster echter Lauf (für den Owner)

1. Compose-Postgres starten (Port `5433`) und das DSN setzen; die
   Standard-Zugangsdaten stehen in `compose.yaml`:
   ```bash
   export STORY_GAME_POSTGRES_DSN=postgresql://story_game:story_game_dev@localhost:5433/story_game
   ```
2. LM Studio mit dem Extraktionsmodell starten. Außerhalb von Docker ggf.
   `--lmstudio-url http://localhost:1234/v1` an `run` anhängen.
3. **Das Spiel nicht parallel benutzen**, sonst verfälscht die gemeinsame
   Modell-Auslastung die Zeiten.
4. Vom Repository-Root:
   ```bash
   python -m tools.extraction_bench list
   python -m tools.extraction_bench run --last 3 --variants V0,V1,V2,V3 --repeat 2
   python -m tools.extraction_bench run --last 3 --variants V0,V1,V2,V3 --repeat 2 --max-tokens 8192
   python -m tools.extraction_bench report --format markdown -o bench-report.md
   ```
   Der zweite Befehl misst mit dem Limit 8192 und steht im Report getrennt
   (`V0 @8192`). Abbrechen mit Strg+C ist jederzeit möglich; ein erneuter
   Aufruf setzt fort. Die Texte stehen nur in `Backend/logs/bench/bench.content.jsonl`.
5. Nicht erprobt gegen echtes LM Studio und die echte Datenbank: tritt etwas
   Unerwartetes auf (Fehlerart in `result.error`), den Report und die Zeile aus
   `bench.jsonl` mitbringen, nicht von Hand korrigieren.

## Tests

`python -m pytest tools/tests -q` (Doppel für Modell und Snapshot-Leser, kein
echtes Modell, keine echte Datenbank; Wächtertest: keine Texte in `bench.jsonl`).
