# my_story_game

Ein KI-gestütztes Textabenteuer. Eine Spielerin oder ein Spieler beschreibt
eine Ausgangslage, ein Sprachmodell erzählt die Geschichte Zug für Zug, und die
Anwendung hält den Spielzustand (Figuren, Orte, Fakten, Ziele) als kanonischen
Zustand selbst fest. Zu jeder Szene lässt sich optional ein Bild erzeugen.

## Auf einen Blick

| Was | Wert |
| --- | --- |
| App (Browser) | `http://storygame.localhost/` |
| Backend-API (über Proxy) | `http://storygame.localhost/api/`, Swagger unter `http://backend.storygame.localhost/docs` |
| Backend direkt (Health) | `http://localhost:8001/health` |
| Keycloak (Login, über Proxy) | `http://auth.storygame.localhost/` |
| Keycloak-Admin-Konsole | `http://localhost:8082` (`admin` / `admin`) |
| Realm / Client | `story-game` / `story-game-backend` |
| Start | `./story-starter start` |

Ports und weitere Werte stehen in `configs/docker/docker.env`.

## Test-Nutzer

Das lokale Keycloak importiert beim ersten Start vier Nutzer:

| Benutzername | Passwort | Rolle |
| --- | --- | --- |
| `player-one` | `player-one` | Spieler |
| `player-two` | `player-two` | Spieler |
| `TestAdmin` | `TestAdmin` | `admin` (sieht zusätzlich die Einstellungsseite) |
| `admin` | `admin` | `admin` (sieht zusätzlich die Einstellungsseite) |

Mit zwei Browserfenstern (oder einem im Inkognito-Modus) lassen sich zwei
Spieler parallel mit getrennten Spielständen ausprobieren. Mehr dazu unter
[Keycloak](docs/techdocs/operations/keycloak.md). Anmeldung über Auth0:
[Auth0](docs/techdocs/operations/auth0.md).

## Voraussetzungen

- Docker mit Docker Compose
- Python 3.13 (für den Starter `./story-starter` und die Backend-Tests)
- Node 24 (nur für Frontend-Tests außerhalb von Docker)
- Mindestens ein Sprachmodell-Anbieter: LM Studio lokal (Standard), Groq oder
  Gemini (API-Key nötig, siehe [Konfiguration](docs/techdocs/configuration.md))
- Optional für Szenenbilder: ein Modal-Zugang

## Installation

1. Repository klonen.
2. Geheimnisse anlegen (nur wenn benötigt):
   - `Backend/configs/llm.secrets.toml` aus `llm.secrets.toml.example`
     (nur für Groq/Gemini)
   - `Backend/configs/scene_image.secrets.toml` aus
     `scene_image.secrets.toml.example` (nur für Szenenbilder)
3. Für lokale Modelle LM Studio starten und das gewünschte Modell laden
   ([LM Studio](docs/techdocs/operations/lmstudio.md)).

## Starten

```bash
./story-starter start
```

Danach die App unter `http://storygame.localhost/` öffnen und mit einem der
Test-Nutzer anmelden.

Weitere Befehle:

| Befehl | Wirkung |
| --- | --- |
| `./story-starter stop` | Container stoppen, Daten bleiben erhalten |
| `./story-starter down` | Alles entfernen, auch Volumes (lokale Daten gehen verloren) |
| `./story-starter upgrade` | Backend-Image neu bauen und Container neu erzeugen |
| `./story-starter restart [service]` | Neustart des Stacks oder eines Services |
| `./story-starter status` | Status der Services |
| `./story-starter logs [service] --follow` | Logs ansehen |
| `./story-starter check` | Compose-Datei und Backend-Health prüfen |
| `./story-starter bench list\|run\|report\|compare` | Extraktions-Vergleichstool (nutzt `.venv`) |
| `./story-starter export` | Eine Story mit Historie und Logs als ZIP exportieren |
| `./story-starter apk` | Android-App bauen (Node.js, JDK und Android-SDK, kein Docker) |
| `./story-starter clean` | Story-Datenbank zurücksetzen |
| `./story-starter reset-auth` | Keycloak zurücksetzen und den Realm neu importieren (Nutzer, Rollen) |

Details: [Story-Starter](docs/techdocs/operations/story-starter.md).

## Tests

```bash
cd Backend && pytest
cd Frontend-Web && npm test
```

Typprüfung des Backends mit mypy (Standardstrenge, Einstellungen in
`Backend/pyproject.toml`), ohne Meldungen:

```bash
cd Backend
pip install -e '.[typecheck]'
mypy
```

### Prüfung auf GitHub

Jeder Push auf `main` und `claude/**` wird mit
[`.github/workflows/pruefung.yml`](.github/workflows/pruefung.yml) geprüft, in
drei parallelen Jobs:

| Job | Prüft |
| --- | --- |
| Backend- und Tools-Tests | `pytest` in `Backend/` mit PostgreSQL 16, danach `tools/tests` |
| Typprüfung Backend | `mypy` |
| Frontend | `tsc -b`, `oxlint`, `vitest run` |

Wird im Backend ein anderer Test als die Live-Tests gegen LM Studio
übersprungen (z. B. weil die Datenbank fehlt), ist der Lauf rot.

Das Ergebnis steht auf GitHub unter „Actions“ und als Häkchen oder Kreuz am
Commit. Die Prüfung meldet nur; sie sperrt weder Push noch Merge.

## Dokumentation

- [Architektur](docs/techdocs/architecture.md)
- [Schnittstellen](docs/techdocs/interfaces.md)
- [Konfiguration](docs/techdocs/configuration.md)
- [Betrieb](docs/techdocs/operations.md) mit den Anleitungen je Thema unter
  `docs/techdocs/operations/`
- [Android-App](docs/techdocs/operations/android-app.md) (APK) und ihr
  [Bau](apk/README.md)
- Verbindliche Architekturregeln und Schnittstellenbeschreibungen für die KI:
  [docs/development/architecture.md](docs/development/architecture.md),
  [docs/development/interfaces.md](docs/development/interfaces.md)
