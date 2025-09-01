@echo off
chcp 65001
echo.
echo =================================================
echo  [AUTO] Used Car Model Encyclopedia
echo =================================================
echo.

:menu
echo 📋 Please select an execution option:
echo.
echo 1.  Run Streamlit Web App
echo 2.  Initialize Database
echo 3.  Run Data Crawling
echo 4.  Start Scheduler
echo 5.  System Test
echo 6.  Generate Sample Data
echo 7.  Generate Daily Report
echo 8.  Cleanup Data
echo 9.  Exit
echo.

set /p choice="Select (1-9): "

if "%choice%"=="1" goto run_app
if "%choice%"=="2" goto init_db
if "%choice%"=="3" goto crawl_data
if "%choice%"=="4" goto start_scheduler
if "%choice%"=="5" goto test_system
if "%choice%"=="6" goto init_sample_data
if "%choice%"=="7" goto daily_report
if "%choice%"=="8" goto cleanup_data
if "%choice%"=="9" goto exit
goto menu

:run_app
echo  Starting Streamlit web app...
python run.py run
pause
goto menu

:init_db
echo  Initializing the database...
python run.py init
pause
goto menu

:crawl_data
echo  Starting data crawling...
python run.py crawl
pause
goto menu

:start_scheduler
echo  Starting the scheduler...
echo Press Ctrl+C to exit.
python scheduler_enhanced.py --config config/scheduler_config.json
pause
goto menu

:test_system
echo  Running system tests...
python run.py test
python scheduler_enhanced.py --test
pause
goto menu

:init_sample_data
echo  Generating sample data...
python init_data.py
pause
goto menu

:daily_report
echo  Generating daily report...
python scheduler_enhanced.py --task report
pause
goto menu

:cleanup_data
echo  Starting data cleanup...
python scheduler_enhanced.py --task cleanup
pause
goto menu

:exit
echo  Exiting the program.
exit /b 0