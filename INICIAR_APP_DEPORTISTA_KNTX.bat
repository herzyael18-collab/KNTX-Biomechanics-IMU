@echo off
title KNTX Athlete Studio - Liquid Glass
cd /d "c:\Proyectos\Proyectos 7\KNTX-Biomechanics-IMU"
python software\capture\kntx_athlete_app.py --port COM4
pause
