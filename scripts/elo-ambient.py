#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
"""GNOME/Wayland ambient launcher. Never inhibits or changes screen locking."""
import argparse
import os
from pathlib import Path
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


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--idle-seconds', type=int, default=300)
    parser.add_argument('--binary', type=Path, required=True)
    args = parser.parse_args()
    if args.idle_seconds < 1 or not args.binary.is_file():
        parser.error('Use um binário existente e espera positiva')
    Ambient(args.idle_seconds, args.binary.resolve()).run()
