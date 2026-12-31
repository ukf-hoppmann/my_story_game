# Render (Backend online)

Das Backend läuft bei Render aus `Backend/Dockerfile`, die Datenbank bei
[Neon](neon.md), die Anmeldung über [Auth0](auth0.md). Menünamen bei Render
können sich ändern.

## Web Service anlegen

| Einstellung | Wert |
|---|---|
| Art | *Web Service*, Sprache *Docker* |
| Repository, Branch | dieses Repository, `main` |
| Root Directory | `Backend` |
| Region | Frankfurt |
| Instance Type | Free |
| Auto-Deploy | aus: bereitgestellt wird von Hand (*Manual Deploy*) |
| Health Check Path | `/health` |

## Secret Files

| Dateiname | Inhalt |
|---|---|
| `llm.toml` | Kopie von `Backend/configs/llm.toml` |
| `llm.secrets.toml` | wie `llm.secrets.toml.example`, mit dem Gemini-Key |

Beide liegen im Container unter `/etc/secrets/`; die Secrets werden neben
`llm.toml` gelesen. Ändert sich `llm.toml` im Repository, die Kopie erneuern.

## Umgebungsvariablen

| Name | Wert |
|---|---|
| `PORT` | `8000` (darauf lauscht das Image) |
| `STORY_GAME_CONFIG_PATH` | `configs/app.online.toml` |
| `STORY_GAME_LLM_CONFIG_PATH` | `/etc/secrets/llm.toml` |
| `STORY_GAME_POSTGRES_DSN` | Adresse von Neon |
| `STORY_GAME_AUTH_PROVIDER` | `auth0` |
| `STORY_GAME_AUTH_ISSUER` | `https://<Tenant-Domain>/` |
| `STORY_GAME_AUTH_CLIENT_ID` | Client-ID aus Auth0 |
| `STORY_GAME_AUTH_CLIENT_SECRET` | Client-Secret aus Auth0 |
| `STORY_GAME_PUBLIC_URL` | `https://api.hopploh.de` |
| `STORY_GAME_FRONTEND_URL` | `https://story.hopploh.de` |
| `STORY_GAME_CORS_ALLOWED_ORIGINS` | `https://story.hopploh.de` |

## Online-Konfiguration

`configs/app.online.toml`: Szenenbilder aus, Logmodus zunächst `debug`. Der
Modus hält Prompts und Geschichtentexte fest und ist vor anderen Spielern auf
`prod` zu stellen. Die Logdateien im Container gehen bei jedem Neustart verloren;
lesbar bleibt die Konsole bei Render.

## Erster Start

Nach dem Deploy antwortet `https://<Dienst>.onrender.com/health` mit
`"status":"ok"`. Anmelden geht erst, wenn Frontend und Domain eingerichtet sind.
Die neue Datenbank wählt für alle Aufgaben LM Studio; online in den
Einstellungen auf Gemini umstellen.

Der Gratis-Dienst schläft nach 15 Minuten ohne Anfragen; das Aufwachen dauert
etwa eine Minute. Dabei gehen unbestätigte Spielvorschläge verloren.
