@echo off
REM Flash the NodeMCU (ESP32) with the BLE bridge firmware via esptool (CMD).
REM Usage:
REM   1) In Arduino IDE: Sketch -> Export compiled binary
REM      -> creates nodemcu_bridge_ble.ino.bootloader.bin / .partitions.bin / .bin
REM         in this folder (nodemcu_bridge\)
REM   2) pip install esptool
REM   3) Connect NodeMCU via USB, find its COM port in Device Manager
REM   4) Hold BOOT button, run this script, release BOOT at "Connecting..."
REM   5) The script asks for the COM port interactively

set /p PORT=COM-Port eingeben (z.B. COM3): 
set BAUD=921600
set DIR=%~dp0

echo Expected firmware files:
dir /b "%DIR%nodemcu_bridge_ble.ino*.bin" 2>nul
if not exist "%DIR%nodemcu_bridge_ble.ino.bin" (
  echo.
  echo MISSING BIN FILES - in Arduino IDE: Sketch -> Export compiled binary, then retry.
  pause
  exit /b 1
)

python -m esptool --chip esp32 --port %PORT% --baud %BAUD% ^
  write-flash --force -z 0x1000 "%DIR%nodemcu_bridge_ble.ino.bootloader.bin" ^
  0x8000 "%DIR%nodemcu_bridge_ble.ino.partitions.bin" ^
  0x10000 "%DIR%nodemcu_bridge_ble.ino.bin"

if errorlevel 1 (
  echo.
  echo UPLOAD FAILED - check: COM port correct? BOOT held during start? cable/driver OK?
  pause
) else (
  echo.
  echo DONE. Open a serial monitor at 115200 baud - expect:
  echo   BLE SprigBridge advertising - waiting for Sprig
)
pause
