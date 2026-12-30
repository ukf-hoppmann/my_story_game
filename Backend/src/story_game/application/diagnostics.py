"""Application-owned diagnostics port: three channels with different safety.

- ``record(event)``: Betriebskanal. ``event`` ist ein ``LogEvent``; das Event
  liefert Namen, Stufe und Felder selbst. Es trägt nur sichere, strukturierte
  Metadaten, nie Spielertext, Prompts oder rohe Provider-Antworten, und ist
  in jedem Profil unbedenklich.
- ``trace(step, **fields)``: Analysekanal (nur im Modus ``debug``
  geschrieben). Akzeptiert nur sichere Werte: ``int``, ``float``, ``bool``,
  ``None``, ``StableId``/``UUID``, ``Enum``, ``Ident`` und Tupel/Listen davon.
  Ein normaler ``str`` ist ein Programmierfehler (``TypeError``), weil in
  einem ``str`` Prosa oder Namen stecken könnten.
- ``content(kind, **texte) -> ContentRef``: Inhaltskanal (nur im Modus
  ``debug`` geschrieben). Hier gehört jeder Text hin: Prosa, Prompts,
  Modellantworten, Eingaben, Namen. Die zurückgegebene ``content_id`` darf in
  ``trace()`` stehen und verknüpft Analyse- und Inhaltsdatei.

Domain code never calls the port; the Application layer decides what is
diagnostically relevant, and an infrastructure adapter wired at the
composition root decides where it goes. The Application never asks which
profile is active.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum, StrEnum
from typing import Protocol
from uuid import UUID, uuid4

from story_game.application.llm.contracts import LLMError
from story_game.domain import EntityKind, InvariantCode, RelationKind, StableId


class RefShape(StrEnum):
    """Form of a reference the model wrote — never its value."""

    HANDLE = "handle"  # e3, l5, f13
    LOCAL = "local"  # ne1: letters followed by digits, not a handle
    NAME_LIKE = "name_like"  # only letters and spaces
    OTHER = "other"


_HANDLE = re.compile(r"[elf]\d+")
_LOCAL = re.compile(r"[a-z]+\d+", re.IGNORECASE)


def ref_shape(value: str) -> RefShape:
    """Classify a model-written reference so the log needs not carry its value."""
    if _HANDLE.fullmatch(value):
        return RefShape.HANDLE
    if _LOCAL.fullmatch(value):
        return RefShape.LOCAL
    if value.strip() and all(char.isalpha() or char.isspace() for char in value):
        return RefShape.NAME_LIKE
    return RefShape.OTHER


class EventLevel(StrEnum):
    """Stufe eines Betriebs-Events."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class LogEvent(Protocol):
    """Ein typisiertes Betriebs-Event, das Namen, Stufe und Felder selbst liefert."""

    def log_name(self) -> str: ...

    def log_level(self) -> EventLevel: ...

    def log_fields(self) -> Mapping[str, object]: ...


def present(**fields: object) -> dict[str, object]:
    """Felder ohne ``None``-Werte (ein fehlender Wert bleibt aus der Zeile weg)."""

    return {key: value for key, value in fields.items() if value is not None}


_IDENT = re.compile(r"[a-z0-9][a-z0-9_.\-]{0,63}")


@dataclass(frozen=True, slots=True)
class Ident:
    """Kurzer Bezeichner mit festem Muster, vom Entwickler vergeben.

    Nur für feste Bezeichner wie Aufgaben-, Bereichs- oder Fehlerarten
    gedacht (Kleinbuchstaben, Ziffern, ``_ . -``, höchstens 64 Zeichen; auch Hex-IDs wie
    ``call_id``).
    Wer hier Spieler- oder Modelltext hineinreicht, bricht die Regel des
    Analysekanals.
    """

    value: str

    def __post_init__(self) -> None:
        if not _IDENT.fullmatch(self.value):
            raise ValueError(f"Kein gültiger Ident: {self.value!r}")


def short_hash(text: str) -> str:
    """First 12 hex characters of the SHA-256 of ``text``.

    Only for whole messages or sections, never for names: a short text can be
    recomputed from its hash.
    """

    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def ident_or_hash(value: str) -> Ident:
    """``Ident`` of a developer-authored ID, or ``h-<hash>`` if it does not fit."""

    try:
        return Ident(value)
    except ValueError:
        return Ident(f"h-{short_hash(value)}")


