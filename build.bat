@echo off
echo Building Optimus Prime Assistant...
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name "OptimusPrime" --add-data "config.json;." --add-data "Alam_data.txt;." --add-data "schedule.txt;." Optimus.py
echo Build complete. The executable is in the 'dist' folder.
pause