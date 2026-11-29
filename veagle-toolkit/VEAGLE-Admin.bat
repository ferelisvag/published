@echo off
setlocal
title Veagle Toolkit
rem  Windows tools are never taken from the folder of this file.
set "NoDefaultCurrentDirectoryInExePath=1"
set "SYS=%SystemRoot%\System32"
"%SYS%\net.exe" session >nul 2>&1
if %errorlevel% equ 0 goto isadmin
echo.
echo  Ta Windows tha rotisoun an epitrepeis allages. Pata NAI (Yes).
set "SELF=%~f0"
"%SYS%\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "Start-Process -FilePath $env:SELF -Verb RunAs"
exit /b
:isadmin
if not exist "%~dp0veagle.ps1" goto nozip
if /I "%~dp0"=="%ProgramFiles%\VeagleToolkit\" goto find
echo.
echo  PROSOXI: trexeis os diaxeiristis apo fakelo pou mporoun na allaksoun
echo  ta apla programmata tou ypologisti sou (p.x. Lipseis / Downloads).
echo  An kati kako allaxei ta arxeia, tha trexei me olous tous elegxous.
echo.
echo  Pio asfales: kleise to parathyro kai trexe to VEAGLE-Install.bat (mia fora).
echo  An egkatestises idi, anoixe to Veagle apo ti nea syntomefsi.
echo.
"%SYS%\choice.exe" /c YN /m " Na synexiso apo afton ton fakelo"
if errorlevel 2 exit /b

:find
set "PWSH="
if exist "%ProgramFiles%\PowerShell\7\pwsh.exe" set "PWSH=%ProgramFiles%\PowerShell\7\pwsh.exe"
if not defined PWSH for /f "usebackq delims=" %%P in (`%SYS%\WindowsPowerShell\v1.0\powershell.exe -NoProfile -Command "(Get-AppxPackage Microsoft.PowerShell).InstallLocation"`) do if exist "%%P\pwsh.exe" set "PWSH=%%P\pwsh.exe"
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
echo  Leipei to PowerShell 7 (dorean programma tis Microsoft).
echo  Trexe prota to aplo VEAGLE.bat, pou protinei na to egkatastisei,
echo  i katevase to apo: https://aka.ms/powershell
pause
exit /b

:nozip
echo.
echo  Anoixes to arxeio mesa apo to ZIP.
echo  Dexi klik sto ZIP, "Exagogi olon" (Extract All), kai anoixe ton neo fakelo.
pause
exit /b
