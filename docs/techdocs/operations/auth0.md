# Auth0

Online meldet man sich über Auth0 an; lokal ist [Keycloak](keycloak.md) der
Standard. Die Einstellungen des Backends stehen unter
[Konfiguration](../configuration.md#anmeldung-über-auth0). Menünamen in Auth0
können sich ändern.

## Einrichten

1. **Anwendung:** *Applications → Applications → Create Application*, Typ
   *Regular Web Application*.
2. **Adressen** im Tab *Settings*, je Liste mit Komma getrennt:

   | Feld | Werte |
   |---|---|
   | *Allowed Callback URLs* | `http://storygame.localhost/api/v1/auth/callback`, `https://<Backend-Domain>/api/v1/auth/callback` |
   | *Allowed Logout URLs* | `http://storygame.localhost/`, `https://<Frontend-Domain>/` |

3. **Nutzer und Rolle:** *User Management → Roles* die Rolle `admin` anlegen,
   unter *Users* die Nutzer anlegen und der Rolle zuweisen.
4. **Action:** *Actions → Library → Create Action → Build from scratch*, Trigger
   *Post Login*, dann *Deploy*:

   ```js
   exports.onExecutePostLogin = async (event, api) => {
     api.idToken.setCustomClaim("https://story-game/roles", event.authorization?.roles ?? []);
   };
   ```

   Danach unter *Actions → Triggers → post-login* die Action in den Ablauf ziehen
   und *Apply* klicken. Ohne diesen Schritt hat niemand die Rolle `admin`.
5. **Nur Eingeladene:** bei der Verbindung *Username-Password-Authentication*
   *Disable Sign Ups* einschalten und die *Default App* abschalten. Bei der
   Anwendung im Tab *Connections* `google-oauth2` ausschalten, sonst kann sich
   jeder mit einem Google-Konto anmelden.

## Lokal gegen Auth0 starten

Die Werte in `.env.local` im Projektordner ablegen (von Git ignoriert). Die
Domain zeigt Auth0 ohne `https://`; im Issuer gehören `https://` davor und `/`
dahinter. Keine Anführungszeichen setzen.

```bash
STORY_GAME_AUTH_PROVIDER=auth0
STORY_GAME_AUTH_ISSUER=https://<Tenant-Domain>/
STORY_GAME_AUTH_INTERNAL_URL=
STORY_GAME_AUTH_CLIENT_ID=<Client-ID>
STORY_GAME_AUTH_CLIENT_SECRET=<Client-Secret>
```

`story-starter` liest diese Datei nicht selbst; die Werte kommen aus der Shell.

fish:

```bash
env (grep '^STORY_GAME_' .env.local) ./story-starter upgrade
```

bash oder zsh:

```bash
(set -a; . ./.env.local; ./story-starter upgrade)
```

Zurück zu Keycloak: `./story-starter upgrade` ohne die Werte. Spiele gehören zum
Anbieter: Unter Auth0 sind die Spiele der Keycloak-Nutzer nicht sichtbar, sie
bleiben erhalten.

## Typische Probleme

| Symptom | Ursache und Abhilfe |
|---|---|
| „Server nicht erreichbar“, im Log `Invalid JWKS URI scheme` | Beim Issuer fehlt `https://`, er steht in Anführungszeichen, oder `STORY_GAME_AUTH_INTERNAL_URL` ist nicht leer |
| Anmeldung läuft weiter über Keycloak | Die Werte waren beim Start nicht in der Shell |
| Angemeldet, aber ohne Einstellungen | Action nicht im Ablauf oder Rolle nicht zugewiesen; danach ab- und neu anmelden |
