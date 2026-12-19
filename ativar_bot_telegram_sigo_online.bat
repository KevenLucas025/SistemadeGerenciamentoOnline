@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

:: ======================================================
:: ALTERNAR WEBHOOK DO TELEGRAM (RENDER <-> LOCALHOST)
:: ======================================================

set "URL_RENDER=https://sistemadegerenciamentoonline.onrender.com/api/telegram/webhook/"
set "URL_LOCAL=https://nk77zcdt-8000.brs.devtunnels.ms/api/telegram/webhook/"

:: Se quiser fixar o token aqui, substitua o valor abaixo (ou deixe vazio para digitar / ler do .env)
set "BOT_TOKEN="

if "%BOT_TOKEN%"=="" (
    if exist ".env" (
        for /f "usebackq tokens=1,* delims==" %%A in (".env") do (
            if "%%A"=="TELEGRAM_BOT_TOKEN" set "BOT_TOKEN=%%B"
        )
    )
)

:: Remove espacos e aspas extras caso tenha vindo do .env
set "BOT_TOKEN=%BOT_TOKEN: =%"
set "BOT_TOKEN=%BOT_TOKEN:"=%"

if "%BOT_TOKEN%"=="" (
    echo [!] TELEGRAM_BOT_TOKEN nao encontrado no .env desta pasta.
    set /p "BOT_TOKEN=Cole o token do seu bot do Telegram e pressione Enter: "
)

:menu
cls
echo ======================================================
echo   GERENCIADOR DE WEBHOOK DO TELEGRAM - SIGO
echo ======================================================
echo.
echo   [1] Apontar para RENDER    (Producao)
echo       %URL_RENDER%
echo.
echo   [2] Apontar para LOCALHOST (DevTunnel)
echo       %URL_LOCAL%
echo.
echo   [3] Consultar status atual (getWebhookInfo)
echo.
echo   [0] Sair
echo.
set /p "OPCAO=Escolha uma opcao: "

if "%OPCAO%"=="1" goto render
if "%OPCAO%"=="2" goto local
if "%OPCAO%"=="3" goto status
if "%OPCAO%"=="0" goto fim

echo.
echo Opcao invalida. Tente novamente.
timeout /t 2 >nul
goto menu

:render
echo.
echo Apontando webhook para o RENDER...
powershell -NoProfile -Command ^
  "Invoke-RestMethod -Method Post -Uri 'https://api.telegram.org/bot%BOT_TOKEN%/setWebhook' -ContentType 'application/json' -Body '{\"url\":\"%URL_RENDER%\",\"drop_pending_updates\":true}' | ConvertTo-Json"
echo.
pause
goto menu

:local
echo.
echo Apontando webhook para o LOCALHOST (DevTunnel)...
powershell -NoProfile -Command ^
  "Invoke-RestMethod -Method Post -Uri 'https://api.telegram.org/bot%BOT_TOKEN%/setWebhook' -ContentType 'application/json' -Body '{\"url\":\"%URL_LOCAL%\",\"drop_pending_updates\":true}' | ConvertTo-Json"
echo.
pause
goto menu

:status
echo.
echo Consultando webhook atual...
powershell -NoProfile -Command ^
  "Invoke-RestMethod -Method Get -Uri 'https://api.telegram.org/bot%BOT_TOKEN%/getWebhookInfo' | ConvertTo-Json -Depth 4"
echo.
pause
goto menu

:fim
endlocal
exit /b 0