@dataclass(frozen=True, slots=True)
class ContentRef:
    """Verweis auf einen Eintrag der Inhaltsdatei."""

    content_id: str


def new_content_ref() -> ContentRef:
    return ContentRef(uuid4().hex)


SafeValue = int | float | bool | None | StableId | UUID | Enum | Ident | tuple | list


def _render_safe(value: object, name: str) -> object:
    if value is None or isinstance(value, bool | int | float):
        return value
    if isinstance(value, StableId):
        return str(value.value)
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, Enum):
        return value.value if isinstance(value.value, int | str) else value.name
    if isinstance(value, Ident):
        return value.value
    if isinstance(value, ContentRef):
        return value.content_id
    if isinstance(value, tuple | list):
        return [_render_safe(item, name) for item in value]
    raise TypeError(
        f"trace()-Feld {name!r}: {type(value).__name__} ist kein sicherer Wert. "
        "Erlaubt sind int, float, bool, None, StableId/UUID, Enum, Ident, "
        "ContentRef und Tupel/Listen davon; Text gehört in content()."
    )


def safe_fields(fields: Mapping[str, object]) -> dict[str, object]:
    """Prüft und rendert die Felder eines ``trace()``-Aufrufs (``TypeError`` sonst)."""

    return {name: _render_safe(value, name) for name, value in fields.items()}


@dataclass(frozen=True, slots=True)
class ModelCallFailed:
    """A configured model call returned an expected, typed failure."""

    task: str
    error: LLMError
    run_id: str | None = None

    def log_name(self) -> str:
        return "model_call_failed"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING if self.error.retryable else EventLevel.ERROR

    def log_fields(self) -> Mapping[str, object]:
        return present(
            task=self.task,
            error_kind=self.error.kind.value,
            error_message=self.error.message,
            retryable=self.error.retryable,
            run_id=self.run_id,
        )


@dataclass(frozen=True, slots=True)
class SummaryGenerationFailed:
    """The rolling summary could not be produced; the turn commits regardless.

    Kept distinct from ``ModelCallFailed`` because a failed summary call
    deliberately does not fail the turn (see TASK-023) — a reader of the
    log needs to tell the two situations apart without inspecting ``task``.
    """

    error: LLMError
    run_id: str | None = None

    def log_name(self) -> str:
        return "summary_generation_failed"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return present(
            error_kind=self.error.kind.value,
            error_message=self.error.message,
            retryable=self.error.retryable,
            run_id=self.run_id,
        )


@dataclass(frozen=True, slots=True)
class MainQuestCallFailed:
    """A main-quest call failed twice; the turn or game start goes on without it."""

    call: str
    """The prompt task of the call: ``main_quest_check`` or ``main_quest_next``."""
    error_kind: str

    def log_name(self) -> str:
        return "main_quest_failed"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return present(call=self.call, error_kind=self.error_kind)


@dataclass(frozen=True, slots=True)
class WorldTidyFailed:
    """The tidying of a turn was left out; the turn goes on without it."""

    error_kind: str

    def log_name(self) -> str:
        return "world_tidy_failed"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return present(error_kind=self.error_kind)


@dataclass(frozen=True, slots=True)
class ProposalRejected:
    """A turn or initialization proposal was discarded as a whole.

    ``reason`` is only ever a domain rejection text (``world.py``), which
    contains no model text. A rejection caused by a model-written reference
    carries ``area`` (e.g. ``new_entities``) and ``ref_shape`` instead, never
    the reference itself.

    A domain rejection additionally names the violated invariant (``code``)
    and, when the offending proposal item is known, its ``area`` and ``index``
    in the proposal. For a link item: ``link_kind``, the entity kinds of source
    and target and whether each is new in this proposal. ``lost_items`` counts
    the other items of the proposal that were discarded with it. All fields are
    free of model text.
    """

    reason: str | None = None
    area: str | None = None
    ref_shape: RefShape | None = None
    code: InvariantCode | None = None
    index: int | None = None
    link_kind: RelationKind | None = None
    source_kind: EntityKind | None = None
    target_kind: EntityKind | None = None
    source_new: bool | None = None
    target_new: bool | None = None
    lost_items: int | None = None
    run_id: str | None = None

    def log_name(self) -> str:
        return "proposal_rejected"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return present(
            reason=self.reason,
            area=self.area,
            ref_shape=None if self.ref_shape is None else self.ref_shape.value,
            code=None if self.code is None else self.code.value,
            index=self.index,
            link_kind=None if self.link_kind is None else self.link_kind.value,
            source_kind=None if self.source_kind is None else self.source_kind.value,
            target_kind=None if self.target_kind is None else self.target_kind.value,
            source_new=self.source_new,
            target_new=self.target_new,
            lost_items=self.lost_items,
            run_id=self.run_id,
        )


