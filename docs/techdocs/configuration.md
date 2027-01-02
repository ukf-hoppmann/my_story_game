# Konfiguration

<!-- Jede Einstellung mit Typ, Standardwert, Pflicht und Wirkung. -->

Konfigurationsdateien werden beim Start gelesen; Änderungen brauchen einen
Backend-Neustart. Ausnahme: Prompts und Modellwahl je Task liegen nach dem
ersten Start in der Datenbank und werden in `/settings` (Rolle `admin`)
geändert, ohne Neustart. Die TOML-Werte dafür sind nur Vorgabe und Reset-Quelle.

Nur in der Datenbank, ohne Datei-Gegenstück, liegen drei Einstellungen. Der
Schalter **Welt-Tracking** (Tab „Spiel“ in `/settings`, Typ bool, Standard an).
Ausgeschaltet läuft in den Zügen keine Weltextraktion, gedacht für schwache
lokale Modelle; beim Spielstart läuft sie immer. Die Änderung gilt ab dem
nächsten Zug. Lässt sich der Wert nicht
lesen, bleibt Tracking an.

**Ablauf eines Zuges** (Tab „Spiel“ in `/settings`): welche Modellaufrufe nach der
Erzählung gleichzeitig laufen, also die Teile der Extraktion (`[extraction] parts`),
die Zusammenfassung, bei eingeschalteten Quests die Prüfung der offenen
Hauptquest und in einem Zug mit Zusammenfassung das Aufräumen. Ein Zug hat so
bis zu sechs Aufrufe nach der Erzählung. Die Änderung gilt für alle Spiele ab dem nächsten Zug.
Die Obergrenze gilt auch beim Spielstart, für die Extraktion und bei
eingeschalteten Quests den Aufruf zur Hauptquest, der hinter der Extraktion
wartet.
Lässt sich der Wert nicht lesen, gilt der Standard.

| Einstellung | Typ | Standard | Wirkung |
|---|---|---|---|
| Gleichzeitige Modellaufrufe | Zahl 1–4 | 4 | Obergrenze je Zug; was nicht hineinpasst, wartet, die Hauptquest und zuletzt das Aufräumen. 1: alles nacheinander. LM Studio braucht „Max Concurrent Predictions“ mindestens in dieser Höhe und genug Kontext für alle Aufrufe zugleich |
| Zusammenfassung parallel zur Welt-Erfassung | bool | an | Aus: Die Zusammenfassung startet erst nach Extraktion und Freigabe. Ohne Wirkung bei 1 oder ausgeschaltetem Welt-Tracking |

Beispiele: höchstens zwei zugleich = 2; alles nacheinander = 1; erst die Extraktion
parallel, dann die Zusammenfassung = 3 und ausgeschaltet. In einer Messung mit
`gemma-4-e4b` waren drei gleichzeitige Aufrufe schneller als vier
([TASK-055](../todo/items/TASK-055/TASK-055_notes.md)); ist ein lokales Modell mit
4 langsam, lohnt sich ein Versuch mit 3.

