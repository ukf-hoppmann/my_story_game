# STORY-018 — Bildmodell, LoRAs und Bildprompt vom Admin steuern

## State

- Goal/Status: Abgeschlossen, vom Owner bestätigt. (2026-12-26)
- Next step: Keiner; `TASK-071` und `TASK-072` laufen unter `STORY-012` weiter. (2026-12-26)
- Open: Nichts. (2026-12-26)
- Decided:
  - Abschluss bestätigt; `TASK-071` und `TASK-072` gehören jetzt zu `STORY-012` (Owner, 2026-12-26)
  - Nur der Admin legt Bildmodell und LoRAs fest; Spieler wählen nichts (2026-12-17)
  - Katalog liegt in der Datenbank, Quelle ist eine lokale, nie eingecheckte TOML-Datei, die der Admin hochlädt; Modal wird nicht abgefragt (2026-12-17)
  - Gemeinsame Datei mit `image_refiner` für alle Modelle und LoRAs; das Story-Game liest nur Bildmodelle mit Adapter Modal und Bild-LoRAs (2026-12-17)
  - Lose Kopplung über Daten und einen Composite statt einer Fabrik je Modell; Aufruf bleibt `GenerateSceneImage.apply(job)` (2026-12-17)
  - Prompt-Stile `TAGS` und `SENTENCES` je Modell; Aufgaben im Prompt-Paket, damit sie im Admin-UI versionierbar sind (2026-12-17)
  - Zusatz-Prompt und Einschränkungen als Admin-Direktiven, Bildstil je Genre als neuer Eintragstyp `image_style`; alles geht an die LLM, die den Bildprompt schreibt (2026-12-17)
  - Refine ist Admin-Entscheidung (an/aus, Modell, Stärke), Standard aus; kein Schalter für Spieler (2026-12-17)
  - Bis zu 6 LoRAs je Bild, im Admin änderbar (1 bis 10); Trigger-Wörter stehen im Hauptprompt (2026-12-17)
  - Kein Löschen in dieser Story (Regel 10); eigener Task `TASK-071` (2026-12-17)
  - LLM-Auswahl der LoRAs später (`TASK-072`), Rahmen ist vorbereitet (2026-12-17)
  - Reihenfolge: Umbau zuerst, dann Katalog, Prompt-Paket, Einstellung, Erzeugung, Frontend, Integration (2026-12-17)
  - Gewichtsgrenzen nur dort, wo die Beschreibungen sie nennen; sonst 0 bis 2 (2026-12-17)
  - `TASK-040` geprüft und abgelehnt (abgedeckt); `TASK-041` an die neue Steuerung angepasst (2026-12-17)
  - Direktiven `image_additions` und `image_restrictions` starten leer; Direktiven dürfen leer sein (nur Aufgaben, Optionen und Bildstil nicht) (2026-12-17)
  - Negativ-Prompts liegen in der Admin-Einstellung und wirken nur bei Modellen mit Standard-Guidance über 0 (2026-12-17)
- References: Spec STORY-018_spec.md; Tasks TASK-064, TASK-065, TASK-066, TASK-067, TASK-068, TASK-069, TASK-070, TASK-071, TASK-072; verwandt: STORY-012, TASK-040, TASK-041, STORY-013; Code image_refiner (cloud/lora.py, generator/server.py, src/refiner/modules/models/loras.py)

State confirmed after entry 2026-12-26 — Backlog bereinigt (6bd85533b5c4)

## 2026-12-17 — Themenplan

### Discussed

- Zugriff auf die Modellwahl heute
- Quelle und Ablage des Katalogs
- Lose Kopplung und Composite
- Prompt-Stile, Anweisungen und Genre-Stil
- Refine
- LoRAs: Zuordnung, Trigger-Wörter, Maximum, spätere LLM-Auswahl
- Zuschnitt und Folgearbeit

### Decided

- Reihenfolge der Themen wie in der Liste

### Open

- Keine.

## 2026-12-17 — Zugriff und Katalog

### Discussed

