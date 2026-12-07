# RoslynReview

Compiler-accurate, read-only navigation of a C# solution for AI code review.

```
dotnet/        RoslynReview.Core (Roslyn logic) and RoslynReview.McpServer (MCP over stdio), tests, SampleShop fixture
python-api/    FastAPI service that runs the MCP server and exposes its tools as REST endpoints
contract/      tools.json: the tool schemas, the one description of the data shared by both
.github/       workflow definitions for installation in the AI repository's .github/workflows/
```

| Folder | What it is | Start here |
|--------|-----------|------------|
| [`dotnet/`](dotnet/README.md) | The MCP server for Claude Desktop, Claude Code, VS Code | `cd dotnet && dotnet test` |
| [`python-api/`](python-api/README.md) | HTTP API and `/v1/review-context` for CI jobs and other clients | `cd python-api && uv sync && uv run pytest` |
| [`contract/`](contract/README.md) | Snapshot of the MCP tool schemas; Python models are generated from it | |

The C# records are the source of truth. After changing a tool signature or a result type, refresh the snapshot and
regenerate the Python models (details in [`contract/README.md`](contract/README.md)):

```bash
cd dotnet && UPDATE_CONTRACT=1 dotnet test      # PowerShell: $env:UPDATE_CONTRACT = "1"; dotnet test
cd ../python-api && uv run python tools/generate_models.py
```

The workflows belong in the AI repository's root `.github/workflows/` as `roslyn-review.yml` and
`roslyn-review-api.yml`; GitHub does not run workflow files inside `RoslynReview/.github/`.
Both workflows fail if the snapshot or the generated models fall behind.
