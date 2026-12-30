from __future__ import annotations

import base64
import os
from pathlib import Path
import tomllib
from unittest.mock import patch

import pytest

from tools.story_starter.secret_key import ensure_secret_key
from tools.story_starter.cli import Arguments, build_parser, execute, main
from tools.story_starter.compose import (
    ComposeConfig,
    ComposeError,
    ComposeRunner,
    resolve_services,
)


def test_logs_help_lists_all_supported_services(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as error:
        build_parser().parse_args(["logs", "-h"])

    assert error.value.code == 0
    assert "{all,backend,postgres,frontend,nginx,keycloak}" in capsys.readouterr().out


def test_resolve_services_defaults_to_all_and_rejects_mixed_all() -> None:
    assert resolve_services(()) == ("backend", "postgres", "frontend", "nginx", "keycloak")
    assert resolve_services(("postgres",)) == ("postgres",)

    with pytest.raises(ComposeError, match="all"):
        resolve_services(("all", "backend"))


def test_start_runs_the_stack_without_building() -> None:
    fake_runner = _FakeRunner()

    with patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner):
        assert execute(Arguments("start")) == 0

    assert fake_runner.commands == [["up", "--detach", "--wait", "backend", "postgres", "frontend", "nginx", "keycloak"]]


def test_upgrade_adds_build_and_force_recreate_flags() -> None:
    """--force-recreate matters for frontend: it has no Dockerfile, so a
    changed package.json wouldn't otherwise trigger a fresh npm install in
    its running container (see _start's docstring comment)."""
    fake_runner = _FakeRunner()

    with (
        patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner),
        patch("tools.story_starter.cli.ensure_secret_key") as ensure_key,
    ):
        assert execute(Arguments("upgrade")) == 0

    ensure_key.assert_called_once()

    assert fake_runner.commands == [
        [
            "up",
            "--build",
            "--force-recreate",
            "--detach",
            "--wait",
            "backend",
            "postgres",
            "frontend",
            "nginx",
            "keycloak",
        ]
    ]


def test_restart_defaults_to_all_but_accepts_one_service() -> None:
    fake_runner = _FakeRunner()

    with patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner), patch(
        "tools.story_starter.cli.wait_for_backend_health",
        return_value=(True, "http://localhost:8000/health"),
    ):
        assert execute(Arguments("restart")) == 0
        assert execute(Arguments("restart", services=("backend",))) == 0

    assert fake_runner.commands == [
        ["restart", "backend", "postgres", "frontend", "nginx", "keycloak"],
        ["restart", "backend"],
    ]


def test_clean_requires_confirmation_before_removing_the_volume() -> None:
    fake_runner = _FakeRunner()

    with patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner), patch(
        "tools.story_starter.cli.sys.stdin.isatty", return_value=True
    ), patch("builtins.input", return_value="n"):
        with pytest.raises(ComposeError, match="abgebrochen"):
            execute(Arguments("clean"))

    assert fake_runner.commands == []


def test_no_arguments_remains_an_alias_for_start() -> None:
    with patch("tools.story_starter.cli.execute", return_value=0) as execute_mock:
        assert main([]) == 0

    assert execute_mock.call_args.args[0].command == "start"


def test_down_removes_containers_and_volumes() -> None:
    fake_runner = _FakeRunner()

    with patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner):
        assert execute(Arguments("down")) == 0

    assert fake_runner.commands == [["down", "--volumes", "--remove-orphans"]]


def test_confirmed_clean_removes_volumes_then_starts_without_build() -> None:
    fake_runner = _FakeRunner()

    with patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner):
        assert execute(Arguments("clean", yes=True)) == 0

    assert fake_runner.commands == [
        ["down", "--volumes"],
        ["up", "--detach", "--wait", "backend", "postgres", "frontend", "nginx", "keycloak"],
    ]


def test_reset_auth_requires_confirmation_before_removing_anything() -> None:
    fake_runner = _FakeRunner()

    with patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner), patch(
        "tools.story_starter.cli.sys.stdin.isatty", return_value=True
    ), patch("builtins.input", return_value="n"):
        with pytest.raises(ComposeError, match="abgebrochen"):
            execute(Arguments("reset-auth"))

    assert fake_runner.commands == []
    assert fake_runner.removed_volumes == []


def test_reset_auth_without_tty_requires_yes() -> None:
    fake_runner = _FakeRunner()

    with patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner), patch(
        "tools.story_starter.cli.sys.stdin.isatty", return_value=False
    ):
        with pytest.raises(ComposeError, match="--yes"):
            execute(Arguments("reset-auth"))

    assert fake_runner.removed_volumes == []


