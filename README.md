# Vice City Sleep Control

A Windows Sleep timer with a neon Vice City-inspired interface.

## Features
- Windows Sleep immediately or after a countdown.
- Preset durations, including seconds and minutes.
- Custom hours, minutes, and seconds.
- Increase or decrease the timer while it is running.
- Pause, resume, and reset controls.
- Remembers the last selected duration.
- Automatically starts the saved countdown on launch (15 seconds on first run).
- Closing the window silently cancels the pending countdown.

## Download
- **Releases:** when a version tag such as `v1.0.0` is pushed, GitHub Actions builds the EXE and attaches it to a GitHub Release.
- **Actions artifacts:** you can also run the workflow manually from the Actions tab and download the generated Windows EXE artifact (retained for 30 days).

## Run from source
Requires Windows and Python 3.12+ with Tkinter available.

```powershell
python Vice_City_Sleep_Control.py
```

## Build a single-file EXE
Place `Vice_City_Sleep_Control.py` and `Build_Vice_City_EXE_Fixed.bat` in the same folder, then run the BAT file. It installs PyInstaller and creates:

`dist\Vice City Sleep Control.exe`

## Important
The app starts its countdown automatically when launched. On expiry it requests Windows Sleep. Save your work before launching. Closing the app cancels the countdown.

## License
No license is currently specified. All rights remain with the author unless a license is added.
