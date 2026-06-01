@echo off
setlocal
set "PATH=C:\Windows\System32\WindowsPowerShell\v1.0;%PATH%"
echo Testing PowerShell...
powershell -NoProfile -Command "Write-Host 'PowerShell works! Version:'; $PSVersionTable.PSVersion"
