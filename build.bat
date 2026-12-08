@echo off
rem Сборка exe под Windows. Запускать из папки autocorr_prj.
python -m venv .venv-build || goto :err
call .venv-build\Scripts\activate.bat
python -m pip install -r requirements-dev.txt || goto :err
pyinstaller --noconfirm --clean autocorr_app.spec || goto :err
echo Готово: dist\AutocorrApp.exe
goto :eof
:err
echo Ошибка сборки
exit /b 1
