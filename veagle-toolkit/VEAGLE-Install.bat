@echo off
setlocal
title Veagle Toolkit - Egkatastasi / Install
set "NoDefaultCurrentDirectoryInExePath=1"
set "SYS=%SystemRoot%\System32"
set "PS=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
set "DEST=%ProgramFiles%\VeagleToolkit"
set "LINK=%PUBLIC%\Desktop\Veagle Toolkit (admin).lnk"
"%SYS%\net.exe" session >nul 2>&1
if %errorlevel% equ 0 goto isadmin
echo.
echo  PROAIRETIKI egkatastasi tou Veagle Toolkit (gia xrisi os diaxeiristis).
echo.
echo  Antigrafei to programma ston fakelo:
echo     %DEST%
echo  Ekei mono diaxeiristis mporei na allaxei arxeia, opote einai pio asfales.
echo  Den allazei tipota allo. Afaireitai opote theleis me to idio arxeio.
echo  Kane to mono me arxeia pou molis katevases apo tin episimi selida.
echo.
echo  An synexiseis, ta Windows tha rotisoun an epitrepeis allages.
echo.
echo  OPTIONAL installation of Veagle Toolkit (for use as administrator).
echo.
echo  It copies the program to the folder:
echo     %DEST%
echo  Only an administrator can change files there, so it is safer.
echo  It changes nothing else. You can remove it any time with this same file.
echo  Do it only with files you just downloaded from the official page.
echo.
echo  If you continue, Windows will ask if you allow changes.
"%SYS%\choice.exe" /c YN /m " Na synexiso / Continue"
if errorlevel 2 exit /b
set "SELF=%~f0"
"%PS%" -NoProfile -Command "Start-Process -FilePath $env:SELF -Verb RunAs"
exit /b

:isadmin
echo.
if not exist "%DEST%\veagle.ps1" goto askinstall
echo  To Veagle einai idi egkatestimeno ston fakelo %DEST%
echo  Veagle is already installed in the folder %DEST%
echo.
echo   E = Enimerosi / Update (antigrafi ton arxeion aftou tou fakelou / copies the files of this folder)
echo   A = Afairesi / Remove
echo   C = Akyro / Cancel
"%SYS%\choice.exe" /c EAC /m " Ti na kano / What to do"
if errorlevel 3 exit /b
if errorlevel 2 goto remove
goto install

:askinstall
echo  Egkatastasi ston fakelo / Install in the folder %DEST%
"%SYS%\choice.exe" /c YN /m " Na ginei i egkatastasi / Install now"
if errorlevel 2 exit /b

:install
if not exist "%~dp0veagle.ps1" goto nozip
if /I "%~dp0"=="%DEST%\" goto same
if exist "%DEST%" rmdir /s /q "%ProgramFiles%\VeagleToolkit"
mkdir "%DEST%\web" "%DEST%\lib" "%DEST%\en\web"
for %%F in (veagle.ps1 VEAGLE.bat VEAGLE-Admin.bat VEAGLE-Install.bat ODHGIES.txt INSTRUCTIONS.txt README.md) do copy /y "%~dp0%%F" "%DEST%\" >nul || goto failed
for %%F in (index.html app.js safe.js tips.js my-tips.js style.css icon.png) do copy /y "%~dp0web\%%F" "%DEST%\web\" >nul || goto failed
for %%F in (index.html app.js safe.js tips.js my-tips.js style.css icon.png) do copy /y "%~dp0en\web\%%F" "%DEST%\en\web\" >nul || goto failed
copy /y "%~dp0en\veagle.ps1" "%DEST%\en\" >nul || goto failed
copy /y "%~dp0lib\Native.cs" "%DEST%\lib\" >nul || goto failed
echo.
echo  Egine i egkatastasi. / Installed.
echo.
"%SYS%\choice.exe" /c YN /m " Na mpei syntomefsi stin epifaneia ergasias / Add a desktop shortcut"
if errorlevel 2 goto done
"%PS%" -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LINK); $s.TargetPath=Join-Path $env:DEST 'VEAGLE-Admin.bat'; $s.IconLocation=(Join-Path $env:SystemRoot 'System32\shell32.dll')+',21'; $s.Save()"
echo  Mpike i syntomefsi / Shortcut added: "Veagle Toolkit (admin)".
:done
echo.
echo  Anoixe to apo ti syntomefsi i apo to %DEST%\VEAGLE-Admin.bat
echo  Open it from the shortcut or from %DEST%\VEAGLE-Admin.bat
pause
exit /b

:remove
cd /d "%SystemRoot%"
if exist "%LINK%" del /q "%LINK%"
rem  O fakelos svinetai se mia grammi, giati mporei na periexei kai afto to arxeio.
echo  Afairethike to Veagle Toolkit. Pata ena pliktro gia kleisimo.
echo  Veagle Toolkit was removed. Press any key to close.
pause >nul
rmdir /s /q "%ProgramFiles%\VeagleToolkit" & exit /b

:same
echo  Afto to arxeio trexei idi apo ton egkatestimeno fakelo.
echo  Gia enimerosi, trexe to VEAGLE-Install.bat apo ton neo fakelo pou katevases.
echo.
echo  This file is already running from the installed folder.
echo  To update, run VEAGLE-Install.bat from the new folder you downloaded.
pause
exit /b

:failed
echo  Kati den antigraftike. Kleise ta anoixta parathyra tou Veagle kai dokimase xana.
echo  Something was not copied. Close any open Veagle windows and try again.
pause
exit /b

:nozip
echo  Anoixes to arxeio mesa apo to ZIP.
echo  Dexi klik sto ZIP, "Exagogi olon" (Extract All), kai anoixe ton neo fakelo.
echo.
echo  You opened the file from inside the ZIP.
echo  Right click the ZIP, "Extract All", and open the new folder.
pause
exit /b
