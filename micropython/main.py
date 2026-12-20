# main.py - entry point for MicroPython on the Sprig (Pico W).
import gc
import time

# Perf (ramblinggeek.dev U2F article): RP2040 overclock 125 -> 250 MHz.
# Stable at the default 1.1 V core; USB serial and CYW43 WiFi still work at 250 MHz.
import machine
try:
    machine.freq(250_000_000)
    print('sys freq:', machine.freq())
except Exception as e:
    print('overclock failed:', e)

gc.collect()
print('boot: free heap', gc.mem_free())

try:
    import app
    app.main()
except KeyboardInterrupt:
    raise  # Ctrl-C must reach the REPL (MicroPython: KeyboardInterrupt is an Exception)
except Exception as e:
    import sys
    print('FATAL:', e)
    sys.print_exception(e)  # rp2 has no traceback module
    try:
        import display
        display.show_error(e, [str(e)])
        time.sleep(20)  # leave the error on screen, then REPL
    except Exception:
        pass
