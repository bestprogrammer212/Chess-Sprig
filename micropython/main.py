# main.py - entry point for MicroPython on the Sprig (Pico W).
import gc
import time

gc.collect()
print('boot: free heap', gc.mem_free())

try:
    import app
    app.main()
except Exception as e:
    import traceback
    print('FATAL:', e)
    traceback.print_exc()
    try:
        import display
        display.show_error(e, traceback.format_exc().splitlines()[-8:])
        time.sleep(20)  # leave the error on screen, then REPL
    except Exception:
        pass
