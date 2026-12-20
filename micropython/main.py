# main.py - entry point for MicroPython on the Sprig (Pico W).
import gc
import time

# Perf (ramblinggeek.dev U2F article): RP2040 overclock 125 -> 250 MHz.
import machine
try:
    machine.freq(250_000_000)
    print('sys freq:', machine.freq())
except Exception as e:
    print('overclock failed:', e)

gc.collect()
print('boot: free heap', gc.mem_free())

try:
    # Big modules are shipped as .mpy (see tests/build_mpy.py) so they load as one
    # compact block - the gc never compacts, and runtime-parsed .py bytecode of this
    # size fragments the heap so badly that TLS fails with ENOMEM.
    # display.py stays .py (uses @micropython.viper, needs runtime compile).
    import display
    _disp = display.Display(start_thread=False)
    gc.collect()
    import app
    gc.collect()
    print('post-import free', gc.mem_free())
    app.main(_disp)
except KeyboardInterrupt:
    raise  # Ctrl-C must reach the REPL
except Exception as e:
    import sys
    print('FATAL:', e)
    sys.print_exception(e)
    try:
        import display
        display.show_error(e, [str(e)])
        time.sleep(20)
    except Exception:
        pass
