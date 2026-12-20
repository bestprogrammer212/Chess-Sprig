# main.py - entry point for MicroPython on the Sprig (Pico W).
import gc
import time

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
