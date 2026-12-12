@echo off
REM ============================================================
REM  Parametre taramasi - Windows (kurulum + calistirma)
REM  Kullanim:  calistir_windows.bat            (girdi\resim.png kullanir)
REM             calistir_windows.bat foto.jpg   (baska goruntu)
REM  Cift tikla veya cmd'den calistir. Kesilirse tekrar calistir:
REM  kaldigi yerden devam eder.
REM ============================================================
cd /d "%~dp0"

set IMG=%~1
if "%IMG%"=="" set IMG=girdi\resim.png

if not exist "%IMG%" (
    mkdir girdi 2>nul
    echo HATA: "%IMG%" bulunamadi.
    echo Goruntunu "girdi" klasorune resim.png adiyla koy ve tekrar calistir.
    pause
    exit /b 1
)

REM --- Sanal ortam + kurulum (sadece ilk seferde) ---
if not exist ".venv\Scripts\python.exe" (
    echo Sanal ortam olusturuluyor...
    python -m venv .venv || (echo Python bulunamadi. python.org'dan 3.10+ kur ve "Add to PATH" sec. & pause & exit /b 1)
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements_sweep.txt || (echo Paket kurulumu basarisiz. & pause & exit /b 1)
)

REM --- Klasorler ---
mkdir sonuclar 2>nul
mkdir sonuclar\k_attraction 2>nul
mkdir sonuclar\k_repulsion 2>nul
mkdir sonuclar\gamma 2>nul
mkdir sonuclar\radius 2>nul

REM --- Tarama ---
".venv\Scripts\python.exe" parameter_sweep.py --image "%IMG%" --out sonuclar
echo.
echo Bitti. PNG'ler sonuclar\ klasorunde.
pause
