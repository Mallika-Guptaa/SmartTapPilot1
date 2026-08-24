# SmartTap Local Testing

This package runs SmartTap directly on the server through localhost. It does
not require IIS, ARR, a public route, or a downloaded OpenET dataset.

## Before starting

Confirm that Ollama is running and that `gemma3:latest` is available:

```powershell
curl.exe -i http://127.0.0.1:11434/api/tags
ollama list
```

The Ollama request should return HTTP 200, and the model list should contain
`Gemma3:latest` or `gemma3:latest`.

## Start SmartTap

1. Extract the ZIP into a normal local folder, such as:

   ```text
   D:\SmartTapLocalTest
   ```

2. Double-click:

   ```text
   START-SMARTTAP-LOCAL.bat
   ```

   The first start creates `.venv-local` and installs the Python dependencies.

   Alternatively, one can just run the following command in a PowerShell command prompt:
   ```code
   .\deploy\start-local-test.ps1 `
    -ProjectRoot "D:\SmartTap" `
    -VenvPath "D:\SmartTap\.venv-local"
   ```

3. When the terminal says SmartTap has started, open:

   ```text
   http://127.0.0.1:8000/
   ```

4. Keep the terminal window open while testing. Press `Ctrl+C` to stop the
   application.

## What can be tested without OpenET

- The React frontend
- FastAPI health and readiness endpoints
- Ollama/Gemma natural-language interpretation
- Live AgriMet queries and chart generation
- Confirmation, clarification, and download behavior

Example AgriMet query:

```text
Show temperature in Corvallis for July 2024
```

An OpenET-specific query will not crash the API. It returns:

```text
Local OpenET dataset is not present. OpenET queries are unavailable until the dataset is added.
```

The local readiness endpoint remains available:

```powershell
curl.exe -i http://127.0.0.1:8000/api/health
curl.exe -i http://127.0.0.1:8000/api/ready
```

OpenET is reported as optional and unavailable until its local Parquet dataset
is added.
