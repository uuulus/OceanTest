"""Tests for the ``contextseek doctor`` command."""

from contextseek.cli.doctor import FAIL, run_doctor
from contextseek.cli.main import build_parser
from contextseek.config.settings import (
    ContextSeekSettings,
    EmbeddingSettings,
    LLMSettings,
    StorageSettings,
)


def _settings(*, embedding=None, llm=None, storage=None):
    return ContextSeekSettings(
        storage=storage or StorageSettings(backend="memory"),
        embedding=embedding or EmbeddingSettings(provider="none"),
        llm=llm or LLMSettings(provider="none"),
    )


def test_doctor_is_registered() -> None:
    assert build_parser().parse_args(["doctor"]).command == "doctor"


def test_default_configuration_passes_and_skips_models(capsys) -> None:
    assert run_doctor(_settings()) == 0
    output = capsys.readouterr().out
    assert "[PASS] storage" in output
    assert "[SKIP] embedding" in output
    assert "[SKIP] llm" in output


def test_embedding_probe_failure_is_nonzero(monkeypatch, capsys) -> None:
    from contextseek.cli import doctor

    def fail_embedder(settings):
        raise RuntimeError("api_key=sk-test-secret")

    monkeypatch.setattr(doctor, "build_embedder", fail_embedder)
    code = run_doctor(
        _settings(
            embedding=EmbeddingSettings(provider="openai", model="text-embedding")
        )
    )
    output = capsys.readouterr().out
    assert code == 1
    assert "[FAIL] embedding" in output
    assert "sk-test-secret" not in output


def test_llm_probe_success(monkeypatch, capsys) -> None:
    from contextseek.cli import doctor

    class FakeLLM:
        def invoke(self, messages):
            return object()

    monkeypatch.setattr(doctor, "build_llm", lambda settings: FakeLLM())
    code = run_doctor(_settings(llm=LLMSettings(provider="custom")))
    output = capsys.readouterr().out
    assert code == 0
    assert "[PASS] llm" in output


def test_oceanbase_requires_embedding_dimensions() -> None:
    result = __import__(
        "contextseek.cli.doctor", fromlist=["_check_storage"]
    )._check_storage(_settings(storage=StorageSettings(backend="oceanbase")))
    assert result.status == FAIL
    assert "EMBEDDING_DIMS" in result.message
