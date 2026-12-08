@echo off
rem Double-click to open the assembler GUI (TESTFW.txt).
rem Or drag a source file onto this file to open that one instead.
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw gui.py %*
) else (
    start "" pyw gui.py %*
)
