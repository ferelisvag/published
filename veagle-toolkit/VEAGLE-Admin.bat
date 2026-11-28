@echo off
setlocal
title Veagle Toolkit
net session >nul 2>&1
if %errorlevel% equ 0 goto isadmin
echo.
echo  Ta Windows tha rotisoun an epitrepeis allages. Pata NAI (Yes).
set "SELF=%~f0"
powershell -NoProfile -Command "Start-Process -FilePath $env:SELF -Verb RunAs"
exit /b
:isadmin
cd /d "%~dp0"
if not exist "%~dp0veagle.ps1" goto nozip

:find
set "PWSH="
if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" set "PWSH=%ProgramFiles%\PowerShell\7\pwsh.exe"
if not defined PWSH for /f "delims=" %%P in ('where pwsh 2^>nul') do set "PWSH=%%P"
if not defined PWSH goto nopwsh

echo.
echo  To Veagle anoigei ston browser se liga deuterolepta.
echo  MIN kleiseis auto to parathyro oso to xrisimopoieis.
echo  Gia na stamatisei, kleise auto to parathyro.
echo.
"%PWSH%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0veagle.ps1"
echo.
echo  To Veagle stamatise. An eides kokkino minima, vgale fotografia tin othoni.
pause
exit /b

:nopwsh
echo.
echo  Leipei to PowerShell 7 (dorean programma tis Microsoft). Xreiazetai mia fora.
echo  An patiseis Y, egkathistatai tora me to winget (thelei internet).
echo  An patiseis N, den ginetai tipota.
echo.
if defined TRIED goto failed
choice /c YN /m " Na egkatastatho to PowerShell 7"
if errorlevel 2 exit /b
set "TRIED=1"
winget install --id Microsoft.PowerShell --source winget
goto find

:failed
echo  Den vrethike akoma. Kleise to parathyro kai anoixe xana to arxeio.
echo  An den douleuei, katevase to PowerShell 7 apo: https://aka.ms/powershell
pause
exit /b

:nozip
echo.
echo  Anoixes to arxeio mesa apo to ZIP.
echo  Dexi klik sto ZIP, "Exagogi olon" (Extract All), kai anoixe ton neo fakelo.
pause
exit /b
