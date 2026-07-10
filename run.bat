@echo off
set IMAGE_NAME=forge-router

echo Building Docker image...
docker build -t %IMAGE_NAME% .

if errorlevel 1 (
    echo Docker build failed.
    pause
    exit /b 1
)

if not exist input mkdir input
if not exist output mkdir output

echo Running Docker container...
docker run --rm ^
    -v "%cd%\input:/app/input" ^
    -v "%cd%\output:/app/output" ^
    %IMAGE_NAME%

pause
