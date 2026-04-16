@echo off
echo ====================================
echo   KrishiSahayak - PostgreSQL Setup
echo ====================================
echo.

:: Use PostgreSQL 15 bin path directly (port 5433)
set "PSQL=psql"
if exist "C:\Program Files\PostgreSQL\15\bin\psql.exe" (
    set "PSQL=C:\Program Files\PostgreSQL\15\bin\psql.exe"
)

echo Checking PostgreSQL 15 connection (port 5433)...

:: Try connecting with postgres user on port 5433
"%PSQL%" -U postgres -d postgres -p 5433 -c "SELECT 1" >nul 2>&1
if errorlevel 1 (
    echo ERROR: Cannot connect to PostgreSQL.
    echo   Make sure PostgreSQL 15 service is running:
    echo   1. Open Services (Win+R, type services.msc)
    echo   2. Find "postgresql-x64-15" and Start it
    echo   Or run: net start postgresql-x64-15
    echo   Note: PostgreSQL 15 runs on port 5433
    pause
    exit /b 1
)
echo   PostgreSQL is running!

echo.
echo Creating database user 'krishiuser'...
"%PSQL%" -U postgres -d postgres -p 5433 -tAc "SELECT 1 FROM pg_roles WHERE rolname='krishiuser'" | findstr "1" >nul 2>&1
if not errorlevel 1 (
    echo   User 'krishiuser' already exists.
) else (
    "%PSQL%" -U postgres -d postgres -p 5433 -c "CREATE USER krishiuser WITH PASSWORD 'krishi123';"
    echo   User created.
)

echo.
echo Creating database 'krishisahayak'...
"%PSQL%" -U postgres -d postgres -p 5433 -tAc "SELECT 1 FROM pg_database WHERE datname='krishisahayak'" | findstr "1" >nul 2>&1
if not errorlevel 1 (
    echo   Database 'krishisahayak' already exists.
) else (
    "%PSQL%" -U postgres -d postgres -p 5433 -c "CREATE DATABASE krishisahayak OWNER krishiuser;"
    echo   Database created.
)

"%PSQL%" -U postgres -d postgres -p 5433 -c "GRANT ALL PRIVILEGES ON DATABASE krishisahayak TO krishiuser;" >nul 2>&1

echo.
echo ====================================
echo   Database setup complete!
echo ====================================
echo.
echo   Next steps:
echo   1. Set your Gemini API key:
echo      set GEMINI_API_KEY=your-key-here
echo   2. Run: start.bat
echo.
pause
