# Scope: utils

<!-- Rules for the technical building blocks outside the layers. Applies in
addition to architecture.md (rule 11). -->

## Responsibilities

| Concern | Owner | Others do | Others don't | Details |
|---|---|---|---|---|
| Logging kit (context, sinks, router, profile builder, settings) | `utils/logging` | Build one `LogRouter` at the composition root and pass it by constructor; bind IDs with `log_context.bind` | Write log lines through `structlog` or ad-hoc handlers, import it from Application code | [catalog-infrastructure](../interfaces/catalog-infrastructure.md) |
| Logging port for the Application | Application (`application/diagnostics.py`) | Call `record`, `trace`, `content` | Know sinks, files, or profiles | [catalog-application](../interfaces/catalog-application.md) |
| Logging adapter of that port | Infrastructure (`infrastructure/diagnostics`) | Translate port calls into router calls | Decide which sinks exist (the profile builder does) | [catalog-infrastructure](../interfaces/catalog-infrastructure.md) |

## Rules

1. Utils code MUST be free of game knowledge and MUST NOT import the layers
   (root rule 11). Enforced by: `tests/architecture/test_utils_is_leaf.py`.
2. What is written is decided only by the sink graph that the profile builder
   assembles from the log mode. Code MUST NOT ask "is debug on?" to decide
   whether to log.
3. Text from the story (prose, prompts, model replies, player input, names)
   MUST reach only the content channel, never the operational or analysis
   channel.