class DropCause(StrEnum):
    """Why a proposal item was left out of an approved turn."""

    UNKNOWN_REFERENCE = "unknown_reference"
    INVARIANT = "invariant"
    DEPENDENCY = "dependency"
    PAIR = "pair"
    CONFLICT = "conflict"
    DUPLICATE_NAME = "duplicate_name"
    """A new entity that already exists under its name; redirected, not lost."""
    SAME_AS = "same_as"
    """A new entity the model itself marks as an existing one; redirected too."""
    BODY_PART = "body_part"
    """A new item that is only a body part or gesture of a character."""
    NOT_A_THING = "not_a_thing"
    """A new item the model itself classifies as no thing of its own."""
    STILL_IN_USE = "still_in_use"
    """A deactivation of an item the same proposal updates or links."""
    LOCATION_WITHOUT_SUCCESSOR = "location_without_successor"
    """A removed whereabouts of a being or an item that gets no new one."""
    DUPLICATE = "duplicate"
    """A new fact or link that equals one still active after the turn."""
    SUPERSEDED = "superseded"
    """A whereabouts of an item that another one of the same proposal outweighs."""
    ONLY_MENTIONED = "only_mentioned"
    """A new item without whereabouts that only direct speech speaks of."""
    RETURNED = "returned"
    """A new item that was left behind earlier and is active again; redirected."""
    OVER_LIMIT = "over_limit"
    """A tidying proposal beyond the number one pass may remove."""


class ProposalOrigin(StrEnum):
    """Which kind of proposal a world-change approval handled."""

    TURN = "turn"
    INITIAL_WORLD = "initial_world"


@dataclass(frozen=True, slots=True)
class ProposalItemDropped:
    """One item of a turn proposal was dropped, the rest went on.

    ``area`` and ``index`` name the item in the proposal, ``code`` the violated
    invariant (for an unknown reference the matching ``*_unknown`` code) and
    ``cause`` why it was dropped. ``dependency`` is the (area, index) of the
    item it fell with: the new entity it referred to, the other half of a move
    or the contradicting item. For an entity item ``entity_kind``, for a link
    item ``link_kind``, the kinds of source and target and whether each is new.
    ``ref_shape`` is the form of an unresolvable reference, never its value.
    ``content_id`` points to the item's text in the content file. Everything
    else is free of model text.
    """

    area: str
    index: int | None = None
    proposal: ProposalOrigin = ProposalOrigin.TURN
    code: InvariantCode | None = None
    cause: DropCause | None = None
    ref_shape: RefShape | None = None
    dependency: tuple[str, int] | None = None
    entity_kind: EntityKind | None = None
    link_kind: RelationKind | None = None
    source_kind: EntityKind | None = None
    target_kind: EntityKind | None = None
    source_new: bool | None = None
    target_new: bool | None = None
    content_id: str | None = None
    run_id: str | None = None

    def log_name(self) -> str:
        return "proposal_item_dropped"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return present(
            proposal=self.proposal.value,
            area=self.area,
            index=self.index,
            code=None if self.code is None else self.code.value,
            cause=None if self.cause is None else self.cause.value,
            ref_shape=None if self.ref_shape is None else self.ref_shape.value,
            dependency_area=None if self.dependency is None else self.dependency[0],
            dependency_index=None if self.dependency is None else self.dependency[1],
            entity_kind=None if self.entity_kind is None else self.entity_kind.value,
            link_kind=None if self.link_kind is None else self.link_kind.value,
            source_kind=None if self.source_kind is None else self.source_kind.value,
            target_kind=None if self.target_kind is None else self.target_kind.value,
            source_new=self.source_new,
            target_new=self.target_new,
            content_id=self.content_id,
            run_id=self.run_id,
        )