- Heute kann jeder Spieler Bildmodell, Refine und Stärke wählen (`SceneArt.tsx`, keine `require_admin`-Prüfung an den Szenenbild-Endpunkten); die Modellliste kommt von Modal (`GET /models`).
- Die Modelle stehen in der Modellkatalog-Datei des Owners (lokal, nie einchecken); die LoRAs mit Beschreibungen in einer Markdown-Übersicht. Beides wird zu einer TOML zusammengeführt, die auch `image_refiner` liest (alle Modelle, auch Video und LLM).
- Optionen für die Ablage: (a) live von Modal, (b) Datei auf dem Server, (c) Datenbank mit Import per Upload. (a) kostet Rechenzeit und trägt keine Beschreibungen, (b) braucht die Datei im Deployment.
- Das Format `loras: [{file, weight}]` und die Filterung nach Art auf Modal stammen aus `image_refiner` (`generator/server.py`, `cloud/lora.py`).

### Decided

- Nur der Admin legt Bildmodell und LoRAs fest; Spieler wählen nichts (Owner).
- Katalog in der Datenbank, Import durch Upload der lokalen Datei im Admin; die Datei bleibt außerhalb von Git, Tests nutzen erfundene Fixtures (Owner, Empfehlung übernommen).
- Importiert werden nur Bildmodelle mit Adapter `modal` und Bild-LoRAs; der Rest bleibt für `image_refiner` in der Datei.
- Gewichtsgrenzen als eigene Felder `min_strength`/`max_strength`, nur mit echten Werten aus den Beschreibungen gefüllt; fehlt etwas, gilt 0 bis 2 (Modal erlaubt -2 bis 2).

### Open

- Offen aus früherem Austausch (Zuordnung „Passt zu“ oder Art) ist erledigt: die Datei trägt je LoRA eine ausdrückliche Modellliste `models`.

## 2026-12-17 — Lose Kopplung und Composite

### Discussed

- Heute lose an den Rändern (Ports), aber `GenerateSceneImage` verdrahtet Reihenfolge und Verzweigung; die Prompt-Art hängt am Refine-Schalter.
- Der Owner möchte Teile austauschbar, hinter einer einfachen Fassade, vermutlich mit Fabrik. Fabrik je Modell wäre kombinatorisch (Regel 4); der bestehende Top-Level Composite ist bereits die einfache Fassade (Regel 1, 9).
- Der Owner wünscht ein eigenes Bildmodul, Modelle mit eigenen System-Prompts.

### Decided

- Modelle unterscheiden sich in Daten (`prompt_style`, `lora_kind`); Ablauf = ein Composite mit Leaves; Austausch an Ports (Renderer, Prompt-Schreiber, Parser) und über den Prompt-Stil. Der Composition Builder verdrahtet nur.
- Umbau ohne Verhaltensänderung kommt zuerst (Task `TASK-064`), Features danach als Leaves und Daten.

### Open

- Keine.

## 2026-12-17 — Prompt-Stile, Anweisungen und Genre

### Discussed

- Zwei Stile: SDXL mit kurzen Begriffen als Liste, Qwen/Krea 2/MiniMax mit ausführlichen Sätzen. Der Katalog nennt `style.sdxl`, `style.qwen-image`, `style.z-image-turbo`; die Aufgabe `scene_image_prompt_compact` ist heute nur die Kürzung des ausführlichen Prompts.
- Zusatz-Prompt („integriere einen Labrador“): als Anweisung an die Prompt-LLM statt blind angehängter Text, damit sie im Stil des Modells formuliert; Admin kann auch einschränken („nur Personen über 30“) und so Sicherheit einbauen.
- Genre-Zusatz: das Genre ist schon eine Kategorie im Prompt-Paket (`genre`: dark_fantasy, fantasy, science_fiction, steam_punk). Es gibt `[[directives]]` (Direktiven je Aufgabe) und `option`-Einträge mit einem Text.
- Optionen für den Genre-Stil: (1) neues Feld je Option als eigener Eintragstyp `image_style`, (2) Direktive je Genre, (3) feste Liste in der App. (2) hätte keine Bedingung nach Genre, (3) wäre nicht admin-pflegbar.

