bat = r"C:\project\engine\greyline\启动游戏_灰区撤离.bat"
lines = [
    "@echo off",
    "REM Greyline one-click launcher: UE5 offline standalone game window",
    'tasklist /FI "IMAGENAME eq PatchBacktracer.exe" | find /I "PatchBacktracer.exe" >nul',
    'if errorlevel 1 start "GreylineWatchdog" /min "C:\\project\\engine\\greyline\\tools\\PatchBacktracer.exe"',
    'start "GreylineGame" "C:\\Program Files\\Epic Games\\UE_5.9\\Engine\\Binaries\\Win64\\UnrealEditor.exe" "C:\\project\\engine\\greyline\\Greyline.uproject" L_GreylinePort -game -offline -trace=none -windowed -ResX=1920 -ResY=1080 -WinX=80 -WinY=40 -ExecCmds=DisableAllScreenMessages',
    "exit /b 0",
    ""
]
data = "\r\n".join(lines).encode("ascii")
with open(bat, "wb") as f:
    f.write(data)
print("BAT written:", open(bat, "rb").read().decode("ascii"), flush=True)