class CleanCause(StrEnum):
    """Why an item that was not dropped was still changed."""

    MOMENTARY_CONDITION = "momentary_condition"
    UNKNOWN_CONDITION = "unknown_condition"
    """An ended condition the entity does not have."""
    HANDLE_IN_TEXT = "handle_in_text"
    """A handle of the call in a text, replaced by the name of its entity."""
    FOLLOWED_SCENE = "followed_scene"
    """A removed place without a new one, completed by the main scene location."""
    CHARACTER_DESCRIPTION = "character_description"
    """A description for a character; only the user writes one."""
    UNUSABLE_PROFILE_TEXT = "unusable_profile_text"
    """A placeholder, a text that is too long, or a profile for another kind."""
    PROFILE_ALREADY_FILLED = "profile_already_filled"
    """A text for a profile field that already says something else."""
    UNUSABLE_NAME = "unusable_name"
    """No proper name, or the name of someone else."""
    PLACED_IN_SCENE = "placed_in_scene"
    """An item put on an item, or new without whereabouts, got one."""


@dataclass(frozen=True, slots=True)
class ProposalItemCleaned:
    """Something in a proposal item was changed, the item itself went on.

    ``area`` and ``index`` name the item, ``count`` how many parts ``cause``
    removed, replaced or (``followed_scene``, ``placed_in_scene``) added. ``content_id`` points to
    their text in the content file.
    """

    area: str
    index: int
    cause: CleanCause
    count: int
    proposal: ProposalOrigin = ProposalOrigin.TURN
    content_id: str | None = None
    run_id: str | None = None

    def log_name(self) -> str:
        return "proposal_item_cleaned"

    def log_level(self) -> EventLevel:
        return EventLevel.INFO

    def log_fields(self) -> Mapping[str, object]:
        return present(
            proposal=self.proposal.value,
            area=self.area,
            index=self.index,
            cause=self.cause.value,
            count=self.count,
            content_id=self.content_id,
            run_id=self.run_id,
        )


@dataclass(frozen=True, slots=True)
class ProposalApproved:
    """Counts of one approved turn proposal (one per turn, always).

    ``approved`` and ``dropped`` count proposal items. Counts only, no text.
    """

    approved: int
    dropped: int
    proposal: ProposalOrigin = ProposalOrigin.TURN
    run_id: str | None = None

    def log_name(self) -> str:
        return "proposal_approved"

    def log_level(self) -> EventLevel:
        return EventLevel.INFO

    def log_fields(self) -> Mapping[str, object]:
        return present(
            proposal=self.proposal.value,
            approved=self.approved,
            dropped=self.dropped,
            run_id=self.run_id,
        )


@dataclass(frozen=True, slots=True)
class ProposalPartiallyApproved:
    """Summary of a turn proposal of which items were dropped (one per turn).

    Recorded only when something was dropped. Counts only.
    """

    approved: int
    dropped: int
    proposal: ProposalOrigin = ProposalOrigin.TURN
    run_id: str | None = None

    def log_name(self) -> str:
        return "proposal_partially_approved"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return present(
            proposal=self.proposal.value,
            approved=self.approved,
            dropped=self.dropped,
            run_id=self.run_id,
        )


@dataclass(frozen=True, slots=True)
class RevisionConflict:
    """A write lost its expected-revision race."""

    detail: str
    run_id: str | None = None

    def log_name(self) -> str:
        return "revision_conflict"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return present(detail=self.detail, run_id=self.run_id)


@dataclass(frozen=True, slots=True)
class WorldTrackingSettingUnavailable:
    """The world-tracking switch could not be read; the game kept tracking."""

    def log_name(self) -> str:
        return "world_tracking_setting_unavailable"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return {}


@dataclass(frozen=True, slots=True)
class StorySummarySettingUnavailable:
    """The summary interval could not be read; the configured default applied."""

    def log_name(self) -> str:
        return "story_summary_setting_unavailable"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return {}


@dataclass(frozen=True, slots=True)
class ImageAccountImportFailed:
    """The accounts of the secrets file were not taken over at the start."""

    reason: str
    """The kind of the failure, never a value of the file."""

    def log_name(self) -> str:
        return "image_account_import_failed"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return {"reason": self.reason}


