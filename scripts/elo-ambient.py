#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
"""GNOME/Wayland ambient launcher. Never inhibits or changes screen locking."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess

from gi.repository import Gio, GLib


class Ambient:
    def __init__(self, seconds, binary):
        self.threshold = seconds * 1000
        self.binary = binary
        self.child = None
        self.used = False
        self.loop = GLib.MainLoop()
        self.idle = Gio.DBusProxy.new_for_bus_sync(
            Gio.BusType.SESSION, Gio.DBusProxyFlags.DO_NOT_AUTO_START, None,
            'org.gnome.Mutter.IdleMonitor', '/org/gnome/Mutter/IdleMonitor/Core',
            'org.gnome.Mutter.IdleMonitor', None)
        self.lock = Gio.DBusProxy.new_for_bus_sync(
            Gio.BusType.SESSION, Gio.DBusProxyFlags.DO_NOT_AUTO_START, None,
            'org.gnome.ScreenSaver', '/org/gnome/ScreenSaver',
            'org.gnome.ScreenSaver', None)
        self.lock.connect('g-signal', self.lock_changed)

    def lock_changed(self, proxy, sender, name, parameters):
        if name == 'ActiveChanged' and parameters.unpack()[0]:
            self.stop()

    def stop(self):
        if self.child:
            if self.child.poll() is None:
                self.child.terminate()
                try:
                    self.child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.child.kill()
                    self.child.wait()
            self.child = None
            print('Apresentação ambiente encerrada', flush=True)

    def tick(self):
        try:
            idle = self.idle.call_sync('GetIdletime', None, Gio.DBusCallFlags.NONE, 1000, None).unpack()[0]
            locked = self.lock.call_sync('GetActive', None, Gio.DBusCallFlags.NONE, 1000, None).unpack()[0]
            if idle < self.threshold or locked:
                self.stop()
                if idle < self.threshold:
                    self.used = False
            elif not self.used:
                self.used = True
                # Avoid presenting alongside the manually launched terminal.
                status = subprocess.run(['systemctl', '--user', 'is-active', '--quiet', 'elo-client.service'])
                if status.returncode == 0:
                    return True
                config = Path.home() / '.config/elo-terminal'
                args = [str(self.binary), '--ambient', '--content-dir',
                        str(Path.home() / '.local/share/elo-client/content'),
                        '--server', (config / 'server.url').read_text().strip(),
                        '--token-file', str(config / 'terminal.token')]
                if (config / 'ca.pem').exists():
                    args += ['--ca-file', str(config / 'ca.pem')]
                env = dict(os.environ, QT_QUICK_BACKEND='software', ELO_DESKTOP_CONTROLS='0')
                self.child = subprocess.Popen(args, env=env)
                print('Apresentação ambiente iniciada', flush=True)
        except (GLib.Error, OSError) as error:
            self.stop()
            print(f'Modo ambiente indisponível: {error}', flush=True)
        return True

    def run(self):
        for sig in (signal.SIGTERM, signal.SIGINT):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, self.quit)
        GLib.timeout_add(500, self.tick)
        print(f'Modo ambiente: espera de {self.threshold // 1000} segundos', flush=True)
        try:
            self.loop.run()
        finally:
            self.stop()

    def quit(self):
        self.loop.quit()
        return False


def library():
    return Path.home() / '.local/share/elo-ambient'


def settings():
    path = library() / 'settings.json'
    return json.loads(path.read_text()) if path.exists() else {'idle_seconds': 300, 'toolbox': None}


def systemctl(*args, check=True):
    return subprocess.run(['systemctl', '--user', *args], check=check, capture_output=True, text=True)


def status():
    value = settings()
    value.update(installed=(library() / 'elo-client').is_file(),
                 enabled=systemctl('is-enabled', '--quiet', 'elo-ambient.service', check=False).returncode == 0,
                 active=systemctl('is-active', '--quiet', 'elo-ambient.service', check=False).returncode == 0)
    return value


def unit_argument(value):
    return '"' + str(value).replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%') + '"'


def write_unit(value):
    command = ['/usr/bin/python3', str(library() / 'elo-ambient.py'), 'run',
               '--binary', str(library() / 'elo-client'), '--idle-seconds', str(value['idle_seconds'])]
    if value['toolbox']:
        command = ['/usr/bin/toolbox', 'run', '--container', value['toolbox']] + command
    units = Path.home() / '.config/systemd/user'
    units.mkdir(parents=True, exist_ok=True)
    (units / 'elo-ambient.service').write_text('\n'.join([
        '[Unit]', 'Description=ELO presentation while GNOME desktop is idle',
        'After=graphical-session.target', 'PartOf=graphical-session.target', '',
        '[Service]', 'ExecStart=' + ' '.join(map(unit_argument, command)),
        'Restart=on-failure', 'RestartSec=10', 'TimeoutStopSec=8', 'KillMode=control-group',
        'UMask=0077', '', '[Install]', 'WantedBy=graphical-session.target', '']))
    (library() / 'settings.json').write_text(json.dumps(value) + '\n')
    systemctl('daemon-reload')


def enable(seconds=None):
    if not (library() / 'elo-client').is_file():
        raise ValueError('Instale primeiro: scripts/elo-ambient.py install')
    value = settings()
    if seconds is not None:
        value['idle_seconds'] = seconds
    write_unit(value)
    # Keep a manually opened settings window alive; its service can be closed
    # with Encerrar ELO when the user is ready to leave the desktop idle.
    systemctl('disable', 'elo-client.service', check=False)
    names = [name for name in ('DISPLAY', 'WAYLAND_DISPLAY', 'XAUTHORITY', 'XDG_RUNTIME_DIR') if os.environ.get(name)]
    if names:
        systemctl('import-environment', *names)
    systemctl('enable', 'elo-ambient.service')
    systemctl('restart', 'elo-ambient.service')


def install(binary=None, toolbox=None, seconds=None):
    config = Path.home() / '.config/elo-terminal'
    if not all((config / name).is_file() for name in ('server.url', 'terminal.token')):
        raise ValueError('Provisione primeiro este PC com install-terminal.py')
    root = Path(__file__).resolve().parent.parent
    if binary is None:
        if (root / 'package/elo-client/src').is_dir():
            toolbox = toolbox or settings()['toolbox']
            if toolbox is None and (root / 'build/client-ambient-toolbox').is_dir():
                toolbox = 'elo-os'
            build = root / ('build/client-ambient-toolbox' if toolbox else 'build/client-ambient')
            prefix = ['/usr/bin/toolbox', 'run', '--container', toolbox] if toolbox else []
            subprocess.run(prefix + ['cmake', '-S', str(root / 'package/elo-client/src'),
                           '-B', str(build), '-G', 'Ninja', '-DELO_ENABLE_MULTIMEDIA=ON',
                           '-DCMAKE_BUILD_TYPE=Release'], check=True)
            subprocess.run(prefix + ['cmake', '--build', str(build), '--target', 'elo-client', '--parallel', '4'], check=True)
            binary = build / 'elo-client'
        elif (library() / 'elo-client').is_file():
            binary = library() / 'elo-client'
            toolbox = toolbox or settings()['toolbox']
        else:
            raise ValueError('Execute install na pasta do projeto ou informe --binary')
    binary = binary.resolve()
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise ValueError('Binário ELO ausente ou sem permissão de execução')
    library().mkdir(parents=True, exist_ok=True)
    # Stop before replacing the binary, including when it is currently presenting.
    systemctl('stop', 'elo-ambient.service', check=False)
    for source, target in ((binary, library() / 'elo-client'),
                           (Path(__file__), library() / 'elo-ambient.py')):
        if source.resolve() != target.resolve():
            shutil.copy2(source, target)
    value = settings()
    value['toolbox'] = toolbox
    if seconds is not None:
        value['idle_seconds'] = seconds
    write_unit(value)
    # A normal application window provides the same controls without a terminal.
    command = [str(library() / 'elo-client'), '--settings', '--content-dir',
               str(Path.home() / '.local/share/elo-client/content')]
    if toolbox:
        command = ['/usr/bin/toolbox', 'run', '--container', toolbox] + command
    applications = Path.home() / '.local/share/applications'
    applications.mkdir(parents=True, exist_ok=True)
    (applications / 'elo-ambient-settings.desktop').write_text('\n'.join([
        '[Desktop Entry]', 'Type=Application', 'Name=Configurações ELO',
        'Comment=Proteção de tela e tempo de inatividade',
        'Exec=' + ' '.join(map(unit_argument, command)),
        'Icon=elo-os-client', 'Terminal=false', 'Categories=Settings;', '']))
    enable()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', default='status', choices=['install', 'run', 'enable', 'disable', 'status'])
    parser.add_argument('--idle-seconds', type=int)
    parser.add_argument('--binary', type=Path)
    parser.add_argument('--toolbox')
    args = parser.parse_args(argv)
    if args.idle_seconds is not None and not 1 <= args.idle_seconds <= 86400:
        parser.error('O tempo deve ser de 1 a 86400 segundos')
    try:
        if args.action == 'run':
            binary = args.binary or library() / 'elo-client'
            if not binary.is_file():
                raise ValueError('Binário ELO ausente')
            Ambient(args.idle_seconds or settings()['idle_seconds'], binary.resolve()).run()
            return
        if args.action == 'install':
            install(args.binary, args.toolbox, args.idle_seconds)
        elif args.action == 'enable':
            enable(args.idle_seconds)
        elif args.action == 'disable':
            systemctl('disable', '--now', 'elo-ambient.service')
        print(json.dumps(status(), ensure_ascii=False))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Não foi possível configurar o ELO: {error}\n')


if __name__ == '__main__':
    main()
