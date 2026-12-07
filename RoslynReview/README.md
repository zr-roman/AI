# RoslynReview

RoslynReview provides read-only, compiler-aware navigation of C# code for code review. It combines a .NET MCP server with an optional Python HTTP API. The project lives in the `RoslynReview/` directory of the `AI` Git repository.

## Components

| Directory | Purpose |
| --- | --- |
| [dotnet/](dotnet/README.md) | Roslyn-based core, MCP server, .NET tests and SampleShop fixture |
| [python-api/](python-api/README.md) | FastAPI service that calls the MCP server over stdio |
| [contract/](contract/README.md) | MCP tool schema snapshot shared with the Python API |

The server exposes `get_changed_symbols`, `get_symbol_source` and `find_callers`. The API also provides `/v1/review-context`, which assembles changed symbols, source and relevant callers into one response. It provides context for a review; an automated review agent is planned, not included.

## Requirements

- .NET SDK 10 or later, as selected by [global.json](dotnet/global.json), and Git.
- Python 3.11 or later and [uv](https://docs.astral.sh/uv/) for the API.

The commands below use PowerShell and start in `E:\Projects\AI\RoslynReview`; adjust that path for your checkout.

## Build and test

```powershell
cd E:\Projects\AI\RoslynReview\dotnet
dotnet build
dotnet test

cd ..\python-api
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run python tools/generate_models.py --check
uv run pytest -m "not e2e"
```

To run the Python API end-to-end tests against the real .NET server and SampleShop:

```powershell
cd E:\Projects\AI\RoslynReview\dotnet
dotnet build src\RoslynReview.McpServer
dotnet restore tests\fixtures\SampleShop\SampleShop.slnx
$env:ROSLYN_REVIEW_E2E_SERVER = (Resolve-Path src\RoslynReview.McpServer\bin\Debug\net10.0\RoslynReview.McpServer.dll).Path

cd ..\python-api
uv sync --locked
uv run pytest -m e2e -v
```

## Start the API

This example uses the included fixture. For your own code, replace the solution path and restore that solution first.

```powershell
cd E:\Projects\AI\RoslynReview\dotnet
dotnet build src\RoslynReview.McpServer
dotnet restore tests\fixtures\SampleShop\SampleShop.slnx
$env:ROSLYN_REVIEW_SERVER = (Resolve-Path src\RoslynReview.McpServer\bin\Debug\net10.0\RoslynReview.McpServer.dll).Path
$env:ROSLYN_REVIEW_SOLUTION = (Resolve-Path tests\fixtures\SampleShop\SampleShop.slnx).Path

cd ..\python-api
uv sync --locked
uv run roslyn-review-api --port 8000
```

Open `http://127.0.0.1:8000/docs` for the HTTP API documentation. To connect directly over MCP, see the [.NET README](dotnet/README.md). The [API README](python-api/README.md) documents configuration and endpoints.

## Shared contract

C# tool definitions are the source of truth. After changing a tool signature or result type, update the snapshot and Python models:

```powershell
cd E:\Projects\AI\RoslynReview\dotnet
$env:UPDATE_CONTRACT = "1"
try { dotnet test } finally { Remove-Item Env:UPDATE_CONTRACT }

cd ..\python-api
uv run python tools/generate_models.py
uv run python tools/generate_models.py --check
```

Commit the snapshot and generated models with the C# changes. See [contract/README.md](contract/README.md) for details.

## CI

GitHub Actions reads workflows from the **AI repository root**: `AI/.github/workflows/roslyn-review.yml` and `AI/.github/workflows/roslyn-review-api.yml`. They run the .NET tests, Python checks and API end-to-end tests. Files in `RoslynReview/.github/workflows/` are copies and are not executed by GitHub Actions.

## Limitations and safety

Only C# solutions are supported. Deleted members are reported through their containing type, and untracked files are excluded from `baseRef` diffs. Loading a solution runs its MSBuild logic, so only inspect trusted repositories or use an appropriate sandbox. The API binds to localhost by default; configure authentication and network protection before exposing it.