@dataclass(frozen=True, slots=True)
class LoginFailed:
    """A login could not be started or completed; the browser only learns that it failed."""

    reason: str
    """The kind of the failure."""
    message: str
    """What was wrong, without any code, token, session id, or secret."""

    def log_name(self) -> str:
        return "login_failed"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return {"reason": self.reason, "message": self.message}


@dataclass(frozen=True, slots=True)
class TurnScheduleSettingUnavailable:
    """The turn schedule could not be read; the turn ran with the default."""

    def log_name(self) -> str:
        return "turn_schedule_setting_unavailable"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return {}


@dataclass(frozen=True, slots=True)
class FrontendToolingError:
    """A frontend-side failure that never reached the backend as a typed API
    error (TASK-030): a network failure, a JSON-parse failure, or a
    synchronous JS exception thrown before a request was even dispatched.

    Reported by the frontend itself via a dedicated, authenticated endpoint
    (``POST /api/v1/diagnostics/frontend-errors``) — deliberately excluding
    ``401``s, which the frontend handles as a forced re-login instead, since
    at that point no valid session remains to authenticate the report with.
    ``source`` is a short, developer-authored label identifying the call
    site (e.g. ``"wizard.handleCreateProposal"``), never free text; ``message``
    is the underlying JS/browser error text, bounded by the API schema.
    """

    source: str
    message: str
    url: str | None = None
    user_agent: str | None = None

    def log_name(self) -> str:
        return "frontend_tooling_error"

    def log_level(self) -> EventLevel:
        return EventLevel.WARNING

    def log_fields(self) -> Mapping[str, object]:
        return present(
            source=self.source,
            message=self.message,
            url=self.url,
            user_agent=self.user_agent,
        )


DiagnosticEvent = (
    ModelCallFailed
    | SummaryGenerationFailed
    | MainQuestCallFailed
    | WorldTidyFailed
    | ProposalRejected
    | ProposalItemDropped
    | ProposalItemCleaned
    | ProposalApproved
    | ProposalPartiallyApproved
    | RevisionConflict
    | WorldTrackingSettingUnavailable
    | StorySummarySettingUnavailable
    | TurnScheduleSettingUnavailable
    | ImageAccountImportFailed
    | LoginFailed
    | FrontendToolingError
)


class DiagnosticsLog(Protocol):
    """Narrow application-owned diagnostics boundary, implemented by infrastructure."""

    def record(self, event: LogEvent) -> None:
        """Betriebskanal: ein typisiertes, unbedenkliches Event."""
        ...

    def trace(self, step: str, **fields: object) -> None:
        """Analysekanal: nur sichere Werte (siehe Modul-Docstring), sonst ``TypeError``."""
        ...

    def content(self, kind: str, **texts: object) -> ContentRef:
        """Inhaltskanal: Text jeder Art; liefert die ``content_id`` zum Verweisen."""
        ...


class NullDiagnosticsLog:
    """A ``DiagnosticsLog`` that discards everything.

    Used as the default so existing callers and tests are not forced to
    wire a real adapter everywhere logging is not the point of the test.
    """

    def record(self, event: LogEvent) -> None:  # noqa: D102 - Protocol impl
        return None

    def trace(self, step: str, **fields: object) -> None:  # noqa: D102 - Protocol impl
        safe_fields(fields)  # a programming error must show up in every test

    def content(self, kind: str, **texts: object) -> ContentRef:  # noqa: D102
        return new_content_ref()


__all__ = [
    "ContentRef",
    "DiagnosticEvent",
    "DiagnosticsLog",
    "EventLevel",
    "FrontendToolingError",
    "Ident",
    "LogEvent",
    "MainQuestCallFailed",
    "WorldTidyFailed",
    "ModelCallFailed",
    "NullDiagnosticsLog",
    "ProposalItemDropped",
    "ProposalItemCleaned",
    "CleanCause",
    "ProposalApproved",
    "ProposalPartiallyApproved",
    "DropCause",
    "ProposalRejected",
    "RefShape",
    "RevisionConflict",
    "SummaryGenerationFailed",
    "StorySummarySettingUnavailable",
    "TurnScheduleSettingUnavailable",
    "ImageAccountImportFailed",
    "LoginFailed",
    "WorldTrackingSettingUnavailable",
    "ident_or_hash",
    "new_content_ref",
    "present",
    "ref_shape",
    "safe_fields",
    "short_hash",
]
