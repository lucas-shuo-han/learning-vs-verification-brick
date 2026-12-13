# BrickWright with DeepSeek on Windows

Use the dedicated Conda environment `brick` (Python 3.12). The launcher defaults
to `E:\anaconda3\envs\brick\python.exe`; `-PythonPath` overrides this path.
Credentials are read from the existing `DS_API` environment variable and are
never written to the repository. `DS_API_BASE` optionally changes the endpoint.

From this repository:

```powershell
conda activate brick
.\run_deepseek.ps1 -SkipInstall -NoOpen
```

The launcher sends the model ID `deepseek-v4-flash` exactly. DeepSeek's current
API catalog lists `deepseek-flash`; its documentation says the older
`deepseek-v4-flash` alias is accepted and served by the current Flash model.
See https://api-docs.deepseek.com/quick_start/pricing/.

The default prompt asks for a red lighthouse with a gray base, white stripe,
and yellow lamp using at most 40 parts. It runs the original agent loop with
40 turns, 10 validations, no subagents, and a USD 1 estimated budget.
The adapter supplies fallback rates of USD 0.30/M input tokens and
USD 1.20/M output tokens. LiteLLM may use its known provider-model pricing,
including cache discounts. Displayed costs are estimates; provider billing can differ. The cap is checked after
each response, so one request can exceed the remaining budget.

```powershell
# Authentication and model-catalog check only:
.\run_deepseek.ps1 -CheckOnly

# A different prompt:
.\run_deepseek.ps1 -SkipInstall -Prompt 'A small LEGO sailboat, at most 40 parts. Validate and finalize.'

# Reopen the newest generated preview:
.\view_results.ps1
```

The script verifies the real LDraw -> GLB -> PNG rendering pipeline before
making generation calls. The complete official parts library is under `ldraw-library/`.
Python runs in UTF-8 mode, including generated-build subprocesses.

Successful runs are under `output/deepseek/<record-id>/`:

| File | Purpose |
| --- | --- |
| `build.py` | Generated BrickLayer source |
| `meta.json` | Configuration, status, usage, timing |
| `out/build.png` | Multi-view preview |
| `out/build.glb` | 3D model |
| `out/build.ldr` | LDraw model |

Conversation and validation reports are saved alongside the build. Rendering
installation checks are under `output/render-check/`. Temporary files are under
`temp/`. The library and these generated directories can be removed and recreated.

To install from scratch after creating `brick` with Python 3.12:

```powershell
.\run_deepseek.ps1 -NoOpen
```

For offline LDraw installation using an existing complete.zip:

```powershell
.\setup_rendering.ps1 -Archive 'path\to\complete.zip' -NoOpen
```

Development checks, all in `brick`:

```powershell
python -X utf8 -m pip check
python -X utf8 -m pytest -o cache_dir=temp/pytest-cache --basetemp=temp/pytest
python -m ruff check packages scripts
python -m ruff format --check packages scripts
python -m ty check packages/bricklayer/src packages/bricklayer/tests packages/brickwright/src packages/brickwright/tests scripts --python E:\anaconda3\envs\brick
```

Ordinary function tools use the OpenAI-compatible adapter and bypass LiteLLM's
optional MCP gateway imports. BrickWright executes the tools locally.


