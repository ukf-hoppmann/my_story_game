# Scope: android-app

The Android app in `apk/`: its own user interface inside the APK, driving the
existing backend. Applies in addition to `architecture.md`, never instead of it.

## Responsibilities

| Concern | Owner | Others do | Others don't | Details |
|---|---|---|---|---|
| Flow of playing, wizard, goals, world, settings | `Frontend-Web/src/features/` | Show it in their own screens | Build it a second time | [Catalog](../interfaces/catalog-frontend.md) |
| Server data | `Frontend-Web/src/api/` | Read and change it through `api/` | Call the backend directly | [http-api.md](../interfaces/http-api.md) |
| Screens and parts of the app | `apk/src/` | - | Import screens of the website | This file |
| Device functions (session storage, unlocking, login window, back button) | `apk/src/native/` | Use its typed functions | Import a Capacitor plugin elsewhere | This file |

## Rules

1. The app MUST import from `Frontend-Web/src` only the folders `api`,
   `features`, `components`, `icons`, `utils`, `i18n`, and `styles`, never
   `routes` or `app`. The website MUST NOT import from `apk/`.
   Enforced by: a test in `apk/tests`.
2. Imports inside `apk/src` MUST point in one direction: `app` → `screens` →
   `ui` → `native`, `i18n`. A screen MUST NOT import from another screen; only
   `app` puts screens together.
3. What both user interfaces need MUST move to the shared folder that owns it
   in `Frontend-Web/src`, in the same change, without changing the website.
   Shared folders MUST NOT contain a branch for the app.
4. Rules 2, 3, 4, 6, and 7 of the scope [frontend](frontend.md) apply to
   `apk/src` as well. Texts only the app needs live in `apk/src/i18n/`.
5. The session token MUST be stored only through the session vault, encrypted
   with a key of the Android Keystore. It MUST NOT reach `localStorage`, a log,
   a URL, or an error report. The app MUST NOT see or store the password.
6. The login page MUST open in the browser window over the app (Custom Tab),
   never in the app's web view.
7. The address of the backend MUST come from the build, never from the
   repository.
