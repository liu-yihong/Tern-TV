#!/usr/bin/env python3
import os, time, subprocess, threading, select
from evdev import UInput, ecodes as e, AbsInfo, InputDevice, list_devices

BTN = [e.BTN_SOUTH, e.BTN_EAST, e.BTN_NORTH, e.BTN_WEST, e.BTN_TL, e.BTN_TR, e.BTN_TL2, e.BTN_TR2,
       e.BTN_SELECT, e.BTN_START, e.BTN_MODE, e.BTN_THUMBL, e.BTN_THUMBR,
       e.BTN_DPAD_UP, e.BTN_DPAD_DOWN, e.BTN_DPAD_LEFT, e.BTN_DPAD_RIGHT, e.KEY_F10]
ABS = [(e.ABS_X, AbsInfo(value=9, min=0, max=18, fuzz=0, flat=9, resolution=0)),
       (e.ABS_Y, AbsInfo(value=9, min=0, max=18, fuzz=0, flat=9, resolution=0)),
       (e.ABS_RX, AbsInfo(value=9, min=0, max=18, fuzz=0, flat=9, resolution=0)),
       (e.ABS_RY, AbsInfo(value=9, min=0, max=18, fuzz=0, flat=9, resolution=0))]
cap = {e.EV_KEY: BTN, e.EV_ABS: ABS}

def fake_paths():
    out = []
    for path in list_devices():
        try:
            d = InputDevice(path)
            if d.name == 'Fake Keyboard': out.append(path)
        except Exception: pass
    return out

def run_case(label, binary):
    print('=== CASE', label, binary, flush=True)
    before = set(fake_paths())
    env = dict(os.environ)
    env['SDL_GAMECONTROLLERCONFIG_FILE'] = '/usr/config/SDL-GameControllerDB/gamecontrollerdb.txt'
    env['SDL_GAMECONTROLLER_IGNORE_DEVICES'] = '0x0000/0x0000'
    env['HOTKEY'] = 'guide'
    p = subprocess.Popen([binary, 'probe', '-c', '/storage/roms/ports/tern-tv/tern.gptk'],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)
    out = []
    def reader():
        try:
            for line in p.stdout: out.append(line.rstrip())
        except Exception: pass
    threading.Thread(target=reader, daemon=True).start()
    fake = None; fp = None
    for _ in range(80):
        time.sleep(0.1)
        cand = [x for x in fake_paths() if x not in before]
        if cand:
            try: fake = InputDevice(cand[0]); fp = cand[0]; break
            except Exception: pass
    print('fake:', fp, 'alive_before_F10:', p.poll() is None, flush=True)
    events = []
    if fake:
        def mon():
            try:
                while p.poll() is None:
                    r, _, _ = select.select([fake], [], [], 0.1)
                    if r:
                        for ev in fake.read():
                            if ev.type == e.EV_KEY: events.append((ev.code, ev.value))
            except Exception: pass
        threading.Thread(target=mon, daemon=True).start()
    time.sleep(1.0)
    print('press KEY_F10 (68) ...', flush=True)
    vpad.write(e.EV_KEY, e.KEY_F10, 1); vpad.syn(); time.sleep(0.35)
    vpad.write(e.EV_KEY, e.KEY_F10, 0); vpad.syn(); time.sleep(1.0)
    rc = p.poll()
    print('after F10 rc=', rc, 'alive=', rc is None, flush=True)
    if rc is None:
        events.clear()
        vpad.write(e.EV_KEY, e.BTN_SOUTH, 1); vpad.syn(); time.sleep(0.35)
        vpad.write(e.EV_KEY, e.BTN_SOUTH, 0); vpad.syn(); time.sleep(0.5)
        names = ['%s(%d)=%d' % (e.bytype.get(e.EV_KEY, {}).get(c, str(c)), c, v) for c, v in events]
        print('after A events:', ', '.join(names) or '(none)', flush=True)
        p.terminate()
    try: p.wait(timeout=3)
    except Exception:
        try: p.kill()
        except Exception: pass
    time.sleep(0.4)
    if fake:
        try: fake.close()
        except Exception: pass
    print('--- gptokeyb output ---', flush=True)
    print('\n'.join(out[-25:]), flush=True)
    print('', flush=True)

vpad = UInput(events=cap, name='vpad', bustype=0x03, vendor=0x1234, product=0x5678, version=1)
print('vpad:', vpad.device.path, flush=True)
time.sleep(1.2)
try:
    run_case('STOCK', '/usr/bin/gptokeyb')
    run_case('PATCHED', '/tmp/gptokeyb_patched')
finally:
    vpad.close()
    time.sleep(0.2)
