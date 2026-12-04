#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-only
import importlib.util
from pathlib import Path
import unittest
import tempfile
from unittest.mock import MagicMock, patch

spec = importlib.util.spec_from_file_location('ambient', Path(__file__).resolve().parents[2] / 'scripts/elo-ambient.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class AmbientTest(unittest.TestCase):
    def test_settings_preserve_toolbox_when_time_changes(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(Path, 'home', return_value=Path(temporary)), patch.object(module, 'systemctl'):
            module.library().mkdir(parents=True)
            (module.library() / 'elo-client').touch()
            module.write_unit({'idle_seconds': 300, 'toolbox': 'elo-os'})
            module.enable(120)
            self.assertEqual(module.settings(), {'idle_seconds': 120, 'toolbox': 'elo-os'})
            unit = (Path(temporary) / '.config/systemd/user/elo-ambient.service').read_text()
            self.assertIn('"--container" "elo-os"', unit)
            self.assertIn('"run"', unit)
            self.assertIn('"--idle-seconds" "120"', unit)

    def test_enable_requires_installation(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(Path, 'home', return_value=Path(temporary)), patch.object(module, 'systemctl') as command:
            with self.assertRaises(ValueError):
                module.enable(120)
            command.assert_not_called()

    def test_cli_rejects_invalid_interval_before_modifying_service(self):
        with patch.object(module, 'systemctl') as command:
            with self.assertRaises(SystemExit):
                module.main(['enable', '--idle-seconds', '0'])
            command.assert_not_called()

    def controller(self, idle=301000, locked=False):
        controller = module.Ambient.__new__(module.Ambient)
        controller.threshold = 300000
        controller.binary = Path('/client')
        controller.used = False
        controller.child = None
        controller.idle = MagicMock()
        controller.idle.call_sync.return_value.unpack.return_value = (idle,)
        controller.lock = MagicMock()
        controller.lock.call_sync.return_value.unpack.return_value = (locked,)
        return controller

    def test_launch_once_per_idle_period(self):
        controller = self.controller()
        with patch.object(module.subprocess, 'run') as status, patch.object(module.subprocess, 'Popen') as launch, patch.object(Path, 'read_text', return_value='https://server/v1/presentation'):
            status.return_value.returncode = 3
            controller.tick()
            controller.tick()
            launch.assert_called_once()
            self.assertIn('--ambient', launch.call_args.args[0])
            self.assertEqual(launch.call_args.kwargs['env']['ELO_DESKTOP_CONTROLS'], '0')

    def test_user_activity_stops_child_and_rearms(self):
        controller = self.controller(idle=0)
        controller.used = True
        child = controller.child = MagicMock()
        child.poll.return_value = None
        controller.tick()
        child.terminate.assert_called_once()
        self.assertIsNone(controller.child)
        self.assertFalse(controller.used)

    def test_locked_desktop_never_launches(self):
        controller = self.controller(locked=True)
        with patch.object(module.subprocess, 'Popen') as launch:
            controller.tick()
            launch.assert_not_called()

    def test_lock_signal_stops_immediately(self):
        controller = self.controller()
        child = controller.child = MagicMock()
        child.poll.return_value = None
        params = MagicMock()
        params.unpack.return_value = (True,)
        controller.lock_changed(None, None, 'ActiveChanged', params)
        child.terminate.assert_called_once()

    def test_manual_terminal_prevents_duplicate(self):
        controller = self.controller()
        with patch.object(module.subprocess, 'run') as status, patch.object(module.subprocess, 'Popen') as launch:
            status.return_value.returncode = 0
            controller.tick()
            launch.assert_not_called()


if __name__ == '__main__':
    unittest.main()
