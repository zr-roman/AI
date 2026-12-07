"""Request and response bodies. Field names are camelCase on the wire, matching the MCP server's JSON."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from ._generated import (
    ApiModel,
    Caller,
    CallersResult,
    CallSite,
    ChangedFile,
    ChangedSymbol,
    ChangedSymbolsResult,
)

__all__ = [
    "ApiModel",
    "CallSite",
    "Caller",
    "CallersResult",
    "ChangeRequest",
    "ChangedFile",
    "ChangedSymbol",
    "ChangedSymbolsResult",
    "Health",
    "Problem",
    "ReviewContext",
    "ReviewContextRequest",
    "SymbolContext",
]

# The results of the MCP tools (ChangedSymbol, CallersResult, ...) are generated from contract/tools.json,
# which the .NET test suite writes from the server's own schemas. Only the types of this API live below.


# --- Requests --------------------------------------------------------------------------------


class ChangeRequest(ApiModel):
    """The change under review: a branch to diff against, or a ready unified diff."""

    base_ref: str | None = Field(
        None,
        description='Branch, tag or commit the change merges into, e.g. "main". '
        "The server runs `git diff --merge-base <baseRef>` in the repository.",
        examples=["main"],
    )
    diff: str | None = Field(
        None, description="Unified diff, e.g. a pull request diff. Paths relative to the repo root."
    )

    @model_validator(mode="after")
    def _exactly_one(self) -> ChangeRequest:
        if bool(self.base_ref and self.base_ref.strip()) == bool(self.diff and self.diff.strip()):
            raise ValueError('Pass exactly one of baseRef (e.g. "main") or diff.')
        return self

    def tool_arguments(self) -> dict[str, str]:
        return {"baseRef": self.base_ref} if self.base_ref else {"diff": self.diff or ""}


class ReviewContextRequest(ChangeRequest):
    max_symbols: int = Field(20, ge=1, le=100, description="Changed symbols to expand; the rest are only counted.")
    max_lines: int = Field(150, ge=10, le=2000, description="Source lines per symbol; longer types become an outline.")
    max_callers: int = Field(20, ge=1, le=500, description="Call sites per symbol.")


# --- /v1/review-context ----------------------------------------------------------------------


class SymbolContext(ApiModel):
    symbol: ChangedSymbol
    source: str | None = Field(None, description="Line-numbered source, as get_symbol_source returns it.")
    callers: CallersResult | None = Field(
        None, description="Only for modified members visible outside their type: those are the ones a change can break."
    )
    errors: list[str] = Field(default_factory=list, description="Lookups that failed for this symbol.")


class ReviewContext(ApiModel):
    """Everything a reviewer needs in one response: what changed, its source, and who depends on it."""

    changes: ChangedSymbolsResult
    symbols: list[SymbolContext]
    skipped_symbols: int = Field(description="Changed symbols beyond maxSymbols, listed in changes but not expanded.")


class Health(ApiModel):
    status: Literal["ok", "starting", "unavailable"]
    server: str | None = Field(None, description="Name and version the MCP server reported.")
    solution: str | None = None
    error: str | None = Field(None, description="Why the last connection attempt failed.")


class Problem(ApiModel):
    detail: str
