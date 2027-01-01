# Schnittstellen

<!-- Nur öffentliche Schnittstellen: API, CLI, Dateiformate, Hooks, Ereignisse. -->

Anfrage- und Antwortformen, Fehlercodes und Beispiele der HTTP-API stehen in
[http-api.md](../development/interfaces/http-api.md); hier steht der Überblick.
Weitere Schnittstellenbeschreibungen für die KI und die Kataloge der
wiederverwendbaren Bausteine: [Index](../development/interfaces.md).

## HTTP-API (`/api/v1`)

- Zweck: Spiel-Lebenszyklus, Szenenbilder, Verwaltung von Prompts und Modellwahl.
- Aufruf / Endpunkt: Backend auf `http://storygame.localhost/api/v1` (ganzes
  Backend auf `http://backend.storygame.localhost/`, direkt
  `http://localhost:8001`); OpenAPI unter `/docs`.
- Eingabe: JSON; alle IDs sind UUIDs. Außer bei den öffentlichen Endpunkten
  braucht jede Anfrage eine Sitzung: die Website per Cookie aus der Anmeldung,
  die Android-App per Kopfzeile `Authorization: Bearer <Sitzungs-Token>`. Steht
  die Kopfzeile in der Anfrage, zählt nur sie. Schreibende Anfragen mit Cookie
  brauchen zusätzlich einen erlaubten `Origin`.
- Ausgabe: JSON; Spielzustand als `GameDocument` (`game_run`, `game_state`).
- Fehler: 401 ohne gültige Sitzung, 403 ohne Mitgliedschaft im Lauf
  (`not_a_run_member`) bzw. ohne Rolle `admin` (`forbidden`), 404 bei
  unbekannten oder fremden Objekten, 409 bei Zustandskonflikten, 422 bei
  ungültiger Eingabe.

| Bereich | Endpunkte | Zugriff |
|---|---|---|
| Erreichbarkeit und Backend-Version | `GET /health` (`status`, `version`) | öffentlich |
| Anmeldung | `GET /api/v1/auth/login?return_to=/pfad` (Seite im Browser öffnen; die App stattdessen mit `?app_challenge=…`), `GET /api/v1/auth/callback`, `POST /api/v1/auth/app/session` (`{"code", "verifier"}` → `{"session_token"}`, nur für die App), `POST /api/v1/auth/logout` (`{"logout_url": Text}`), `GET /api/v1/session` (`authenticated`, `username`, `is_admin`) | öffentlich |
| Promptprofil-Katalog | `GET /api/v1/prompt-profile` | öffentlich |
| Spielläufe | `GET /api/v1/runs`, `GET /api/v1/runs/{run_id}`, `POST /api/v1/runs/proposals`, `POST /api/v1/runs`, `POST /api/v1/runs/{run_id}/playthroughs`, `PATCH /api/v1/runs/{run_id}/configuration`, `PATCH /api/v1/runs/{run_id}/characters/{entity_id}`, `POST /api/v1/runs/{run_id}/goals/{goal_id}/abandon`, `POST /api/v1/runs/{run_id}/goals/{goal_id}/reopen`, `POST /api/v1/runs/{run_id}/goals/{goal_id}/check`, `POST /api/v1/runs/{run_id}/goals/{goal_id}/stages`, `POST /api/v1/runs/{run_id}/goals/{goal_id}/stages/{stage}/entries/{entry}/remove`, `POST /api/v1/runs/{run_id}/turns`, `POST /api/v1/runs/{run_id}/inputs/{input_id}/replay`, `GET /api/v1/runs/{run_id}/inputs/{input_id}` | angemeldet, Mitglied des Laufs |
| Szenenbilder | `GET /api/v1/scene-images/capabilities`, `POST` (optional `turn_sequence` für einen früheren Abschnitt) und `GET /api/v1/runs/{run_id}/scene-images`, `GET …/{image_id}`, `GET …/{image_id}/content`, `DELETE …/{image_id}` (in den Papierkorb legen) | angemeldet, Mitglied des Laufs; bei abgeschaltetem Feature 409 `scene_image_disabled`, beim Löschen eines noch laufenden Bildes 409 `scene_image_in_progress` |
| Prompts verwalten | `GET/PUT /api/v1/admin/prompts`, `GET …/history`, `POST …/reset`, `POST/DELETE …/options` | Rolle `admin` |
| Modellwahl verwalten | `GET/PUT /api/v1/admin/models`, `PUT …/all` (ein Modell für alle Aufgaben), `GET …/history`, `POST …/reset` | Rolle `admin` |
| Prompt-Satz wählen | `GET/PUT /api/v1/admin/prompt-sets` | Rolle `admin` |
| Bildkatalog und Bildeinstellung verwalten | `GET /api/v1/admin/image/catalog`, `POST …/catalog/import`, `GET/PUT …/setting`, `GET …/setting/history` | Rolle `admin` |
| Modal-Konto für Bilder wählen | `GET /api/v1/admin/image/accounts`, `PUT …/accounts/active` (`{"account_id": Text}`); `POST …/accounts` und `PUT …/accounts/{kennung}` legen an und ändern (`label`, `url`, `key`, `secret`), `POST …/accounts/{kennung}/check` prüft das Token; keine Antwort enthält Adresse oder Token | Rolle `admin`; bei abgeschaltetem Feature 409 `scene_image_disabled` |
| Welt-Tracking schalten | `GET/PUT /api/v1/admin/settings/world-tracking` (`{"enabled": bool}`, Antwort mit `updated_at`, `updated_by`) | Rolle `admin` |
| Welt-Tracking abfragen | `GET /api/v1/settings/world-tracking` (`{"enabled": bool}`) | angemeldet |
| Intervall der Zusammenfassung einstellen | `GET/PUT /api/v1/admin/settings/story-summary` (`{"interval": 1–20}`, Antwort mit `updated_at`, `updated_by`) | Rolle `admin` |
| Ablauf eines Zuges einstellen | `GET/PUT /api/v1/admin/settings/turn-schedule` (`{"max_parallel_calls": 1–4, "summary_alongside_extraction": bool}`, Antwort mit `updated_at`, `updated_by`) | Rolle `admin` |
| Automatische Szenenbilder einstellen | `GET/PUT /api/v1/admin/settings/scene-image-automation` (`{"enabled": bool, "every_turns": 1–50}`, Antwort mit `updated_at`, `updated_by`) | Rolle `admin` |
| Regel für automatische Szenenbilder abfragen | `GET /api/v1/settings/scene-image-automation` (`{"enabled": bool, "every_turns": Zahl}`) | angemeldet |
| Diagnose | `POST /api/v1/diagnostics/frontend-errors` | angemeldet |

