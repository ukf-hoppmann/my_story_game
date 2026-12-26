# Scope: frontend

The web frontend in `Frontend-Web/src/`. Applies in addition to
`architecture.md`, never instead of it. The reusable building blocks are listed
in [catalog-frontend.md](../interfaces/catalog-frontend.md).

## Responsibilities

| Concern | Owner | Others do | Others don't | Details |
|---|---|---|---|---|
| Behavior over time | Hooks | Components show data and pass events on | Keep such behavior in a component | [Catalog](../interfaces/catalog-frontend.md) |
| Calculations and rules of the UI | Plain functions without React, with their own tests | Call them | Calculate inside a component | [Catalog](../interfaces/catalog-frontend.md) |
| Server data | `api/` | Read and change it through `api/` | Keep a second copy | [http-api.md](../interfaces/http-api.md) |
| Rules of the game | Backend | Show the outcome | Decide when something changes a run or causes costs (except automatic scene images) | [http-api.md](../interfaces/http-api.md) |
| UI parts needed in several places | `components/` | Reuse them | Build them again | [Catalog](../interfaces/catalog-frontend.md) |
| Visible text | Translation files | Use translation keys | Write it into components | [Catalog](../interfaces/catalog-frontend.md) |

## Rules

1. Imports MUST point in one direction: `routes` → `app` → `features` →
   `components` → `api`, `icons`, `utils`, `i18n`. A screen MUST NOT import
   from another screen. Enforced by a test.
   Enforced by: `Frontend-Web/tests/implementation/unit/importDirection.test.ts`.
2. A component shows data and passes events on. Behavior over time (polling, a
   running turn, scroll position, remembered choices) MUST live in a hook. A
   calculation or rule MUST be a plain function without React and have its own
   tests.
3. Server data MUST be read and changed only through `api/`. A component MUST
   NOT keep a second copy of it; an unsaved form draft is not a copy.
4. The backend decides every rule of the game. The frontend MUST NOT decide
   when something happens that changes a run or causes costs. Only exception:
   automatic scene images. A further exception needs the owner's approval.
5. A UI part needed in a second place MUST move to `components/` and into
   `catalog-frontend.md` in the same change.
6. A component SHOULD have one task. There is no line limit.
7. Visible text MUST come from the translation files.
