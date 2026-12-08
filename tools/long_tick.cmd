@echo off
rem Windows Task Scheduler entry point for tools\kaggle_long_tick.py (runs every 30 min).
set PATH=D:\miniconda;D:\miniconda\Scripts;%PATH%
set PYTHONIOENCODING=utf-8
cd /d D:\HuaweiMoveData\Users\18547\Desktop\RLtheLEGO
D:\miniconda\python.exe tools\kaggle_long_tick.py >> results\long_A\tick_stdout.log 2>&1