def test_confirmed_reset_auth_removes_only_the_keycloak_volume_then_starts() -> None:
    fake_runner = _FakeRunner()

    with patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner):
        assert execute(Arguments("reset-auth", yes=True)) == 0

    assert fake_runner.removed_volumes == ["story-game_story-game-keycloak-db-data"]
    assert fake_runner.commands == [
        ["rm", "--stop", "--force", "keycloak", "keycloak-postgres"],
        ["up", "--detach", "--wait", "backend", "postgres", "frontend", "nginx", "keycloak"],
    ]


def test_volume_name_reads_the_resolved_name_from_compose_config() -> None:
    runner = ComposeRunner(ComposeConfig(Path("."), Path("compose.yaml"), None, None))
    completed = type(
        "Completed", (), {"stdout": '{"volumes": {"v": {"name": "proj_v"}}}', "stderr": ""}
    )()

    with patch.object(ComposeRunner, "run", return_value=completed):
        assert runner.volume_name("v") == "proj_v"
        with pytest.raises(ComposeError, match="nicht in der Compose-Konfiguration"):
            runner.volume_name("missing")


def test_execute_loads_the_resolved_env_file_into_the_process_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / "docker.env"
    env_file.write_text("FRONTEND_HOST_PORT=5172\n")
    monkeypatch.delenv("FRONTEND_HOST_PORT", raising=False)
    fake_runner = _FakeRunner()
    fake_config = ComposeConfig(
        repository_root=tmp_path, compose_file=tmp_path / "compose.yaml", env_file=env_file
    )

    with patch(
        "tools.story_starter.cli.ComposeConfig.from_arguments", return_value=fake_config
    ), patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner):
        assert execute(Arguments("start")) == 0

    assert os.environ["FRONTEND_HOST_PORT"] == "5172"


def test_execute_does_not_override_an_already_exported_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file = tmp_path / "docker.env"
    env_file.write_text("FRONTEND_HOST_PORT=5172\n")
    monkeypatch.setenv("FRONTEND_HOST_PORT", "9999")
    fake_runner = _FakeRunner()
    fake_config = ComposeConfig(
        repository_root=tmp_path, compose_file=tmp_path / "compose.yaml", env_file=env_file
    )

    with patch(
        "tools.story_starter.cli.ComposeConfig.from_arguments", return_value=fake_config
    ), patch("tools.story_starter.cli.ComposeRunner", return_value=fake_runner):
        assert execute(Arguments("start")) == 0

    assert os.environ["FRONTEND_HOST_PORT"] == "9999"


class _FakeRunner:
    def __init__(self) -> None:
        self.commands: list[list[str]] = []
        self.removed_volumes: list[str] = []

    def ensure_available(self) -> None:
        return None

    def volume_name(self, volume: str) -> str:
        return f"story-game_{volume}"

    def remove_volume(self, name: str) -> None:
        self.removed_volumes.append(name)

    def run(self, arguments: list[str], *, capture_output: bool = False):
        self.commands.append(arguments)
        return type("Completed", (), {"stdout": "backend\npostgres\nfrontend\n", "stderr": ""})()


