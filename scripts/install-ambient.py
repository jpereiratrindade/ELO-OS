#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
"""Install the ambient launcher for the current GNOME desktop user."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess


def argument(value):
    return '"' + str(value).replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%') + '"'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--toolbox', help='Run inside this existing Toolbox (Qt Multimedia dependencies)')
    parser.add_argument('--idle-seconds', type=int, default=300)
    args = parser.parse_args()
    if args.idle_seconds < 1 or not args.binary.is_file():
        parser.error('Use um binário existente e espera positiva')
    home = Path.home()
    config = home / '.config/elo-terminal'
    if not all((config / name).is_file() for name in ('server.url', 'terminal.token')):
        parser.error('Provisione primeiro este PC com install-terminal.py')
    library = home / '.local/share/elo-ambient'
    library.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.binary, library / 'elo-client')
    shutil.copy2(Path(__file__).with_name('elo-ambient.py'), library / 'elo-ambient.py')
    command = ['/usr/bin/python3', str(library / 'elo-ambient.py'), '--binary',
               str(library / 'elo-client'), '--idle-seconds', str(args.idle_seconds)]
    if args.toolbox:
        command = ['/usr/bin/toolbox', 'run', '--container', args.toolbox] + command
    units = home / '.config/systemd/user'
    units.mkdir(parents=True, exist_ok=True)
    (units / 'elo-ambient.service').write_text('\n'.join([
        '[Unit]', 'Description=ELO presentation while GNOME desktop is idle',
        'After=graphical-session.target', 'PartOf=graphical-session.target', '',
        '[Service]', 'ExecStart=' + ' '.join(map(argument, command)),
        'Restart=on-failure', 'RestartSec=10', 'TimeoutStopSec=8', 'KillMode=control-group',
        'UMask=0077', '', '[Install]', 'WantedBy=graphical-session.target', '']))
    subprocess.run(['systemctl', '--user', 'disable', '--now', 'elo-client.service'], check=True)
    subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True)
    names = [name for name in ('DISPLAY', 'WAYLAND_DISPLAY', 'XAUTHORITY', 'XDG_RUNTIME_DIR') if os.environ.get(name)]
    if names:
        subprocess.run(['systemctl', '--user', 'import-environment', *names], check=True)
    subprocess.run(['systemctl', '--user', 'enable', 'elo-ambient.service'], check=True)
    subprocess.run(['systemctl', '--user', 'restart', 'elo-ambient.service'], check=True)
    print(f'Modo ambiente instalado: {args.idle_seconds} segundos de inatividade')


if __name__ == '__main__':
    main()
