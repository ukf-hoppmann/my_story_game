"""Resolve persisted prompt selections into task-specific instructions."""

from __future__ import annotations

from dataclasses import dataclass

from story_game.application.image_catalog import PromptStyle
from story_game.domain import GameConfiguration

from .ports import PromptPackageCatalog
from .prompts import PromptDirective, PromptOption, PromptPackageError, PromptTask
from .turn_extraction import ExtractionPart


@dataclass(frozen=True, slots=True)
class ResolvedPromptOption:
    """One package description selected for a known prompt category."""

    category_id: str
    option_id: str
    description: str


@dataclass(frozen=True, slots=True)
class StoryPromptSelection:
    """Resolved story-prompt meaning before request-specific rendering."""

    task: PromptTask
    options: tuple[ResolvedPromptOption, ...]
    language: str
    narrative_boundaries: tuple[str, ...]
    directives: tuple[PromptDirective, ...]


@dataclass(frozen=True, slots=True)
class ExtractionPromptSelection:
    """Resolved Extraction meaning independent from the Story prompt profile."""

    task: PromptTask
    option: ResolvedPromptOption
    directives: tuple[PromptDirective, ...]


class StoryPromptSelectionResolver:
    """Resolve the profile categories required exclusively for story generation."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def resolve(self, configuration: GameConfiguration) -> StoryPromptSelection:
        package = self.catalog.load(
            configuration.prompt_package_id,
            configuration.prompt_package_version,
        )
        options = _resolved_story_options(configuration, package)
        task = package.task("story_generation")
        return StoryPromptSelection(
            task=task,
            options=options,
            language=configuration.language,
            narrative_boundaries=configuration.narrative_boundaries,
            directives=package.directives_for(task.id),
        )

    def continuation(self, configuration: GameConfiguration) -> PromptTask:
        """The instruction that stands in for the input of a turn without one."""
        return self.catalog.load(
            configuration.prompt_package_id,
            configuration.prompt_package_version,
        ).task("story_continuation")

    def main_quest(self, configuration: GameConfiguration) -> PromptTask:
        """The extra instruction of a turn whose context holds an open main quest."""
        return self.catalog.load(
            configuration.prompt_package_id,
            configuration.prompt_package_version,
        ).task("main_quest_narration")


class StoryInitializationPromptResolver:
    """Resolve the same narrative profile for an opening without state context."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def main_quest(self, configuration: GameConfiguration) -> PromptTask:
        """The extra instruction of an opening that has to propose a main quest."""
        return self.catalog.load(
            configuration.prompt_package_id,
            configuration.prompt_package_version,
        ).task("main_quest_opening")

    def resolve(self, configuration: GameConfiguration) -> StoryPromptSelection:
        package = self.catalog.load(
            configuration.prompt_package_id,
            configuration.prompt_package_version,
        )
        options = _resolved_story_options(configuration, package)
        task = package.task("story_initialization")
        return StoryPromptSelection(
            task=task,
            options=options,
            language=configuration.language,
            narrative_boundaries=configuration.narrative_boundaries,
            directives=package.directives_for(task.id),
        )


class ExtractionPromptSelectionResolver:
    """Resolve the dedicated combined Extraction option for one package."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def resolve(self, package_id: str, package_version: str) -> ExtractionPromptSelection:
        package = self.catalog.load(package_id, package_version)
        option = package.category("extraction").option("combined")
        task = package.task("worldstate_extraction")
        return ExtractionPromptSelection(
            task=task,
            option=_resolved_option("extraction", "combined", option),
            directives=package.directives_for(task.id),
        )

    def opening(self, package_id: str, package_version: str) -> PromptTask:
        """The extra task of the extraction at game start."""
        return self.catalog.load(package_id, package_version).task(
            "worldstate_extraction_opening"
        )

    def resolve_part(
        self, package_id: str, package_version: str, part: ExtractionPart
    ) -> ExtractionPromptSelection:
        """The dedicated task of one part of a split Extraction."""
        package = self.catalog.load(package_id, package_version)
        option = package.category("extraction").option("combined")
        task = package.task(f"worldstate_extraction_{part.value}")
        return ExtractionPromptSelection(
            task=task,
            option=_resolved_option("extraction", "combined", option),
            directives=package.directives_for(task.id),
        )


class SummaryPromptSelectionResolver:
    """Resolve the summary instructions, which need no story profile."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def resolve(self, package_id: str, package_version: str) -> PromptTask:
        return self.catalog.load(package_id, package_version).task("story_summary")


