@echo off
rem Sets up the RStudio example on Windows (macOS and Linux: setup.sh).
rem
rem   1. Creates a Python environment with uv in examples\rstudio\.venv and
rem      installs canvasxpress from this checkout with its rstudio and shiny extras.
rem   2. Writes examples\rstudio\warming.Rproj from warming.Rproj.template,
rem      pointing RStudio at that environment's Python.
rem   3. Installs the R packages reticulate and rstudioapi if R is found.
rem
rem Usage: examples\rstudio\setup.bat [--python 3.13]
rem Then open examples\rstudio\warming.Rproj in RStudio. Run it again at any
rem time, such as after moving the checkout: it rebuilds the environment and
rem project.
setlocal

rem Before the options are read: shift also shifts %0, the script's own path.
set "HERE=%~dp0"
set "HERE=%HERE:~0,-1%"
if not exist "%HERE%\warming.Rproj.template" (
    echo Cannot find warming.Rproj.template beside this script in %HERE% 1>&2
    exit /b 1
)

set "PYTHON_VERSION=3.13"
:parse
if "%~1"=="" goto parsed
if /i "%~1"=="--python" (
    set "PYTHON_VERSION=%~2"
    shift
    shift
    goto parse
)
if /i "%~1"=="--help" goto usage
if /i "%~1"=="-h" goto usage
echo Unknown option: %~1 (try --help) 1>&2
exit /b 2
:usage
echo Usage: examples\rstudio\setup.bat [--python 3.13]
echo Creates examples\rstudio\.venv with uv, writes examples\rstudio\warming.Rproj
echo and installs the R packages reticulate and rstudioapi if R is found.
exit /b 0
:parsed

for %%I in ("%HERE%\..\..") do set "ROOT=%%~fI"
set "VENV=%HERE%\.venv"
set "PY=%VENV%\Scripts\python.exe"

where uv >nul 2>nul
if errorlevel 1 (
    echo uv was not found. Install it from https://docs.astral.sh/uv/ and run this script again. 1>&2
    exit /b 1
)

echo == Creating the Python %PYTHON_VERSION% environment in %VENV%
uv venv "%VENV%" --python %PYTHON_VERSION% --clear
if errorlevel 1 exit /b 1

if exist "%ROOT%\canvasxpress\version.txt" goto install
echo == Generating the package version file
pushd "%ROOT%"
uv run --no-project --with pytz --with gitpython python build_pkg_setup.py
set "STATUS=%ERRORLEVEL%"
popd
if not "%STATUS%"=="0" exit /b 1
:install
echo == Installing canvasxpress[rstudio,shiny] from %ROOT%
uv pip install --python "%PY%" -e "%ROOT%[rstudio,shiny]"
if errorlevel 1 exit /b 1

echo == Writing %HERE%\warming.Rproj
"%PY%" -c "import os, pathlib, platform, sys; here = pathlib.Path(sys.argv[1]); text = (here / 'warming.Rproj.template').read_text(encoding='utf-8'); text = text.replace('@PYTHON_PATH@', pathlib.Path(os.path.abspath(sys.executable)).as_posix()).replace('@PYTHON_VERSION@', platform.python_version()); (here / 'warming.Rproj').write_text(text, encoding='utf-8')" "%HERE%"
if errorlevel 1 exit /b 1

rem Find Rscript on the PATH, else from R's registry entry (the R installer
rem does not add R to the PATH).
set "RSCRIPT="
for /f "delims=" %%R in ('where Rscript 2^>nul') do if not defined RSCRIPT set "RSCRIPT=%%R"
for %%K in (HKCU HKLM) do if not defined RSCRIPT for /f "tokens=2,*" %%A in ('reg query "%%K\Software\R-core\R" /v InstallPath 2^>nul ^| find "InstallPath"') do set "RSCRIPT=%%B\bin\Rscript.exe"
if defined RSCRIPT if not exist "%RSCRIPT%" set "RSCRIPT="
if not defined RSCRIPT goto no_r
echo == Checking the R packages with %RSCRIPT%
"%RSCRIPT%" "%HERE%\install_r_packages.R"
if errorlevel 1 exit /b 1
goto done
:no_r
echo == R was not found: install R, then run: Rscript examples\rstudio\install_r_packages.R

:done
echo.
echo Done. Open this project in RStudio (File ^> Open Project...):
echo     %HERE%\warming.Rproj
endlocal
