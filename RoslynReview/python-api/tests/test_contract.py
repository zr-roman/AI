"""The API against the contract the .NET server publishes (contract/tools.json).

These tests need no .NET: they check the committed snapshot against what the Python side generated from it and
sends to it. The snapshot itself is checked against the real server by RoslynReview.Tests.
"""

from __future__ import annotations

import asyncio
import importlib.util
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import pytest

from roslyn_review_api.models import ChangeRequest
from roslyn_review_api.server import ReviewServer
from roslyn_review_api.settings import Settings

GENERATOR_PATH = Path(__file__).resolve().parents[1] / "tools" / "generate_models.py"


def _load_generator() -> Any:
    spec = importlib.util.spec_from_file_location("generate_models", GENERATOR_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


generator = _load_generator()


@pytest.fixture(scope="module")
def contract() -> dict[str, Any]:
    return generator.load_contract()


def _tool(contract: dict[str, Any], name: str) -> dict[str, Any]:
    return next(tool for tool in contract["tools"] if tool["name"] == name)


class _Stop(Exception):
    """Raised by the stand-in for ReviewServer._call once it has seen the arguments."""


def _call_made_by(invoke: Callable[[ReviewServer], Awaitable[Any]]) -> tuple[str, dict[str, Any]]:
    """Runs one ReviewServer method with the transport stubbed out and returns the tool call it makes."""
    sent: list[tuple[str, dict[str, Any]]] = []

    async def run() -> None:
        server = ReviewServer(Settings(command="unused"))

        async def record(name: str, arguments: dict[str, Any]) -> Any:
            sent.append((name, arguments))
            raise _Stop

        server._call = record  # type: ignore[method-assign]
        with pytest.raises(_Stop):
            await invoke(server)

    asyncio.run(run())
    return sent[0]


def test_generated_models_are_up_to_date(contract: dict[str, Any]) -> None:
    current = generator.OUTPUT.read_text(encoding="utf-8").replace("\r\n", "\n")

    assert current == generator.render(contract), (
        "_generated.py does not match contract/tools.json: run `uv run python tools/generate_models.py`"
    )


@pytest.mark.parametrize(
    "invoke",
    [
        pytest.param(lambda s: s.changed_symbols(ChangeRequest(base_ref="main")), id="changed_symbols-baseRef"),
        pytest.param(lambda s: s.changed_symbols(ChangeRequest(diff="--- a/x\n+++ b/x\n")), id="changed_symbols-diff"),
        pytest.param(lambda s: s.symbol_source("M:Some.Id", 150), id="symbol_source"),
        pytest.param(lambda s: s.find_callers("M:Some.Id", 50), id="find_callers"),
    ],
)
def test_arguments_sent_to_the_server_match_its_input_schema(
    contract: dict[str, Any], invoke: Callable[[ReviewServer], Awaitable[Any]]
) -> None:
    name, arguments = _call_made_by(invoke)

    schema = _tool(contract, name)["inputSchema"]
    assert set(arguments) <= set(schema["properties"]), f"{name} is called with an argument the server does not declare"
    assert set(schema.get("required", [])) <= set(arguments), f"{name} is called without a required argument"


def test_the_tools_the_api_depends_on_are_in_the_contract(contract: dict[str, Any]) -> None:
    advertised = {tool["name"] for tool in contract["tools"]}

    assert {"get_changed_symbols", "get_symbol_source", "find_callers"} <= advertised


@pytest.mark.parametrize("name", ["get_changed_symbols", "find_callers"])
def test_tools_with_structured_results_publish_an_output_schema(contract: dict[str, Any], name: str) -> None:
    assert _tool(contract, name).get("outputSchema"), f"{name} has no output schema; its models cannot be generated"
