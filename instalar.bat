@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  Painel de Baterias - instalacao
echo  -------------------------------

rem 1) Python
set "PYW="
where pythonw >nul 2>nul && set "PYW=pythonw"
if not defined PYW where pyw >nul 2>nul && set "PYW=pyw"
if not defined PYW (
    echo.
    echo  Python nao encontrado.
    echo  Instale o Python 3 (python.org ou Microsoft Store^) e rode este arquivo de novo.
    echo.
    pause
    exit /b 1
)
echo  [ok] Python encontrado

rem 2) ajudante do controle GameSir (compilado aqui a partir do codigo-fonte LeitorGameSir.cs)
set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if exist "%CSC%" (
    "%CSC%" /nologo /platform:x86 /optimize /out:controle_gamesir\LeitorGameSir.exe controle_gamesir\LeitorGameSir.cs >nul
    if exist controle_gamesir\LeitorGameSir.exe (echo  [ok] Leitor do controle GameSir pronto) else (echo  [!] Nao deu para preparar o leitor do controle - o resto funciona)
) else (
    echo  [!] .NET Framework 4 nao encontrado - o controle GameSir nao vai aparecer, o resto funciona
)

rem 3) abre o painel (na 1a vez ele ja se coloca para abrir junto com o Windows)
start "" %PYW% "%~dp0painel_baterias.pyw"
echo  [ok] Painel aberto - ele aparece no canto superior direito da tela
echo.
echo  Clique com o botao direito no painel para ver as opcoes.
echo.
pause
