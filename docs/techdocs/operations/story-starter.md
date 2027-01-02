# Lokaler Story-Starter

[`story-starter`](../../../story-starter) ist ein Python-CLI für die lokale
Docker-Compose-Umgebung. Es startet und verwaltet den vollständigen lokalen
Stack: PostgreSQL, Backend, Frontend, nginx und Keycloak. Die Browser-App ist
über `http://storygame.localhost/` erreichbar; das Backend steht hinter dem
Proxy unter `http://storygame.localhost/api/` und, ganz mit Swagger, unter
`http://backend.storygame.localhost/`.

Der Aufruf ohne Subcommand bleibt aus Kompatibilitätsgründen ein Alias für
`start`.

## Befehle

```bash
./story-starter start
./story-starter stop
./story-starter down
./story-starter upgrade
./story-starter restart
./story-starter status
./story-starter logs
./story-starter check
./story-starter clean
./story-starter reset-auth
./story-starter export
./story-starter content-log
./story-starter bench list
./story-starter apk
```

`start` startet alle Services ohne Image-Neubau. `upgrade` legt zuerst den
Schlüssel für die Modal-Konten an, falls er fehlt
([Modal-Konten](szenenbilder.md#modal-konten)). Dann baut es das
Backend-Image neu und erzeugt alle Container neu (`--force-recreate`), bevor die Umgebung
startet — wichtig für `frontend`, das kein eigenes Image baut, sondern
`npm install` bei jedem Container-Start gegen den eingebundenen Quellcode
ausführt: ohne Neuerzeugung würde eine geänderte `package.json` (z. B. eine
neue Abhängigkeit) im laufenden Container sonst nicht nachgezogen. `stop`
entfernt die Container und das Compose-Netzwerk, lässt das persistente
Datenbank-Volume aber bestehen. `down` ist das vollständige Cleanup: Es
entfernt zusätzlich Volumes und verwaiste Container und löscht damit die
lokalen Daten ohne interaktive Rückfrage.

`restart`, `status` und `logs` verwenden ohne Serviceangabe den ganzen Stack.
Einzelne Services können explizit angegeben werden: `backend`, `postgres`,
`frontend`, `nginx` oder `keycloak`.

```bash
./story-starter restart backend
./story-starter restart postgres
```

`all` steht ebenfalls für den vollständigen Stack. Die vollständige, jeweils
passende Hilfe ist direkt verfügbar:

```bash
./story-starter logs -h
./story-starter restart -h
```

Logs können fortlaufend verfolgt werden:

```bash
./story-starter logs backend --follow
./story-starter logs postgres --tail 100
```

`check` validiert die Compose-Datei, zeigt laufende Services und prüft den
direkt veröffentlichten Backend-Endpunkt
`http://localhost:${BACKEND_HOST_PORT}/health` (Standard `8001` aus
`configs/docker/docker.env`). Der Browser sollte
stattdessen die Proxy-Adressen unter `*.storygame.localhost` verwenden.

## Datenbank zurücksetzen

`clean` löscht das lokale PostgreSQL-Volume und startet anschließend eine
leere Datenbank. Die API wendet beim Start das Basisschema automatisch an.
Alle lokal gespeicherten Story-Runs gehen dabei verloren:

```bash
./story-starter clean
./story-starter clean --yes
```

Ohne `--yes` verlangt der Befehl eine interaktive Bestätigung. `--yes` ist für
Skripte und nicht-interaktive Aufrufe vorgesehen und sollte nur bewusst
verwendet werden.

## Keycloak zurücksetzen

`reset-auth` löscht nur das Keycloak-Datenbank-Volume (Realm, Nutzer, Sessions)
und startet Keycloak neu, sodass der Realm erneut aus
`configs/keycloak/story-game-realm.json` importiert wird. Das ist nötig, wenn
sich Nutzer oder Rollen in der Realm-Datei geändert haben, da ein bereits
importierter Realm nicht überschrieben wird. Die Story-Datenbank bleibt
unberührt:

```bash
./story-starter reset-auth
./story-starter reset-auth --yes
```

Selbst angelegte Nutzer gehen dabei verloren und mit ihnen der Zugriff auf ihre
Spiele; nur die vier Test-Nutzer behalten ihre Identität.

Ohne `--yes` verlangt der Befehl eine interaktive Bestätigung; in
nicht-interaktiven Aufrufen ist `--yes` Pflicht. Hintergrund:
[Keycloak](keycloak.md).

## Story exportieren

`export` packt eine Story mit ihrer Historie zur Analyse in eine ZIP-Datei unter
`Backend/logs/exports/` (nicht eingecheckt). Der Postgres-Container muss laufen.

```bash
./story-starter export
./story-starter export --nr 2
```

Der Befehl zeigt alle Stories als Tabelle, die zuletzt gespielte zuerst, mit Name,
Status, Zugzahl, Spielzeitpunkt, Start-Prompt und letzter Eingabe (Texte auf zwei
Zeilen gekürzt, Breite nach Terminal); so lassen sich gleiche
Namen unterscheiden. Ohne `--nr` fragt er nach der Nummer (Vorgabe `1`); ohne
Terminal ist `--nr` Pflicht.

| In der ZIP | Inhalt |
|---|---|
| `info.json` | Run-ID, Name, Exportzeit |
| `db/<tabelle>.csv` | alle Zeilen der Story aus jeder Tabelle mit `run_id` (alle Revisionen, auch archivierte Einträge) sowie System-Prompts, Modell-, Prompt-Set- und Tracking-Einstellung |
| `logs/` | alle `Backend/logs/story-game*`, auch rotierte, ungefiltert |
| `config/app.toml` | Anwendungskonfiguration |

Spielerkennungen (`issuer`, `subject`, `created_by`, `updated_by`) stehen nur als
Pseudonym darin, Bilddaten der Szenenbilder und Secrets gar nicht. Die Logs sind
nicht gefiltert, weil die Zeilen vom Spielstart noch keine `run_id` tragen: Im
Logmodus `debug` enthält die ZIP deshalb auch Texte anderer Stories.

## Globale Optionen

Globale Optionen werden vor dem Subcommand angegeben:

```bash
./story-starter --compose-file compose.yaml status
./story-starter --project-name story-game-dev status
```

Die Host-Ports bleiben über die Compose-Umgebungsvariablen konfigurierbar,
insbesondere `BACKEND_HOST_PORT`, `POSTGRES_HOST_PORT`, `FRONTEND_HOST_PORT`,
`KEYCLOAK_HOST_PORT` und `PROXY_HOST_PORT`. Ohne `--env-file` verwendet der
Launcher die projektweite Standarddatei `configs/docker/docker.env`.

## Inhaltslog ansehen

`content-log` startet die eigenständige Log-Ansicht
([`docs/tools/content-log-web.md`](../../tools/content-log-web.md)) und öffnet
den Browser. Der Befehl braucht kein Docker und keine laufende Umgebung; er läuft
bis Strg+C:

```bash
./story-starter content-log
./story-starter content-log --port 9000 --no-open
./story-starter content-log --log pfad/zu/story-game.content.jsonl
./story-starter content-log --log-file pfad/story-game.log --analysis-file pfad/story-game.debug.jsonl
```

Neben der Inhaltsdatei liest die Ansicht optional `story-game.log` und
`story-game.debug.jsonl` (Status, Fehler, Hinweise je Versuch); `--log-file` und
`--analysis-file` wählen andere Dateien. Fehlen sie, entfällt nur diese
Information.

## Android-App bauen (`apk`)

`apk` baut die [Android-App](android-app.md) auf diesem Rechner: Er holt die
Pakete (`npm ci`), baut den Web-Teil, übernimmt ihn in das Android-Projekt
(`cap sync`) und baut mit dem Gradle-Wrapper in `apk/android/`. Die fertige Datei
liegt in `apk/releases/`, z. B. `story-game-0.3.0-release.apk`; am Ende nennt er
Pfad, Version und `versionCode`. Frühere Versionen bleiben dort liegen, dieselbe
Version wird ersetzt. Git übergeht den Ordner. Docker ist nicht nötig.

```bash
./story-starter apk --host <Backend-Domain> --keystore ~/sicher/story-game.keystore
./story-starter apk --host <Backend-Domain> --debug
```

Unter Windows: `python story-starter apk …`.

Voraussetzungen:

- Node.js 24 oder neuer mit `npm` und `npx`,
- ein JDK 21 oder neuer (`JAVA_HOME` oder `java` im Pfad),
- das Android-SDK mit den Paketen `platforms;android-37.0` und
  `build-tools;36.0.0`. Es wird über `ANDROID_HOME` oder `ANDROID_SDK_ROOT`
  gefunden, sonst dort, wo Android Studio es ablegt.

Fehlt etwas, nennt der Befehl vor dem Bau alles, was zu tun ist; SDK-Pakete
installiert er nicht. `npm ci` und Gradle laden beim Bauen Bibliotheken aus dem
Internet.

| Angabe | Option | Umgebungsvariable |
|---|---|---|
| Domain des Backends, ohne `https://` | `--host` | `STORY_GAME_HOST` |
| Signaturschlüssel | `--keystore` | `STORY_GAME_KEYSTORE` |
| Passwort | keine | `STORY_GAME_KEYSTORE_PASSWORD`, sonst verdeckte Abfrage |
| Alias, Standard `storygame` | keine | `STORY_GAME_KEY_ALIAS` |
| Passwort des Schlüssels, Standard wie oben | keine | `STORY_GAME_KEY_PASSWORD` |

Die Signatur-Angaben erhält nur Gradle, nicht `npm`.

`--debug` baut ohne Signaturschlüssel zum Ausprobieren. Diese Ausgabe hat eine
eigene Kennung (endet auf `.debug`) und lässt sich neben der echten App
installieren. Für ein Update siehe
[Neue Ausgabe](../../../apk/README.md#neue-ausgabe).

## Extraktions-Vergleichstool (`bench`)

`bench` startet [`tools/extraction_bench`](../../tools/extraction-bench.md) ohne
venv-Aktivierung (auch in fish) und ohne DSN-/URL-Eingabe. Alle weiteren
Argumente gehen unverändert an das Tool; `./story-starter bench --help` zeigt
dessen Hilfe. Der Befehl braucht kein Docker-Compose, aber die Umgebung
(`./story-starter start`) muss für `run` laufen:

```bash
./story-starter bench list
./story-starter bench run --last 1 --variants V0,V1 --repeat 1
./story-starter bench report --format markdown -o bench-report.md
./story-starter bench compare --variants V4,V5
```

- Gestartet wird `.venv/bin/python -m tools.extraction_bench` (Windows:
  `.venv/Scripts/python.exe`) im Repository-Root; der Exit-Code wird
  durchgereicht. Fehlt `.venv`, nennt die Fehlermeldung die Einrichtung
  (`python3 -m venv .venv` und `.venv/bin/pip install -e Backend`).
- `STORY_GAME_POSTGRES_DSN` wird für den Kindprozess gesetzt, falls nicht schon
  gesetzt. Der Wert folgt `compose.yaml` (`POSTGRES_USER`, `POSTGRES_PASSWORD`,
  `POSTGRES_HOST_PORT`, `POSTGRES_DB`; Quelle: Shell-Umgebung, dann
  `--env-file`/`configs/docker/docker.env`, dann Standardwerte) mit Host
  `localhost`. Das Passwort wird nicht ausgegeben.
- Nur bei `run` wird `--lmstudio-url` ergänzt, wenn es nicht angegeben ist:
  `STORY_GAME_BENCH_LMSTUDIO_URL` oder `http://localhost:1234/v1`.