### Decided

- Aufgabe `scene_image_prompt_tags` für TAGS, `scene_image_prompt` für SENTENCES, Kürzung bleibt für Refine bei SENTENCES.
- Zusatz-Prompt und Einschränkungen als Direktiven `image_additions` und `image_restrictions` im Prompt-Paket (versioniert, im Admin editierbar); sie gehen mit Genre-Stil an die LLM, die den Bildprompt schreibt. Reihenfolge fest: Einschränkungen, Zusatz, Genre-Stil.
- Genre-Stil als Eintragstyp `image_style` (Option 1), folgt dem Lebenszyklus der Option (Archivieren behält, Löschen entfernt).
- Startwerte: Einschränkung „nur eindeutig Erwachsene, keine realen Personen“ (Admin ändert, z. B. 30 plus); Zusatz-Prompt „keine zusätzlichen Wünsche“ (Text darf nicht leer sein).

### Open

- Ob Einschränkungen zusätzlich als Negativ-Prompt an den Renderer gehen: als Admin-Feld vorgesehen, Wirkung hängt vom Modell ab.

## 2026-12-17 — Refine

### Discussed

- Refine ist eine zweite Stufe: das Hauptbild geht mit `refine_model` (SDXL-Checkpoint), kurzem Prompt und `image_strength = 1 - Stärke` erneut an `/generate` (Bild zu Bild); Stärke 0.1 bis 0.8; kostet einen zweiten GPU-Aufruf.
- Bei den neuen Modellen entfällt der Bedarf meistens; der Owner möchte, dass der Admin entscheidet, ob und mit welchem Modell verfeinert wird.

### Decided

- Refine (an/aus, Modell aus Katalog mit Fähigkeit `sdxl_refine`, Stärke) gehört zur Admin-Einstellung, Standard aus; Spieler haben keinen Schalter. Refine-Prompt: bei TAGS der Hauptprompt ohne Trigger-Wörter, bei SENTENCES die Kürzung wie bisher.

### Open

- Keine.

## 2026-12-17 — LoRAs

### Discussed

- Bis zu 6 LoRAs je Bild, konfigurierbar; `image_refiner` zählt feste Lauf-LoRAs mit.
- Trigger-Wörter müssen im Prompt stehen, damit eine LoRA wirkt; in der Satzform wirkt das Voranstellen als Satz („w1, w2. …“). Genauere Einbettung kann später die LLM.
- Das Flag „Sensibel“ kommt aus `image_refiner` (nur freigegeben sichtbar); die Datei bleibt gemeinsam, das Story-Game zeigt es nur an.
- Spätere LLM-Auswahl: Kandidaten (Name, Kurzbeschreibung, Hinweise) an die LLM, Auswahl gegen den Katalog validieren; Vorlage `lora_assistant.py` und `series/loras.py` in `image_refiner`.

### Decided

- `max_loras` Standard 6, im Admin 1 bis 10; Trigger-Wörter im Hauptprompt, nicht im Refine-Prompt.
- Für die LLM-Auswahl wird nichts verbaut: `assistant_notes` im Katalog, Plan mit `loras`, eigener Task `TASK-072` mit Port `ImageLoraSelector`.

### Open

- Keine.

## 2026-12-17 — Zuschnitt und Folgearbeit

### Discussed

- Neun Tasks: sieben Pflicht (Umbau, Katalog, Einstellung, Prompt-Paket, Erzeugung, Frontend, Integration) und zwei optional (Lebenszyklus, LLM-Auswahl). Specs alle mit gemeinsamem Vertrag, damit sie am Stück umsetzbar sind.
- `TASK-040` überschneidet sich fast ganz; `TASK-041` nennt „Capabilities mit echter Modellliste“, die es nicht mehr gibt; `TASK-038` (WorldState im Bildprompt) und `TASK-039` (Auto-Erzeugung) bleiben davon unberührt.
- Regel 10 (Lebenszyklus): Katalogeinträge sind entfernbare Daten; in dieser Story gibt es kein Entfernen, deshalb kein Verstoß; das Entfernen ist `TASK-071`.

