#!/usr/bin/env python3
"""Compile the big MicroPython modules to .mpy (mpy-cross 1.29.0, matching the
device firmware) so they load as one compact block instead of fragmenting the
heap at runtime. display.py/main.py/config.py stay .py (viper / hand-edited)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MP = os.path.normpath(os.path.join(HERE, '..'))
MODULES = ['app', 'chess', 'net', 'lichess', 'buttons', 'wifi_con', 'font5x7', 'tutil']


def main():
    for m in MODULES:
        src = os.path.join(MP, m + '.py')
        dst = os.path.join(MP, m + '.mpy')
        subprocess.run([sys.executable, '-m', 'mpy_cross', '-o', dst, src], check=True)
        print('built', dst)


if __name__ == '__main__':
    main()
