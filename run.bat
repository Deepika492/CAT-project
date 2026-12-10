@echo off
title MQIST - Manufacturing Quality Inspection and Machine Status Tracking
echo ======================================================================
echo Starting MQIST Web Application...
echo http://127.0.0.1:5000
echo ======================================================================
cd /d "%~dp0\mqist"
python app.py
pause