**Automatische Szenenbilder** (Tab „Bilder“ in `/settings`): Schalter (Typ bool,
Standard aus) und Abstand in Zügen (Zahl 1–50, Standard 5). Die Änderung gilt für
alle Spiele ab dem nächsten Zug; Wirkung und Zählweise stehen unter
[Szenenbilder betreiben](operations/szenenbilder.md#automatische-szenenbilder).

## Umgebungsvariablen des Backends

Gesetzt in `compose.yaml`; Standardwerte gelten ohne Docker.

| Einstellung | Typ | Standard | Pflicht | Wirkung |
|---|---|---|---|---|
| `STORY_GAME_POSTGRES_DSN` | Text | `postgresql://story_game:story_game_dev@localhost:5433/story_game` | ja im Betrieb | Verbindung zu PostgreSQL |
| `STORY_GAME_AUTO_MIGRATE` | Boolesch | `true` | nein | Migrationen beim Start ausführen |
| `STORY_GAME_PROMPT_ROOT` | Pfad | `prompts` | nein | Ordner der Prompt-Pakete (Quelle für den ersten Import in die Datenbank) |
| `STORY_GAME_CONFIG_PATH` | Pfad | `configs/app.toml` | nein | Anwendungskonfiguration |
| `STORY_GAME_LLM_CONFIG_PATH` | Pfad | `configs/llm.toml` | nein | LLM-Katalog |
| `STORY_GAME_CORS_ALLOWED_ORIGINS` | Liste (Komma) | `http://localhost:5173` | nein | Erlaubte Browser-Origins (im Compose: `http://storygame.localhost`); schreibende Anfragen von anderen Adressen lehnt das Backend mit 403 ab |
| `STORY_GAME_AUTH_PROVIDER` | Text | `keycloak` | nein | Anbieter der Anmeldung: `keycloak` oder `auth0`; ein unbekannter Name bricht den Start ab |
| `STORY_GAME_AUTH_ISSUER` | URL | `http://localhost:8082/realms/story-game` | ja im Betrieb | Adresse des Anbieters im Browser; muss dem `iss` des ID-Tokens genau entsprechen (bei Auth0 mit `/` am Ende). Spiele gehören zu dieser Adresse und dem Nutzer: Ein anderer Wert trennt alle von ihren Spielen |
| `STORY_GAME_AUTH_INTERNAL_URL` | URL | wie der Issuer | nein | Adresse für Aufrufe des Backends an den Anbieter, wenn sie sich von der im Browser unterscheidet (Docker) |
| `STORY_GAME_AUTH_CLIENT_ID` | Text | `story-game-backend` | nein | Client beim Anbieter |
| `STORY_GAME_AUTH_CLIENT_SECRET` | Text | keiner; im Compose das Secret der lokalen Realm-Datei | ja | Secret des Clients; ohne Wert startet das Backend nicht. Außerhalb der lokalen Entwicklung ein eigenes setzen |
| `STORY_GAME_PUBLIC_URL` | URL | `http://localhost:8000` | ja im Betrieb | Adresse des Backends im Browser, für die Rückkehr nach der Anmeldung; mit `https` sind die Cookies `Secure` |
| `STORY_GAME_FRONTEND_URL` | URL | `http://localhost:5173` | ja im Betrieb | Ziel nach An- und Abmelden |
| `STORY_GAME_SESSION_IDLE_MINUTES` | Zahl | `720` | nein | Eine Sitzung der Website endet nach so vielen Minuten ohne Nutzung |
| `STORY_GAME_SESSION_MAX_HOURS` | Zahl | `168` | nein | Eine Sitzung der Website endet spätestens nach so vielen Stunden |
| `STORY_GAME_APP_SESSION_IDLE_DAYS` | Zahl | `90` | nein | Eine Sitzung der Android-App endet so viele Tage nach der letzten Nutzung; ein Höchstalter hat sie nicht |
| `STORY_GAME_LOG_MODE` | `prod` oder `debug` | Wert aus `app.toml` | nein | Überschreibt `[logging] mode` |
| `STORY_GAME_LOG_LEVEL` | Text | Wert aus `app.toml` | nein | Überschreibt `[logging] level` (nur `prod`) |
| `STORY_GAME_API_TITLE`, `STORY_GAME_API_VERSION` | Text | `Story Game API`, installierte Paketversion | nein | Titel und Version im OpenAPI-Schema und in `/health`; ohne Angabe die Version aus `Backend/pyproject.toml` zum Zeitpunkt der Installation |
| `STORY_GAME_DEV_ISSUER`, `STORY_GAME_DEV_SUBJECT` | Text | `https://dev.story-game.local/realm`, `dev-user` | nein | Nur für Tests, die die Identität überschreiben |

### Anmeldung über Auth0

| Einstellung | Wert |
|---|---|
| `STORY_GAME_AUTH_PROVIDER` | `auth0` |
| `STORY_GAME_AUTH_ISSUER` | `https://<Tenant-Domain>/`, **mit `/` am Ende**; ohne ihn lehnt das Backend jedes ID-Token ab |
| `STORY_GAME_AUTH_INTERNAL_URL` | leer |
| `STORY_GAME_AUTH_CLIENT_ID` | Client-ID der Anwendung in Auth0 |
| `STORY_GAME_AUTH_CLIENT_SECRET` | Client-Secret der Anwendung in Auth0 |

Die Rollen liest das Backend aus dem Claim `https://story-game/roles` des
ID-Tokens (Liste von Texten; fehlt er oder ist er keine Liste, gibt es keine
Rolle), den Benutzernamen aus `nickname`.

Im Compose lassen sich diese fünf Werte von außen setzen (Shell; eine `.env`
liest nur `docker compose` selbst, nicht `story-starter`, siehe
[Auth0](operations/auth0.md#lokal-gegen-auth0-starten)); ohne Angabe gilt Keycloak. `STORY_GAME_AUTH_INTERNAL_URL` muss dabei
ausdrücklich leer gesetzt werden (`STORY_GAME_AUTH_INTERNAL_URL=`), sonst
bleibt die Adresse von Keycloak.

Die früheren Variablen `STORY_GAME_KEYCLOAK_ISSUER`, `STORY_GAME_KEYCLOAK_AUDIENCE`
und `STORY_GAME_KEYCLOAK_JWKS_URI` gibt es nicht mehr. Ist eine davon gesetzt,
startet das Backend nicht und nennt den neuen Namen.

Der Browser soll Frontend und Backend unter derselben Adresse erreichen (lokal
`storygame.localhost`, nginx leitet `/api/` an das Backend). Bei zwei Subdomains
einer echten Domain geht es auch; unter `.localhost` halten Browser auf Basis von
WebKit (Safari, DuckDuckGo) sie für fremde Seiten und senden das Cookie nicht mit.

## Backend/configs/app.online.toml

Anwendungskonfiguration der Online-Bereitstellung, gewählt mit
`STORY_GAME_CONFIG_PATH`: dieselben Schlüssel wie `app.toml`, Szenenbilder aus
([Render](operations/render.md#online-konfiguration)).

## Backend/configs/app.toml

| Einstellung | Typ | Standard | Pflicht | Wirkung |
|---|---|---|---|---|
| `[logging] mode` | `prod` / `debug` | `debug` im Repo | nein | `debug` schreibt zusätzlich Analyse- und Inhaltsdatei, nie gegen reale Spieler-Umgebungen ([Logging](operations/logging.md)) |
| `[logging] level` | Text | `INFO` | nein | Log-Level in `prod` |
| `[logging] file_path` | Pfad | `logs/story-game.log` | nein | Logdatei |
| `[logging] file_max_bytes` | Zahl | `10485760` | nein | Größe, ab der rotiert wird |
| `[logging] file_backup_count` | Zahl | `5` | nein | Anzahl Backups |
| `[logging] analysis_file_path` | Pfad | `logs/story-game.debug.jsonl` | nein | Analysedatei (nur `debug`) |
| `[logging] analysis_file_max_bytes` | Zahl | `10485760` | nein | Größe, ab der die Analysedatei rotiert |
| `[logging] analysis_file_backup_count` | Zahl | `5` | nein | Backups der Analysedatei |
| `[logging] content_file_path` | Pfad | `logs/story-game.content.jsonl` | nein | Inhaltsdatei (nur `debug`) |
| `[logging] content_file_max_bytes` | Zahl | `52428800` | nein | Größe, ab der die Inhaltsdatei rotiert |
| `[logging] content_file_backup_count` | Zahl | `5` | nein | Backups der Inhaltsdatei |
| `[story_summary] interval` | Zahl | `5` | nein | Vorgabe (1–20): nach so vielen Zügen wird zusammengefasst, bis ein Admin unter Einstellungen → Spiel etwas gespeichert hat. Ein Wert außerhalb von 1 bis 20 verhindert den Start. Beim Erzählen gehen alle noch nicht zusammengefassten Züge im Wortlaut mit (mindestens die letzten 2, höchstens die letzten 20); eine große Zahl verlängert also die Anfrage an das Modell |
| `[story_summary] context_segment_count` | Zahl | `2` | nein | Wie viele neueste Segmente in den Erzählkontext gehen |
| `[extraction] parts` | Zahl 1–3 | `3` | nein | In wie viele Modellaufrufe die Extraktion geteilt wird, im Zug und beim Spielstart (1: ein gemeinsamer Aufruf; 2: Entitäten, Schauplatz und Beziehungen / Fakten; 3: Entitäten und Schauplatz / Beziehungen / Fakten). Wie viele davon gleichzeitig laufen, steht unter „Ablauf eines Zuges“ (oben) |
| `[scene_image] enabled` | Boolesch | im Code `false`, im Repo `true` | nein | Szenenbilder ein/aus; aus: Capability meldet `enabled: false`, andere Endpunkte 409 |
| `[scene_image] provider` | Text | `modal` | nein | Bildanbieter |
| `[scene_image] turn_window` | Zahl | `3` | nein | Aus wie vielen letzten Zügen der Bildprompt entsteht |
| `[scene_image] width`, `height` | Zahl | `1024` | nein | Bildgröße |
| `[scene_image] refine` | Boolesch | im Code `false`, im Repo `true` | nein | Nur Rückfall: gilt, solange der Admin keine Bild-Einstellung gespeichert hat |
| `[scene_image] refine_model` | Text | `juggernaut-xl-ragnarok` | nein | Rückfall (siehe oben): SDXL-Modell der Verfeinerung |
| `[scene_image] refine_strength` | Zahl 0,1–0,8 | `0.35` | nein | Rückfall (siehe oben): wie stark die Verfeinerung ändern darf |
| `[scene_image] compact_prompt_max_words` | Zahl | `60` | nein | Maximale Länge des Prompts der Verfeinerung |
| `[scene_image.modal] url`, `control_url` | URL | – | ja bei `enabled = true` | Modal-Endpunkte. `url` gehört zum Konto `[modal]` der Geheimnisdatei; Konten unter `[accounts.<kennung>]` haben eine eigene Adresse (`control_url` wird nicht mehr genutzt, bleibt aber Pflicht) |
| `[scene_image.modal] model` | Text | `z-image-turbo` | ja bei `enabled = true` | Rückfall-Bildmodell, solange keine Admin-Einstellung existiert |
| `[scene_image.modal] timeout_seconds` | Zahl | `900` | nein | Zeitlimit je Erzeugung |
| `[scene_image.modal] negative_prompt`, `refine_negative_prompt` | Text | leer | nein | Negativprompts |

Details: [Szenenbilder betreiben](operations/szenenbilder.md).

## Prompt-Sätze (`Backend/prompts/<Paket>/sets/<label>.toml`)

Testfunktion, um mehrere Prompt-Texte derselben Paketversion zu vergleichen.
Derzeit wird kein Satz ausgeliefert: Es gibt nur `default`. Frühere Texte liegen
als Ablage unter `Backend/prompts/story.base/backup/`; diese Dateien werden
nicht geladen.
Jede Datei hat den Aufbau von `<Version>.toml` (`package.id` und
`package.version = "1"`); der Dateiname ist das Label (`a-z`, `0-9`, `_`,
nicht `default`). Beim Start wird jeder Satz in die Datenbank übernommen:
Fehlendes wird importiert, und nie in der Oberfläche bearbeitete Einträge, die
von der Datei abweichen, werden erneuert (der alte Text bleibt im Verlauf).
Dasselbe gilt für `<Version>.toml`. In der Oberfläche bearbeitete Einträge,
selbst angelegte Optionen, der Papierkorb und aus der Datei entfernte Einträge
bleiben unberührt. Erneuert wird nur der Text; eine in der Datei geänderte
Vorgabe-Option oder Aufgabenzuordnung einer Direktive wirkt in einer
bestehenden Datenbank nicht. Der Admin wählt den aktiven Satz
in den Einstellungen über die Auswahl „Aktiver Prompt-Satz“ oberhalb der Prompt-Reiter (Aufgaben, Optionen, Bildstil, Direktiven; API: `PUT /api/v1/admin/prompt-sets`); er gilt sofort für alle Spiele. Der
Prompt-Editor bearbeitet den aktiven Satz, „zurücksetzen“ stellt dessen
Datei-Original wieder her. `default` ist die Datei `<Version>.toml`. Ein Satz
überlagert das `default`: Was er nicht enthält (zum Beispiel eine in der
Oberfläche angelegte Option), kommt aus dem `default`. Textänderungen gehören
zum aktiven Satz; neue Optionen sowie Papierkorb, Wiederherstellen und
Löschen von Optionen wirken auf das `default` und damit in jedem Satz.

Die Aufgabe `story_continuation` ist die Anweisung für einen Zug ohne
Spielereingabe („Weitererzählen“). Sie steht in `<Version>.toml` und in allen Sätzen
wortgleich und ist wie jede Aufgabe in den Einstellungen bearbeitbar; fehlt sie
in einer vorhandenen Datenbank, wird sie beim Start nachgetragen.

Die Aufgabe `worldstate_extraction_opening` kommt beim Spielstart zu jedem
Aufruf der Extraktion hinzu und sagt nur, was dort anders ist. Sie wird beim
Start in einer vorhandenen Datenbank nachgetragen. Die frühere Aufgabe
`worldstate_initialization` bleibt in solchen Datenbanken stehen, wird aber
nicht mehr verwendet.

Die frühere Aufgabe `main_quest_opening` (Hauptquest in der Eröffnung) bleibt
in vorhandenen Datenbanken stehen, wird aber nicht mehr verwendet.

Die Aufgabe `world_tidy` fragt mit dem Modell der Extraktion, was in der Welt
keine Rolle mehr spielt. Sie wird beim Start in einer vorhandenen Datenbank
nachgetragen; selbst geänderte Prompts bleiben. Ein Satz, der sie nicht
enthält (etwa ein früher geschriebener), lädt trotzdem und übernimmt sie aus dem
`default`.

Die Aufgabe `main_quest_narration` sagt dem Erzählmodell, wie es mit der
offenen Hauptquest umgeht: als Richtung, nicht als Zwang. Ihr Text steht nach
den Direktiven in den Systemanweisungen eines Zuges, mit und ohne Eingabe,
solange eine offene Hauptquest im Kontext steht. Auch sie wird beim Start in
einer vorhandenen Datenbank nachgetragen.

Zwei weitere Aufgaben gehören zum Zählen und Beenden einer Quest:
`main_quest_check` fragt mit dem Modell der Extraktion, was die Erzählung für
die Etappen der offenen Hauptquest abschließt.
`main_quest_next` leitet mit dem Story-Modell eine Hauptquest ab: beim
Spielstart die erste, im Spiel eine neue, wenn der Spieler danach fragt. Auch
sie werden beim Start in einer vorhandenen Datenbank nachgetragen.

Wie viel wörtliche Rede ein Abschnitt enthält, bestimmt die Kategorie
`prose_style`; Eröffnung und Zug weisen das Modell in `<Version>.toml` und in
allen Sätzen wortgleich an, sie den allgemeinen Stilregeln vorzuziehen. Die
Option `dialogue_driven` („Dialoglastig & Persönlich“) verlangt etwa ein
Viertel bis drei Viertel wörtliche Rede, sobald es etwas zu besprechen gibt;
sonst darf der Abschnitt nur beschreiben.

## Backend/configs/llm.toml

Provider, Modellkatalog und Vorgaben je Task. Provider, URLs und der Katalog
werden bei jedem Modellaufruf frisch gelesen; die Wahl je Task steht in der
Datenbank. Beim Start werden fehlende Tasks ergänzt, und eine nie in der
Oberfläche geänderte Wahl (Modell, Temperatur, Ausgabelänge) folgt der Datei;
der alte Stand bleibt im Verlauf. Eine in der Oberfläche geänderte Wahl
bleibt.

| Einstellung | Typ | Standard | Pflicht | Wirkung |
|---|---|---|---|---|
| `[providers.<id>] base_url` | URL | LM Studio `http://host.docker.internal:1234/v1`, Groq, Gemini | ja je Provider | Endpunkt des OpenAI-kompatiblen Providers |
| `[providers.<id>] timeout_seconds` | Zahl | 600 (LM Studio), 60 (Groq, Gemini) | nein | Zeitlimit je Aufruf |
| `[task_models] <task>` | Katalog-ID | `model.<task>.gemma_hauhau` | ja je Task | Vorgabemodell für `story`, `extraction`, `summary`, `scene_image`; Vorgabe für nie geänderte Wahl und Reset-Quelle |
| `[generation_options.<task>] temperature` | Zahl | 0,5 / 0,3 / 0,5 / 0,7 | nein | Vorgabe-Temperatur; Vorgabe für nie geänderte Wahl und Reset-Quelle |
| `[[models]] id`, `task`, `provider_id`, `model_id` | Text | – | ja je Modell | Katalogeintrag; nur diese Modelle sind in `/settings` wählbar |

Anleitungen je Anbieter: [LM Studio](operations/lmstudio.md),
[Groq](operations/groq.md), [Gemini](operations/gemini.md).

## Bildkatalog (nicht versioniert)

Bildmodelle und Bild-LoRAs stehen in einer lokalen TOML-Datei, die nicht ins Repository
gehört und von `image_refiner` mitgenutzt wird. Der Admin lädt sie hoch (Import), der Katalog
liegt danach in der Datenbank (Tabellen `image_models`, `image_loras`, `image_lora_models`).
Importiert werden nur Modelle mit `kind = "t2i"` und `adapter = "modal"` und LoRAs, die zu
mindestens einem importierten Modell gehören; alles andere wird mit Grund übersprungen.

- `[template."<schlüssel>"]`: `name`, `adapter_name`, `prompt_style` (`style.sdxl` = Begriffslisten,
  `style.qwen-image`/`style.z-image-turbo` = Sätze), `defaults` (`steps`, `guidance`),
  `capabilities`, `lora_kind` (optional: nennt das Modell eine Art, passen nur LoRAs dieser Art; fehlt sie oder ist `none`, kann jedes Modell LoRAs bekommen, sobald sie ihm in `models` des LoRAs zugeordnet sind).
- `[lora."<datei>.safetensors"]`: `label`, `kind`, `strength`, optional `min_strength`/`max_strength`
  (−2 bis 2), `trigger_words`, `sensitive`, `models`, `description`, `assistant_notes`, `group`.
- Unbekannte Felder und Tabellen sind erlaubt; ein wiederholter Import ist sicher, Einträge,
  die in der Datei fehlen, bleiben bestehen.

Der Import läuft über `POST /api/v1/admin/image/catalog/import`; welches Modell, welche LoRAs und welche Verfeinerung gelten, legt der Admin über `PUT /api/v1/admin/image/setting` fest (versioniert, mit Verlauf). Ohne gespeicherte Einstellung gelten die Werte aus `app.toml`. Welches Modal-Konto die Bilder rendert, wählt der Admin getrennt davon ([Modal-Konten](operations/szenenbilder.md#modal-konten)).

## Geheimnisse (nicht versioniert)

| Datei | Inhalt | Pflicht | Wirkung |
|---|---|---|---|
| `Backend/configs/llm.secrets.toml` | `[providers.groq] api_key`, `[providers.gemini] api_key` | nur für diese Provider | API-Keys; Vorlage `llm.secrets.toml.example` |
| `Backend/configs/scene_image.secrets.toml` | `[encryption] key` (Fernet-Schlüssel, legt `./story-starter upgrade` an); je Modal-Konto `[accounts.<kennung>]` mit `url`, `key`, `secret` und optional `label`, oder `[modal] key`, `secret` | Schlüssel: um Konten anzulegen oder zu übernehmen; Konten: nur zur ersten Übertragung | Der Schlüssel verschlüsselt die Konten in der Datenbank; die Konten der Datei werden beim Start dorthin übernommen. Vorlage `scene_image.secrets.toml.example`, Regeln: [Modal-Konten](operations/szenenbilder.md#modal-konten) |

## Compose (`compose.yaml`, Umgebungsvariablen des Hosts)

| Einstellung | Typ | Standard | Pflicht | Wirkung |
|---|---|---|---|---|
| `POSTGRES_HOST_PORT` | Zahl | `5433` | nein | Host-Port der Datenbank |
| `KEYCLOAK_HOST_PORT` | Zahl | `8082` | nein | Host-Port von Keycloak |
| `BACKEND_HOST_PORT` | Zahl | `8001` | nein | Host-Port des Backends |
| `FRONTEND_HOST_PORT` | Zahl | `5173` | nein | Host-Port des Frontends (nur 127.0.0.1) |
| `PROXY_HOST_PORT` | Zahl | `80` | nein | Host-Port des nginx-Proxys |
| `STORY_GAME_AUTH_PROVIDER` | Text | `keycloak` | nein | Wird an das Backend weitergereicht |
| `STORY_GAME_AUTH_ISSUER` | URL | `http://auth.storygame.localhost/realms/story-game` | nein | Wird an das Backend weitergereicht |
| `STORY_GAME_AUTH_INTERNAL_URL` | URL | `http://keycloak:8080/realms/story-game` | nein | Wird an das Backend weitergereicht; auch leer setzbar |
| `STORY_GAME_AUTH_CLIENT_ID` | Text | `story-game-backend` | nein | Wird an das Backend weitergereicht |
| `STORY_GAME_AUTH_CLIENT_SECRET` | Text | Secret der lokalen Realm-Datei | nein | Wird an das Backend weitergereicht |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Text | `story_game`, `story_game_dev`, `story_game` | nein | Zugang zur lokalen Datenbank |
| `FRONTEND_NODE_TAG` | Text | `24-alpine` | nein | Node-Image des Frontends |

## Frontend

| Einstellung | Typ | Standard | Pflicht | Wirkung |
|---|---|---|---|---|
| `VITE_API_BASE_URL` | URL | `http://storygame.localhost` im Compose | ja im Betrieb | Basis-URL der API; am besten dieselbe Adresse wie das Frontend |

## Android-App (Bau)

Alle Werte werden nur beim Bauen gesetzt ([apk/README.md](../../apk/README.md)):

- `VITE_API_BASE_URL`: Adresse des Backends, `https` und ohne Schrägstrich am
  Ende; ohne sie bricht der Bau ab.
- `STORY_GAME_HOST` (nur `story-starter apk`, sonst `--host`): Domain des
  Backends ohne `https://`; daraus wird `VITE_API_BASE_URL`.
- `STORY_GAME_KEYSTORE*`, `STORY_GAME_KEY_*`: Signaturschlüssel.

## Keycloak

Realm `story-game` mit Client `story-game-backend` und der Realm-Rolle
`admin`, importiert aus `configs/keycloak`. Ein bereits importiertes Realm
muss Client und Rolle einmalig von Hand erhalten ([Keycloak](operations/keycloak.md)).
