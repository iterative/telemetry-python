"""Tests for CI group_id/user_id detection"""
import pytest

from iterative_telemetry import IterativeTelemetryLogger, deterministic


@pytest.fixture(name="send_event")
def fixture_send_event(mocker, monkeypatch):
    for var in (
        "ITERATIVE_DO_NOT_TRACK",
        "GITHUB_ACTIONS",
        "GITLAB_USER_NAME",
        "BITBUCKET_WORKSPACE",
    ):
        monkeypatch.delenv(var, raising=False)
    post = mocker.patch("iterative_telemetry.requests.post")

    def _send_event():
        telemetry = IterativeTelemetryLogger(
            "tool", "1.0", enabled=lambda: True
        )
        telemetry.send_event("cli", "run", use_daemon=False)
        return post.call_args.kwargs["json"]

    return _send_event


def test_send_event_in_github_actions_without_gh_sends_group_id(
    send_event, mocker, monkeypatch
):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_SERVER_URL", "https://github.com")
    monkeypatch.setenv("GITHUB_REPOSITORY", "acme/repo")
    monkeypatch.setenv("GITHUB_ACTOR", "octocat")
    mocker.patch(
        "iterative_telemetry.subprocess.check_output",
        side_effect=FileNotFoundError,
    )

    payload = send_event()

    assert payload["group_id"] == str(deterministic("https://github.com/acme"))
    assert payload["user_id"] == str(deterministic("octocat"))


def test_send_event_in_gitlab_ci_sends_ids_as_strings(send_event, monkeypatch):
    monkeypatch.setenv("GITLAB_USER_NAME", "Jane")
    monkeypatch.setenv("GITLAB_USER_LOGIN", "jane")
    monkeypatch.setenv("GITLAB_USER_ID", "7")
    monkeypatch.setenv("CI_SERVER_URL", "https://gitlab.com")
    monkeypatch.setenv("CI_PROJECT_ROOT_NAMESPACE", "acme")

    payload = send_event()

    assert payload["group_id"] == str(deterministic("https://gitlab.com/acme"))
    assert payload["user_id"] == str(deterministic("Jane jane 7"))