### Decided

- Story unter `EPIC-002` (Pflicht für das Epic: nein), Tasks A bis G Pflicht, H und I optional.

### Open

- `TASK-040` ablehnen oder aufgehen lassen, `TASK-041` anpassen: nur mit Owner-Entscheidung.

## 2026-12-17 — Entscheidungen des Owners zu den offenen Punkten

### Discussed

- `TASK-040` verlangte konfigurierbare Modellprofile (Stil, Wortzahl, Negativ-Prompt). Geprüft: Stil je Modell ist `prompt_style` im Katalog; Negativ-Prompt gehört zur Admin-Einstellung des gewählten Modells; die Wortzahl bleibt eine globale Konfiguration (`compact_prompt_max_words`), die nur der kurze Stil (TAGS, Kürzung) braucht. Einzige Lücke: kein Wortlimit je Modell; ein zweites kurzes Modell mit anderem Limit würde ein optionales Katalogfeld rechtfertigen, ist aber nicht nötig.
- Warum der Direktiventext heute nicht leer sein darf: `PromptEntry` verlangt Text, `system_prompts` hat die Prüfung `btrim(entry_text) <> ''`, das Admin-Schema `min_length=1`, damit keine leeren Aufgaben oder Optionen entstehen. Optionen: (a) Platzhaltertext als Startwert, (b) leeren Text nur für Direktiven erlauben. (b) hält den Startzustand ehrlich („keine Wirkung“), ändert aber die Regeln des Prompt-Pakets.
- Negativ-Prompts: Modelle mit Guidance 0 werten sie nicht aus; der Katalog liefert `defaults.guidance` je Modell.

### Decided

- `TASK-040` ablehnen, weil nichts Wesentliches fehlt (Owner: „wenn nichts fehlt, ablehnen“); Begründung in der Auflösung des Items.
- `TASK-041` anpassen (Owner): Kriterien auf Katalogimport, Einstellung, LoRA, Stile, Anweisungen und Fehlerfall; Abhängigkeiten bleiben unverändert, er läuft nach der Umsetzung der Story.
- Option (b): Direktiven dürfen leer sein, beide neuen Direktiven starten mit leerem Text (Owner). Folge: ohne Eintrag des Admins gibt es keine Einschränkung für Bilder; die Story-Direktiven lassen sich im UI ebenfalls leeren (abschalten).
- Negativ-Prompts nur für Modelle mit Standard-Guidance über 0 senden (Owner); Speichern bleibt unabhängig davon; UI deaktiviert das Feld bei Guidance 0.

### Open

- Keine.

## 2026-12-18 — Backlog-Abgleich

### Discussed

- `TASK-064` bis `TASK-070` waren umgesetzt, standen aber auf `Open`: Der Branch kannte die Items nicht und lief unter den Platzhaltern `NEW-bild-umbau` und `NEW-bild-steuerung` (Tagesbericht 2026-12-17).
- Backend-Tests laufen grün (1157 bestanden, 111 Postgres-Tests übersprungen); Frontend-Tests wurden hier nicht neu ausgeführt (Tagesbericht: 273 grün).

### Decided

- Der Owner bestätigt `TASK-064` bis `TASK-070` als `Completed`; sie sind archiviert.
- Offen bleiben `TASK-071` und `TASK-072`; der Live-Test gegen Modal steht in `TASK-041`.

### Open

- Keine.

## 2026-12-26 — Backlog bereinigt

### Discussed

- Alle erforderlichen Kinder sind fertig. Offen waren nur die zwei optionalen, auf später gelegten Erweiterungen `TASK-071` (Katalogpflege) und `TASK-072` (LoRA-Auswahl durch eine LLM).
- Beide passen zur Story der Szenenbilder, `STORY-012`, die wegen des Livetests (`TASK-041`) ohnehin offen bleibt. Spec und Notizen dieser Story gelten für beide weiter.

### Decided

- Die Story wird abgeschlossen, die beiden Tasks ziehen um (Owner).

### Open

- Nichts.
