@echo off
setlocal
title Veagle Toolkit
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
echo  Veagle opens in your browser in a few seconds.
echo  Do NOT close this window while you use it.
echo  To stop it, close this window.
echo.
"%PWSH%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0veagle.ps1"
echo.
echo  To Veagle stamatise. An eides kokkino minima, vgale fotografia tin othoni.
echo  Veagle stopped. If you saw a red message, take a photo of the screen.
pause
exit /b

:nopwsh
echo.
echo  Leipei to PowerShell 7 (dorean programma tis Microsoft). Xreiazetai mia fora.
echo  An patiseis Y, egkathistatai tora me to winget (thelei internet).
echo  An patiseis N, den ginetai tipota.
echo.
echo  PowerShell 7 is missing (a free Microsoft program). It is needed once.
echo  Press Y to install it now with winget (needs internet).
echo  Press N and nothing happens.
echo.
if defined TRIED goto failed
choice /c YN /m " Na egkatastatho to PowerShell 7 / Install PowerShell 7"
if errorlevel 2 exit /b
set "TRIED=1"
winget install --id Microsoft.PowerShell --source winget
goto find

:failed
echo  Den vrethike akoma. Kleise to parathyro kai anoixe xana to arxeio.
echo  An den douleuei, katevase to PowerShell 7 apo: https://aka.ms/powershell
echo.
echo  Not found yet. Close this window and open the file again.
echo  If it still does not work, get PowerShell 7 from: https://aka.ms/powershell
pause
exit /b

:nozip
echo.
echo  Anoixes to arxeio mesa apo to ZIP.
echo  Dexi klik sto ZIP, "Exagogi olon" (Extract All), kai anoixe ton neo fakelo.
echo.
echo  You opened the file from inside the ZIP.
echo  Right click the ZIP, "Extract All", and open the new folder.
pause
exit /b
