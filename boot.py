# boot.py - runs before code.py at every boot.
# 1) proves autorun works and starts /boot.log
# 2) red display flash proves display + backlight + pins are alive
print('boot.py ran')
try:
    import board, busio, digitalio, displayio
    from fourwire import FourWire
    from adafruit_st7735r import ST7735R
    try:
        displayio.release_displays()
    except Exception:
        pass
    spi = busio.SPI(board.GP18, board.GP19, board.GP16)
    bl = digitalio.DigitalInOut(board.GP17)
    bl.direction = digitalio.Direction.OUTPUT
    bl.value = True
    disp = ST7735R(FourWire(spi, command=board.GP22, chip_select=board.GP20, reset=board.GP26), width=160, height=128, rotation=270)
    bmp = displayio.Bitmap(160, 128, 2)
    pal = displayio.Palette(2)
    pal[0] = 0x000000
    pal[1] = 0xFF0000
    g = displayio.Group()
    g.append(displayio.TileGrid(bmp, pixel_shader=pal))
    disp.root_group = g
    bmp.fill(1)
except Exception as e:
    print('display init failed:', e)
# Release boot diagnostics resources so code.py can reuse GP17 and the display bus.
import gc
try:
    disp.root_group = None
except Exception:
    pass
try:
    bl.deinit()
except Exception:
    pass
try:
    spi.deinit()
except Exception:
    pass
try:
    displayio.release_displays()
except Exception:
    pass
for _boot_name in ('bl', 'spi', 'disp', 'bmp', 'pal', 'g'):
    try:
        del globals()[_boot_name]
    except Exception:
        pass
gc.collect()