class MainQuestPromptResolver:
    """Resolve the instructions of the two main-quest calls."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def check(self, configuration: GameConfiguration) -> PromptTask:
        return self.catalog.load(
            configuration.prompt_package_id,
            configuration.prompt_package_version,
        ).task("main_quest_check")

    def derivation(self, configuration: GameConfiguration) -> StoryPromptSelection:
        """The task plus the narrative configuration the story is told with."""
        package = self.catalog.load(
            configuration.prompt_package_id,
            configuration.prompt_package_version,
        )
        task = package.task("main_quest_next")
        return StoryPromptSelection(
            task=task,
            options=_resolved_story_options(configuration, package),
            language=configuration.language,
            narrative_boundaries=configuration.narrative_boundaries,
            directives=package.directives_for(task.id),
        )


STYLE_TASK_IDS = {
    PromptStyle.SENTENCES: "scene_image_prompt",
    PromptStyle.TAGS: "scene_image_prompt_tags",
}
_RESTRICTIONS_DIRECTIVE = "image_restrictions"
_ADDITIONS_DIRECTIVE = "image_additions"
_GENRE_CATEGORY = "genre"


@dataclass(frozen=True, slots=True)
class SceneImagePromptSelection:
    """The task of an image-prompt writer plus the admin's directives.

    ``None`` means the directive is empty (no effect) or not present.
    """

    task: PromptTask
    restrictions: str | None
    additions: str | None


def _image_selection(package, task_id: str) -> SceneImagePromptSelection:
    task = package.task(task_id)
    texts = {directive.id: directive.text.strip() for directive in package.directives_for(task_id)}
    return SceneImagePromptSelection(
        task=task,
        restrictions=texts.get(_RESTRICTIONS_DIRECTIVE) or None,
        additions=texts.get(_ADDITIONS_DIRECTIVE) or None,
    )


class SceneImagePromptResolver:
    """Resolve the instructions for the detailed scene-image prompt of a prompt style."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def resolve(
        self,
        package_id: str,
        package_version: str,
        style: PromptStyle = PromptStyle.SENTENCES,
    ) -> SceneImagePromptSelection:
        return _image_selection(
            self.catalog.load(package_id, package_version), STYLE_TASK_IDS[style]
        )


class CompactImagePromptResolver:
    """Resolve the instructions that shorten an image prompt for a compact model."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def resolve(self, package_id: str, package_version: str) -> SceneImagePromptSelection:
        return _image_selection(
            self.catalog.load(package_id, package_version), "scene_image_prompt_compact"
        )


class SceneImageGenreStyleResolver:
    """Resolve the image style the package defines for a genre option, if any."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def resolve(self, package_id: str, package_version: str, genre_option_id: str) -> str | None:
        package = self.catalog.load(package_id, package_version)
        try:
            option = package.category(_GENRE_CATEGORY).option(genre_option_id)
        except PromptPackageError:
            return None
        return (option.image_style or "").strip() or None


class InitialExtractionPromptSelectionResolver:
    """Resolve the extraction instructions used only for an opening narration."""

    def __init__(self, catalog: PromptPackageCatalog) -> None:
        self.catalog = catalog

    def resolve(self, package_id: str, package_version: str) -> ExtractionPromptSelection:
        package = self.catalog.load(package_id, package_version)
        option = package.category("extraction").option("combined")
        task = package.task("worldstate_initialization")
        return ExtractionPromptSelection(
            task=task,
            option=_resolved_option("extraction", "combined", option),
            directives=package.directives_for(task.id),
        )


def _resolved_option(
    category_id: str, option_id: str, option: PromptOption
) -> ResolvedPromptOption:
    return ResolvedPromptOption(category_id, option_id, option.description)


def _resolved_story_options(
    configuration: GameConfiguration,
    package,
) -> tuple[ResolvedPromptOption, ...]:
    resolved = tuple(
        _resolved_option(
            category_id,
            option_id,
            package.category(category_id).option(option_id),
        )
        for category_id, option_id in configuration.prompt_profile.selections()
    )
    if configuration.prompt_profile.control_mode == "director":
        return tuple(item for item in resolved if item.category_id != "player_agency")
    return resolved


__all__ = [
    "CompactImagePromptResolver",
    "STYLE_TASK_IDS",
    "SceneImageGenreStyleResolver",
    "SceneImagePromptResolver",
    "SceneImagePromptSelection",
    "ExtractionPromptSelection",
    "ExtractionPromptSelectionResolver",
    "InitialExtractionPromptSelectionResolver",
    "MainQuestPromptResolver",
    "ResolvedPromptOption",
    "StoryPromptSelection",
    "StoryInitializationPromptResolver",
    "StoryPromptSelectionResolver",
    "SummaryPromptSelectionResolver",
]
