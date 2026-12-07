@echo off
setlocal
title The Elder Scrolls Online - Slim By APHONIC

rem The Elder Scrolls Online - Slim (Windows)
rem By APHONIC
rem
rem Double-click it, or run: eso-slim.cmd --help

if not exist "%~dp0eso-slim.py" (echo eso-slim.py is missing. Unzip the whole folder first, then run this again.& pause & exit /b 1)
where py >nul 2>nul && (py -3 -I "%~dp0eso-slim.py" %* & goto :end)
where python >nul 2>nul && (python -I "%~dp0eso-slim.py" %* & goto :end)
echo ESO Slim needs Python 3.8 or newer. Get it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause
exit /b 1

:end
set rc=%errorlevel%
pause
exit /b %rc%
