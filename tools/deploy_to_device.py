#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Repeatable dev deploy of Tern TV to the device via work/tv_migration/bin/dev.py."""
import os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT.parent / 'work' / 'tv_migration' / 'bin' / 'dev.py'
TARGET = '/storage/roms/ports/tern-tv'

def dev(*args):
    print('[dev]', *args, flush=True)
    subprocess.run([sys.executable, str(DEV), *map(str, args)], check=True)

def main():
    if not os.environ.get('TV_SSH_PW'):
        print('TV_SSH_PW is not set; export it in the environment first'); return 2
    files = []
    for p in sorted((ROOT / 'src').glob('*.lua')):
        files.append((p, TARGET + '/src/' + p.name))
    for p in sorted((ROOT / 'assets' / 'fonts').glob('*')):
        if p.is_file(): files.append((p, TARGET + '/fonts/' + p.name))
    for p in sorted((ROOT / 'assets' / 'licenses').glob('*')):
        if p.is_file(): files.append((p, TARGET + '/licenses/' + p.name))
    files += [
        (ROOT / 'fonts.conf', TARGET + '/fonts.conf'),
        (ROOT / 'deploy' / 'tern.gptk', TARGET + '/tern.gptk'),
        (ROOT / 'deploy' / 'fallback.conf', TARGET + '/fallback.conf'),
        (ROOT / 'THIRD_PARTY.md', TARGET + '/THIRD_PARTY.md'),
        (ROOT / 'deploy' / 'update_sources.sh', TARGET + '/update_sources.sh'),
        # uiux18 in-app update: stub -> ports_scripts entry; slot-aware launcher -> run.sh;
        # downloader/stager -> selfupdate.sh.  State stays in TARGET; no slots are written.
        (ROOT / 'deploy' / 'stub.sh', '/storage/roms/ports_scripts/tern-tv.sh'),
        (ROOT / 'deploy' / 'tern-tv.sh', TARGET + '/run.sh'),
        (ROOT / 'deploy' / 'selfupdate.sh', TARGET + '/selfupdate.sh'),
        (ROOT / 'deploy' / 'tern-tv.png', '/storage/roms/ports_scripts/images/tern-tv.png'),
    ]
    for local, _ in files:
        if not local.is_file(): raise SystemExit('missing ' + str(local))
    dev('run', 'systemctl stop emustation; sleep 1; killall -9 mpv 2>/dev/null; sleep 1')
    try:
        dev('run', 'mkdir -p %s/src %s/fonts %s/licenses %s/bin' % (TARGET, TARGET, TARGET, TARGET))
        for local, remote in files:
            dev('put', str(local), remote)
        dev('run', 'chmod 755 /storage/roms/ports_scripts/tern-tv.sh %s/run.sh %s/selfupdate.sh %s/update_sources.sh; cd %s/src && lua -e \'print(loadfile("tv.lua") and "TV_SYNTAX_OK" or "TV_SYNTAX_ERR"); print(loadfile("bitmap.lua") and "BITMAP_OK" or "BITMAP_ERR")\' ' % (TARGET, TARGET, TARGET, TARGET))
    finally:
        dev('run', 'systemctl start emustation; sleep 7; echo ES=$(systemctl is-active emustation)')
    print('Tern TV dev deploy complete. State files (settings/goodlines/favorites/recents/resume) were not overwritten.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
