@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >/dev/null 2>/dev/null || (echo Instale o Python 3.11 ou mais novo em python.org e marque "Add to PATH". & pause & exit /b 1)
if not exist .venv\Scripts\python.exe (
  echo Preparando o Danyel pela primeira vez...
  python -m venv .venv || (pause & exit /b 1)
)
.venv\Scripts\python.exe -c "import flask, yaml" 2>/dev/null || .venv\Scripts\python.exe -m pip install -q -r requirements.txt || (echo Sem internet para instalar. & pause & exit /b 1)
.venv\Scripts\python.exe -m danyel
pause
