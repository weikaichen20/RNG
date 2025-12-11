@echo off
taskkill /f /im explorer.exe
CD /d %userprofile%\AppData\Local
DEL IconCache.db /a
CD /d %userprofile%\AppData\Local\Microsoft\Windows\Explorer
DEL iconcache_*.db /a
start explorer.exe
echo icon cache clean done
pause