Besonderheiten im Überblick; Einzelheiten, Anfrage- und Antwortformen und
Fehlercodes stehen in [http-api.md](../development/interfaces/http-api.md):

- `POST …/turns` speichert die Eingabe und antwortet mit 202 und der
  `input_id`; der Zug läuft im Hintergrund. `"player_input": null` lässt die
  Geschichte ohne Eingabe weiterlaufen (ein fehlender oder leerer Wert ist 422);
  Antworten liefern `player_input` und `text` dann als `null`.
  `GET …/inputs/{input_id}` liefert `pending`, `done` (mit Zugergebnis) oder `failed` (mit Fehlerart, Meldung und
  bei `model_timeout` dem Zeitlimit). Eine zweite Eingabe, solange eine läuft,
  wird mit 409 `turn_in_progress` abgelehnt. Das Spieldokument enthält die
  offene Eingabe (`open_input`) und die zuletzt vorgeschlagenen
  Fortsetzungen (`continuation_options`), damit sie ein Neuladen übersteht.
- `POST …/goals/{goal_id}/abandon` („Aufgeben“) und `…/reopen` („Wieder
  öffnen“), Body `{"base_revision": n}`, antworten mit dem neuen Spielstand.
  Fehler: 404 `goal_not_found`; 409 `revision_conflict`, `turn_in_progress`,
  `quests_disabled`, `goal_not_open`, `goal_not_ended`,
  `main_quest_already_open`.
- `POST …/main-quest/proposals`, Body `{"base_revision": n, "rejected_titles":
  [...]}`, lässt die KI eine neue Hauptquest vorschlagen (`{title,
  description, stages}`) und speichert nichts. `POST …/main-quest`, Body
  `{"base_revision": n, "title": …, "description": …, "stages": […]}`, startet sie und
  antwortet mit dem neuen Spielstand. Fehler beider: 409 `revision_conflict`,
  `turn_in_progress`, `quests_disabled`, `main_quest_already_open`; der
  Vorschlag zusätzlich 409 `world_tracking_disabled` und 502
  `story_model_unavailable`, das Starten 422 bei leerem oder zu langem Text
  (bei unmöglichen Etappen `goal_stages_invalid`).
- `POST …/goals/{goal_id}/check` („Noch mal prüfen“), Body wie oben, fragt das
  Modell in der Anfrage selbst und antwortet mit `{outcome, quote, counted,
  game_state}`; `counted` nennt das neu Gezählte mit Etappe, Name, Zug und
  Textstelle. Fehler zusätzlich: 409 `world_tracking_disabled`,
  `goal_nothing_to_check`; 502 `story_model_unavailable`.
- `POST …/goals/{goal_id}/stages`, Body `{"base_revision": n, "stages":
  [{"text", "target", "keeps"}]}`, ersetzt alle Etappen eines offenen Ziels;
  `keeps` ist die Position der bisherigen Etappe, deren Einträge bleiben.
  `POST …/stages/{stage}/entries/{entry}/remove` nimmt einen Eintrag weg. Fehler
  zusätzlich: 422 `goal_stages_invalid`, 409 `goal_stages_complete`, 404
  `goal_entry_not_found`.
