@echo off
setlocal
set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT_DIR=%ROOT:~0,-1%"
set "AI_DIR=%ROOT%aiml_capstone-ai_v4"

title TariffFlow AI v4 - Live Stack (Console Logs)

echo ==================================================
echo  TariffFlow AI v4 - Local Stack (Live Console Logs)
echo ==================================================
echo.

REM Detect Python with chromadb, fastapi, uvicorn, google.genai, pydantic, pypdf, PIL and ONNX/sentence_transformers
set "PY_EXE="
set "PY_HOME="
set "SPEC_CHECK=import importlib.util as u, sys; base = ('chromadb','fastapi','uvicorn','google.genai','pydantic','pypdf','PIL'); emb = u.find_spec('sentence_transformers') or (u.find_spec('onnxruntime') and u.find_spec('tokenizers')); sys.exit(0 if all(u.find_spec(m) for m in base) and emb else 1)"

python -c "%SPEC_CHECK%" >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%I in ('python -c "import sys; print(sys.executable)" 2^>nul') do set "PY_EXE=%%I"
)

if not defined PY_EXE (
    for /f "delims=" %%B in ('conda info --base 2^>nul') do (
        if not defined PY_EXE if exist "%%B\python.exe" (
            "%%B\python.exe" -c "%SPEC_CHECK%" >nul 2>&1
            if not errorlevel 1 (
                set "PY_EXE=%%B\python.exe"
                set "PY_HOME=%%B"
            )
        )
    )
)

if not defined PY_EXE if exist "E:\AI_Workspace\conda\miniconda3\python.exe" (
    "E:\AI_Workspace\conda\miniconda3\python.exe" -c "%SPEC_CHECK%" >nul 2>&1
    if not errorlevel 1 (
        set "PY_EXE=E:\AI_Workspace\conda\miniconda3\python.exe"
        set "PY_HOME=E:\AI_Workspace\conda\miniconda3"
    )
)

if not defined PY_EXE (
    if not exist "%AI_DIR%" (
        echo [AI] ERROR: Missing AI Engine directory "%AI_DIR%".
        echo [AI] Clone the aiml_capstone-ai_v4 repository into "%ROOT_DIR%" first.
        exit /b 1
    )
    if not exist "%AI_DIR%\.venv\Scripts\python.exe" (
        echo [AI] Creating Python virtual environment...
        pushd "%AI_DIR%"
        python -m venv .venv
        if errorlevel 1 (
            echo [AI] ERROR: Failed to create virtual environment.
            popd
            exit /b 1
        )
        echo [AI] Installing Python dependencies...
        .venv\Scripts\python.exe -m pip install -r requirements.txt
        if errorlevel 1 (
            echo [AI] ERROR: Failed to install Python dependencies.
            popd
            exit /b 1
        )
        popd
    )
    set "PY_EXE=%AI_DIR%\.venv\Scripts\python.exe"
)

if defined PY_HOME (
    set "PATH=%PY_HOME%;%PY_HOME%\Library\mingw-w64\bin;%PY_HOME%\Library\usr\bin;%PY_HOME%\Library\bin;%PY_HOME%\Scripts;%PATH%"
)

echo [Setup] Python: %PY_EXE%
echo [Setup] Launching live console supervisor...
echo.

"%PY_EXE%" -u "%ROOT%scripts\local_runner.py" --root "%ROOT_DIR%" %*
set "EXIT_CODE=%ERRORLEVEL%"

echo.
echo ==================================================
echo  Session ended.
echo ==================================================
endlocal & exit /b %EXIT_CODE%
