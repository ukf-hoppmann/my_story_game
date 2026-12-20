"""Release versions (SemVer) of a harness project.

Usage: semver.py status [--project <name>] [--component <name>]

`status` prints the version file and version, the last release, the allowed
next versions, findings, and the commits under semver.paths since the last
release. The last release is the tag with the highest version (unless
semver.tags is false) or the last commit that changed the version file,
whichever has the higher version. With subprojects, --project selects the
project (default: root). With semver.components (e.g. frontend and backend),
each component has its own line "<name>=<version>" in the version file, its
own paths, sync files, and tag prefix, and `status` prints every component
(--component selects one).
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from harness_config import ROOT_PROJECT, ConfigError, SemverComponent, project_root
from projects import Project, ProjectSet, load_projects

Version = tuple[int, int, int]

_VERSION = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
STEPS = ("unchanged", "patch", "minor", "major")


@dataclass(frozen=True)
class Commit:
    short: str
    when: str
    subject: str


@dataclass(frozen=True)
class Status:
    version_file: PurePosixPath
    version_text: str | None
    version: Version | None
    tag_prefix: str
    # What the last release is called ("v1.2.0" or "a1b2c3d (release commit)"); None when there is none.
    last_release: str | None
    last_version: Version | None
    findings: list[str]
    # None when there is no release or no Git repository.
    unreleased: list[Commit] | None
    # Name of the semver component this status is about; None when the project has one version.
    component: str | None = None


def parse_version(text: str) -> Version | None:
    match = _VERSION.fullmatch(text.strip())
    if match is None:
        return None
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def format_version(version: Version) -> str:
    return ".".join(str(part) for part in version)


def allowed_next(version: Version) -> list[Version]:
    """The current version and its patch, minor, and major successors, in STEPS order."""
    major, minor, patch = version
    return [version, (major, minor, patch + 1), (major, minor + 1, 0), (major + 1, 0, 0)]


def tag_prefix(project: Project, component: str | None = None) -> str:
    parts = [] if project.name == ROOT_PROJECT else [project.name]
    if component:
        parts.append(component)
    return "-".join([*parts, "v"]) if parts else "v"


def read_component_lines(text: str) -> tuple[dict[str, str], list[str]]:
    """The lines '<name>=<value>' of a version file with components, and the problems found in it."""
    values: dict[str, str] = {}
    problems: list[str] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        name, separator, value = line.partition("=")
        if not separator or not name.strip():
            problems.append(f"line {line.strip()!r} is not <component>=<version>")
        elif name.strip() in values:
            problems.append(f"component {name.strip()!r} appears more than once")
        else:
            values[name.strip()] = value.strip()
    return values, problems


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
        )
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def is_git_repo(root: Path) -> bool:
    return _git(root, "rev-parse", "--is-inside-work-tree") == "true"


@dataclass(frozen=True)
class Release:
    ref: str  # Git revision the unreleased commits start from: the tag or the commit hash
    label: str  # what is shown to the reader
    version: Version


def last_tag_release(root: Path, prefix: str) -> Release | None:
    """The tag with the highest version among tags '<prefix><MAJOR.MINOR.PATCH>'."""
    listing = _git(root, "tag", "--list", f"{prefix}*")
    releases = []
    for tag in (listing or "").splitlines():
        version = parse_version(tag[len(prefix):])
        if version is not None:
            releases.append((version, tag))
    if not releases:
        return None
    version, tag = max(releases)
    return Release(tag, tag, version)


def last_commit_release(root: Path, version_file: PurePosixPath, component: str | None = None) -> Release | None:
    """The last commit that changed the version file (for a component: its line), with the version it set."""
    selection = ["-G", f"^{re.escape(component)}="] if component else []
    commit = _git(root, "log", "-1", "--format=%H", *selection, "--", str(version_file))
    if not commit:
        return None
    text = _git(root, "show", f"{commit}:./{version_file}") or ""
    if component:
        text = read_component_lines(text)[0].get(component, "")
    version = parse_version(text)
    if version is None:
        return None
    return Release(commit, f"{commit[:7]} (release commit)", version)


def last_release(
    root: Path, prefix: str, version_file: PurePosixPath, use_tags: bool, component: str | None = None
) -> Release | None:
    """The release with the higher version of tag and release commit; the tag on a tie."""
    found = [
        release
        for release in (
            last_tag_release(root, prefix) if use_tags else None,
            last_commit_release(root, version_file, component),
        )
        if release is not None
    ]
    return max(found, key=lambda release: release.version) if found else None


def _component(project: Project, name: str | None) -> SemverComponent | None:
    return next((c for c in project.config.semver_components if c.name == name), None)


def _paths(project: Project, component: SemverComponent | None) -> tuple[PurePosixPath, ...]:
    return component.paths if component else project.config.semver_paths


def _pathspecs(projects: ProjectSet, project: Project, component: SemverComponent | None) -> list[str]:
    specs = [str(path) for path in _paths(project, component)]
    if project.name == ROOT_PROJECT:
        # The root project does not release what belongs to a subproject.
        specs += [f":(exclude){path}" for _, path in projects.registry]
    return specs


def unreleased_commits(
    projects: ProjectSet, project: Project, tag: str, component: SemverComponent | None = None
) -> list[Commit]:
    log = _git(
        project.root, "log", "--reverse", "--date=format:%Y-%m-%d", "--format=%h%x1f%ad%x1f%s",
        f"{tag}..HEAD", "--", *_pathspecs(projects, project, component),
    )
    return [Commit(*line.split("\x1f", 2)) for line in (log or "").splitlines()]


def _read_version(project: Project, component: SemverComponent | None, findings: list[str]) -> str | None:
    """The version text of the project or component from the version file; problems go into findings."""
    version_file = project.config.semver_file
    try:
        text = (project.root / version_file).read_text(encoding="utf-8").strip()
    except OSError:
        findings.append(f"{version_file} does not exist")
        return None
    if component is None:
        return text
    values, problems = read_component_lines(text)
    if component is project.config.semver_components[0]:
        # Problems of the file itself are reported once, with the first component.
        findings += [f"{version_file}: {problem}" for problem in problems]
        known = {c.name for c in project.config.semver_components}
        findings += [f"{version_file} has a line for unknown component {n!r}" for n in values if n not in known]
    if component.name not in values:
        findings.append(f"{version_file} has no line for component {component.name!r}")
        return None
    return values[component.name]


def status(projects: ProjectSet, project: Project, component: str | None = None) -> Status:
    """The status of the project, or with semver.components of the named component."""
    config, root = project.config, project.root
    comp = _component(project, component)
    if bool(config.semver_components) != (comp is not None):
        raise ValueError("a component name is needed exactly when the project has semver.components")
    findings: list[str] = []
    version_file = config.semver_file
    version_text = _read_version(project, comp, findings)
    version = parse_version(version_text) if version_text is not None else None
    if version_text is not None and version is None:
        where = f"line {comp.name!r} of {version_file}" if comp else str(version_file)
        findings.append(f"{where} does not hold a version MAJOR.MINOR.PATCH (found {version_text!r})")

    prefix = tag_prefix(project, component)
    release = (
        last_release(root, prefix, version_file, config.semver_tags, component) if is_git_repo(root) else None
    )
    last_version = release.version if release else None
    if version is not None and last_version is not None and version not in allowed_next(last_version):
        relation = "lower than" if version < last_version else "more than one step above"
        allowed = ", ".join(format_version(v) for v in allowed_next(last_version))
        findings.append(
            f"version {format_version(version)} is {relation} the last release {release.label}; allowed: {allowed}"
        )

    if version is not None:
        wanted = format_version(version)
        for path in comp.sync if comp else config.semver_sync:
            try:
                text = (root / path).read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                findings.append(f"sync file {path} does not exist or is unreadable")
                continue
            if wanted not in text:
                findings.append(f"sync file {path} does not contain {wanted}")

    unreleased = unreleased_commits(projects, project, release.ref, comp) if release else None
    label = release.label if release else None
    return Status(version_file, version_text, version, prefix, label, last_version, findings, unreleased, component)


def component_statuses(projects: ProjectSet, project: Project) -> list[Status]:
    """One status per component; a project without components has one status."""
    names = [c.name for c in project.config.semver_components] or [None]
    return [status(projects, project, name) for name in names]


def render(project: Project, result: Status) -> str:
    shown = project.path / result.version_file
    comp = _component(project, result.component)
    lines = [f"Project: {project.name} ({project.path})"]
    if comp:
        lines.append(f"Component: {comp.name}")
    text = result.version_text if result.version_text is not None else "missing"
    if comp and result.version_text is not None:
        text = f"{comp.name}={text}"
    lines.append(f"Version file: {shown} ({text})")
    if result.last_release:
        lines.append(f"Last release: {result.last_release}")
        base = result.last_version
    else:
        lines.append("Last release: none (no release tag or release commit yet; any valid version is allowed)")
        base = result.version
    if base is not None:
        options = ", ".join(f"{format_version(v)} ({step})" for v, step in zip(allowed_next(base), STEPS))
        lines.append(f"Allowed versions: {options}")
    if project.config.semver_tags:
        lines.append(f"Tag format: {result.tag_prefix}<version>")
    else:
        lines.append("Tags: off (semver.tags = false); releases are the commits that change the version file")
    sync = comp.sync if comp else project.config.semver_sync
    if sync:
        lines.append(f"Sync files: {', '.join(str(p) for p in sync)}")
    lines.append("Findings: none" if not result.findings else "Findings:")
    lines += [f"- {finding}" for finding in result.findings]
    if result.unreleased is not None:
        paths = ", ".join(str(p) for p in _paths(project, comp))
        if result.unreleased:
            lines.append(f"Unreleased commits under {paths} (oldest first):")
            lines += [f"- {c.short} {c.when} {c.subject}" for c in result.unreleased]
        else:
            lines.append(f"No unreleased commits under {paths}.")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="semver.py", usage=__doc__.split("\n\n")[0].replace("Usage: ", ""))
    parser.add_argument("command", choices=["status"])
    parser.add_argument("--project")
    parser.add_argument("--component")
    args = parser.parse_args(argv)
    name = args.project
    try:
        projects = load_projects(project_root())
    except ConfigError as exc:
        print(f"Invalid configuration: {exc}", file=sys.stderr)
        return 1
    with_semver = [p.name for p in projects.projects if p.config.enabled("semver")] if projects else []
    project = projects.get(name or ROOT_PROJECT) if projects else None
    if project is None or not project.config.enabled("semver"):
        print(
            f"Module 'semver' is not enabled for project {name or ROOT_PROJECT!r} "
            f"(projects with semver: {', '.join(with_semver) or 'none'}).",
            file=sys.stderr,
        )
        return 1
    results = component_statuses(projects, project)
    if args.component:
        results = [r for r in results if r.component == args.component]
        if not results:
            known = ", ".join(c.name for c in project.config.semver_components) or "none"
            print(f"Unknown component {args.component!r} (components: {known}).", file=sys.stderr)
            return 1
    print("\n\n".join(render(project, result) for result in results))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
