# wifi_con.py - WiFi connect for MicroPython on Pico W (CYW43).
import network
import time
from tutil import monotonic
import json

_wlan = None


def load_saved(path='/wifi.json'):
    try:
        c = json.load(open(path))
        return c.get('ssid', ''), c.get('password', '')
    except Exception:
        return '', ''


def save(ssid, password, path='/wifi.json'):
    try:
        json.dump({'ssid': ssid, 'password': password}, open(path, 'w'))
        return True
    except Exception:
        return False


def connect(ssid, password, timeout=30):
    """Connect and return the WLAN object, or None on failure."""
    global _wlan
    if not ssid:
        return None
    w = network.WLAN(network.STA_IF)
    _wlan = w
    try:
        w.active(True)
    except Exception:
        pass
    try:
        if w.isconnected():
            return w
    except Exception:
        pass
    for attempt in range(3):
        t0 = monotonic()
        try:
            w.connect(ssid, password)
        except Exception as e:
            print('wifi: connect() raised', e)
        while monotonic() - t0 < timeout:
            try:
                if w.isconnected():
                    print('wifi: connected', w.ifconfig()[0])
                    return w
            except Exception:
                pass
            time.sleep(0.5)
        print('wifi: attempt %d failed' % attempt)
        try:
            w.active(False)
            time.sleep(2)
            w.active(True)
            time.sleep(2)
        except Exception:
            pass
    print('wifi: FAILED', ssid)
    return None


def ensure(ssid='', password=''):
    """Use given credentials, else /wifi.json. Returns WLAN or None."""
    if not ssid:
        ssid, password = load_saved()
    if not ssid:
        return None
    w = connect(ssid, password)
    if w is None:
        # one radio off/on cycle often fixes CYW43 'Unknown failure 1'
        try:
            w2 = network.WLAN(network.STA_IF)
            w2.active(False)
            time.sleep(2)
            w2.active(True)
            time.sleep(1)
            w = connect(ssid, password, timeout=20)
        except Exception as e:
            print('wifi: retry failed', e)
    return w