- `POST …/inputs/{input_id}/replay` („Ab hier neu erzählen“, Body
  `{"player_input": Text | null}`) antwortet mit 202 und `input_id`: dieselbe
  Kennung bei unverändertem Text, eine neue bei geändertem Text. Fehler
  (synchron): 403 `not_a_run_member`, 404 `input_not_found`, 409
  `run_not_active`, `rewind_multiplayer`, `turn_in_progress`,
  `revision_conflict`.
- Ein Zug ist nur in einem `ACTIVE`-Lauf möglich; `DRAFT`-Vorlagen werden
  abgezweigt, nicht bespielt.
- Szenenbilder entstehen asynchron: `POST` antwortet mit 202, der Client fragt
  den Status ab (`pending`, `ready`, `failed`).
- Prompt- und Modelländerungen wirken ab dem nächsten Modellaufruf ohne
  Neustart; eigene Optionen durchlaufen aktiv → Papierkorb → endgültig
  gelöscht, mitgelieferte lassen sich nur zurücksetzen.
- Jeder Fakt im Spielzustand (und im Startvorschlag) trägt `lifetime`
  (`permanent`, Standard, oder `scene`) und bei nicht mehr aktiven Einträgen
  `inactive_at` (Zugnummer).
- Welt-Tracking ist global und standardmäßig an; ausgeschaltet läuft in
  Zügen keine Weltextraktion, beim Spielstart immer ([Konfiguration](configuration.md)).

## Web-Oberfläche

- Zweck: Spielen, Verwalten der eigenen Geschichten, Administration.
- Aufruf / Endpunkt: `http://storygame.localhost/`

| Route | Inhalt | Zugriff |
|---|---|---|
| `/` | Landing-Page | öffentlich |
| `/library` | Eigene Geschichten | angemeldet |
| `/new` | Wizard für eine neue Geschichte; die eigene Figur kann einen freiwilligen Steckbrief bekommen, im Vorschlag lassen sich Beschreibung und Steckbrief jeder Figur ändern | angemeldet |
| `/stories/:runId` | Spielansicht: Fließtext oder Chat umschaltbar, Szenenbilder pro Zug und Version; „Weitererzähltes“ steht in der Box des Textes davor, getrennt durch eine Linie; Reiter „Welt“ mit Figuren, Orten, Gegenständen, Wesen & Gruppen, Fakten und Wissensmatrix; Name, weitere Namen, Beschreibung und Steckbrief einer Figur sind dort änderbar; nicht mehr aktive Einträge stehen getrennt in einem eingeklappten Abschnitt „Historie“ mit der Zugnummer; Hinweis, wenn Welt-Tracking aus ist | angemeldet |
| `/settings` | Tabs Modelle, Aufgaben, Optionen (Genre, Ton & Stil, Spielgefühl, Sonstiges), Bildstil, Direktiven, Bilder, Spiel: Prompts und Modelle bearbeiten, zurücksetzen, Verlauf; Optionen anlegen, entfernen (Papierkorb, wiederherstellen, endgültig löschen); Bildkatalog, Bildeinstellung und automatische Szenenbilder; Welt-Tracking ein- und ausschalten; gleichzeitige Modellaufrufe eines Zuges einstellen | Rolle `admin` |

Der Kopfbereich zeigt „Anmelden“ oder, angemeldet, ein Menü mit
Benutzername, Geschichten, Neue Geschichte, für Admins Einstellungen, und
„Abmelden“. Davor steht auf jeder Seite, auch ohne Anmeldung, der Knopf „Aa“:
Schriftgröße Klein, Normal, Groß oder Sehr groß. Sie gilt für die ganze
Oberfläche und wird pro Browser gemerkt.

Die Oberfläche lässt sich als Web-App auf dem Handy installieren
(`manifest.webmanifest`, Symbole unter `icons/`, kein Service Worker, also
kein Betrieb ohne Internet). `/.well-known/assetlinks.json` verbindet sie mit
der [Android-App](operations/android-app.md).

## Story-Starter (CLI)

- Zweck: lokalen Docker-Compose-Stack verwalten.
- Aufruf / Endpunkt: `./story-starter <start|stop|down|upgrade|restart|status|logs|check|clean> [Service]`, `./story-starter export [--nr N]`, `./story-starter apk [--host DOMAIN] [--keystore PFAD] [--debug]`
- Eingabe: optional ein Service (`backend`, `postgres`, `frontend`, `nginx`, `keycloak`).
- Ausgabe: Statusmeldungen und Logs; `export` schreibt eine ZIP unter `Backend/logs/exports/`; `apk` nennt Pfad und Version der gebauten APK.
- Fehler: Exit-Code ungleich 0 bei fehlgeschlagenem Compose-Aufruf.
- Details: [story-starter.md](operations/story-starter.md)

## Dateiformate

- Prompt-Paket: TOML unter `Backend/prompts/story.base`; nur Quelle für den
  ersten Import, danach gilt die Datenbank
  ([Format](../development/interfaces/llm-integration.md)).
- Konfiguration: siehe [Konfiguration](configuration.md).
