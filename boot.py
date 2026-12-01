# boot.py - runs before code.py at every boot; proves autorun works and starts /boot.log
print('boot.py ran')
try:
    f = open('/boot.log', 'a')
    f.write('boot.py ran\n')
    f.close()
except Exception as e:
    print('boot.log write failed:', e)