def test_content_log_starts_the_web_tool_without_docker(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr("tools.content_log_web.main", lambda argv: calls.append(list(argv)) or 0)

    assert main(["content-log", "--port", "9000"]) == 0
    assert main(["content-log", "--log", "x.jsonl", "--no-open"]) == 0

    assert calls == [["--port", "9000", "--open"], ["x.jsonl", "--port", "8765"]]


def test_content_log_passes_extra_files(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr("tools.content_log_web.main", lambda argv: calls.append(list(argv)) or 0)

    assert main(["content-log", "--log-file", "a.log", "--analysis-file", "b.jsonl", "--no-open"]) == 0

    assert calls == [["--port", "8765", "--log-file", "a.log", "--analysis-file", "b.jsonl"]]


def _bench_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, env_text: str | None = None, venv: bool = True):
    from tools.story_starter.compose import ComposeConfig

    for key in ("STORY_GAME_POSTGRES_DSN", "STORY_GAME_BENCH_LMSTUDIO_URL", "POSTGRES_USER",
                "POSTGRES_PASSWORD", "POSTGRES_HOST_PORT", "POSTGRES_DB"):
        monkeypatch.delenv(key, raising=False)
    env_file = None
    if env_text is not None:
        env_file = tmp_path / "docker.env"
        env_file.write_text(env_text)
    if venv:
        python = tmp_path / ".venv" / ("Scripts" if os.name == "nt" else "bin") / (
            "python.exe" if os.name == "nt" else "python"
        )
        python.parent.mkdir(parents=True)
        python.write_text("")
    config = ComposeConfig(repository_root=tmp_path, compose_file=tmp_path / "compose.yaml", env_file=env_file)
    calls: list[tuple[list[str], dict]] = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return type("Completed", (), {"returncode": 3})()

    monkeypatch.setattr("tools.story_starter.cli.subprocess.run", fake_run)
    monkeypatch.setattr("tools.story_starter.cli.ComposeConfig.from_arguments", lambda *a: config)
    return calls


def test_bench_passes_arguments_through_and_returns_exit_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _bench_env(tmp_path, monkeypatch)

    assert main(["bench", "list", "--last", "1"]) == 3

    command, kwargs = calls[0]
    assert command[1:] == ["-m", "tools.extraction_bench", "list", "--last", "1"]
    assert command[0].startswith(str(tmp_path / ".venv"))
    assert kwargs["cwd"] == tmp_path


def test_bench_help_is_passed_to_the_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _bench_env(tmp_path, monkeypatch)

    main(["bench", "--help"])

    assert calls[0][0][1:] == ["-m", "tools.extraction_bench", "--help"]


def test_bench_sets_default_dsn_with_compose_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _bench_env(tmp_path, monkeypatch)

    main(["bench", "report"])

    assert calls[0][1]["env"]["STORY_GAME_POSTGRES_DSN"] == (
        "postgresql://story_game:story_game_dev@localhost:5433/story_game"
    )


def test_bench_dsn_uses_env_file_values(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _bench_env(
        tmp_path, monkeypatch, "POSTGRES_USER=u\nPOSTGRES_PASSWORD=p\nPOSTGRES_HOST_PORT=6000\nPOSTGRES_DB=d\n"
    )

    main(["bench", "list"])

    assert calls[0][1]["env"]["STORY_GAME_POSTGRES_DSN"] == "postgresql://u:p@localhost:6000/d"


def test_bench_keeps_existing_dsn_and_never_prints_password(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _bench_env(tmp_path, monkeypatch, "POSTGRES_PASSWORD=geheim\n")
    monkeypatch.setenv("STORY_GAME_POSTGRES_DSN", "postgresql://own")

    main(["bench", "list"])

    assert calls[0][1]["env"]["STORY_GAME_POSTGRES_DSN"] == "postgresql://own"
    captured = capsys.readouterr()
    assert "geheim" not in captured.out + captured.err


def test_bench_adds_lmstudio_url_only_for_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _bench_env(tmp_path, monkeypatch)

    main(["bench", "run", "--last", "1"])
    main(["bench", "list"])
    main(["bench", "report"])

    assert calls[0][0][-2:] == ["--lmstudio-url", "http://localhost:1234/v1"]
    assert "--lmstudio-url" not in calls[1][0]
    assert "--lmstudio-url" not in calls[2][0]


def test_bench_does_not_override_user_lmstudio_url_and_honours_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _bench_env(tmp_path, monkeypatch)

    main(["bench", "run", "--lmstudio-url", "http://x/v1"])
    main(["bench", "run", "--lmstudio-url=http://y/v1"])
    monkeypatch.setenv("STORY_GAME_BENCH_LMSTUDIO_URL", "http://env/v1")
    main(["bench", "run"])

    assert calls[0][0].count("--lmstudio-url") == 1
    assert not any(a == "--lmstudio-url" for a in calls[1][0])
    assert calls[2][0][-2:] == ["--lmstudio-url", "http://env/v1"]


def test_bench_without_venv_reports_setup_and_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _bench_env(tmp_path, monkeypatch, venv=False)

    assert main(["bench", "list"]) == 1

    assert calls == []
    assert "python3 -m venv .venv" in capsys.readouterr().err


def _secrets_file(root: Path) -> Path:
    (root / "Backend" / "configs").mkdir(parents=True)
    return root / "Backend" / "configs" / "scene_image.secrets.toml"


def test_a_missing_secrets_file_is_created_with_a_key(tmp_path: Path) -> None:
    path = _secrets_file(tmp_path)

    ensure_secret_key(tmp_path)

    key = tomllib.loads(path.read_text())["encryption"]["key"]
    assert len(base64.urlsafe_b64decode(key)) == 32


def test_the_key_is_appended_and_the_accounts_stay(tmp_path: Path) -> None:
    path = _secrets_file(tmp_path)
    before = '[modal]\nkey = "a"\nsecret = "b"'
    path.write_text(before)

    ensure_secret_key(tmp_path)

    assert path.read_text().startswith(before)
    assert set(tomllib.loads(path.read_text())) == {"modal", "encryption"}


@pytest.mark.parametrize(
    "document", ['[encryption]\nkey = "bleibt"\n', "[encryption]\n", "kaputt ["]
)
def test_an_existing_table_or_broken_file_is_never_changed(
    tmp_path: Path, document: str
) -> None:
    path = _secrets_file(tmp_path)
    path.write_text(document)

    ensure_secret_key(tmp_path)

    assert path.read_text() == document
