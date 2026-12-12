# RTX 2060 Gaming Studio

Windows 11 desktop companion for the installed NVIDIA driver. This folder runs independently of the Linux kernel project. Development build, pending Windows and hardware validation.

## Install

Use Python 3.10 or newer with Tcl/Tk from python.org. Open PowerShell in this folder.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install "obsws-python>=1.7,<2"
.\.venv\Scripts\python.exe studio.py
```

For later launches use the last line. The dashboard can run without the OBS package. No administrator rights are needed.

## Recording and clips

1. In OBS Studio 30 or later select your game scene, Game Capture source and audio devices. Use a 1920×1080 canvas and output at 60 FPS.
2. Under Output choose Advanced and Recording. Select MKV, NVIDIA NVENC H.264, CQP 20, preset P5, single pass, two B-frames and look-ahead off. Choose a recording folder with free space.
3. For clips enable Replay Buffer in Output. Choose the duration and memory budget in OBS. Bind Save Replay in OBS Hotkeys for use in-game.
4. Under Tools → WebSocket Server Settings enable the server and authentication on port 4455. Keep the password private. Enter it in Studio and click Refresh. Studio connects to localhost and keeps the password in memory only.
5. Record and Stop recording control the current OBS scene. Start replay begins buffering. Save clip writes a clip through OBS. Stop replay ends buffering. Refresh after changes outside Studio. Closing Studio leaves OBS running. Check OBS itself if a command times out.

## Game profiles and data

Choose CS2, R6 or PUBG. Steam launches the selected title. Suggestions and saved notes are manual references. Apply graphics settings in the game. Studio leaves game files, clocks and driver settings unchanged.

GPU 0 readings come from nvidia-smi once per second. Encoder use covers all applications. A dash indicates missing data. Choose off or nvenc as a CSV label and toggle logging separately from OBS. Logs and profile notes live in %USERPROFILE%\\RTX2060.

Compare FPS opens the offline viewer for PresentMon frame CSVs. The dashboard's one-second hardware logs do not contain frame times. The standalone monitor.py command remains available.
