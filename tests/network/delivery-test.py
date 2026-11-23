#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import hashlib
import http.client
import threading
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from elo_panel import Panel
from elo_server import server
from elo_content import encoded, decode
from elo_delivery import prepare_delivery


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle = self.root / 'bundle'
        (self.bundle / 'assets').mkdir(parents=True)
        subprocess.run(['magick', '-size', '1200x700', 'xc:green', str(self.bundle / 'assets/test.png')], check=True)
        (self.bundle / 'catalog/atoms').mkdir(parents=True)
        (self.bundle / 'catalog/atoms/a.json').write_bytes(encoded({'content_id': 'a', 'title': 'Cena editada',
            'canonical_facts': [{'statement': 'Texto novo salvo pelo editor.'}], 'modalities': {'image': ['assets/test.png']}}))
        self.seal()
        self.panel = Panel(self.bundle, ['obsolete'], b'x'*43, self.root / 'state/selection.json', self.root)

    def seal(self):
        digest = hashlib.sha256()
        for p in sorted(p for p in self.bundle.rglob('*') if p.is_file() and p.name != 'manifest.json'):
            digest.update(p.relative_to(self.bundle).as_posix().encode()); digest.update(p.read_bytes())
        self.hash = 'sha256:' + digest.hexdigest()
        (self.bundle / 'manifest.json').write_bytes(encoded({'schema_version': '0.2', 'bundle_id': 'app',
            'title': 'Aplicação', 'version': '0.1.1', 'content_hash': self.hash, 'atom_ids': ['a']}))

    def test_send_and_restart_keep_snapshot_when_editor_publishes_again(self):
        result = self.panel.send({'expected_hash': self.hash})
        self.assertEqual(result['pages'], 1)
        envelope = decode(self.panel.envelope())
        self.assertEqual(envelope['sha256'], result['sha256'])
        page = decode(envelope['presentation'].encode())['pages'][0]
        self.assertEqual(page['body'], 'Texto novo salvo pelo editor.')
        self.assertEqual(page['image']['mime'], 'image/jpeg')
        status = self.panel.status()
        self.assertEqual(status['variants'][0]['title'], 'Cena editada')
        self.panel.select({'variants': status['selected'], 'expected_hash': status['manifest']['content_hash'], 'exposure_seconds': 10})
        self.assertEqual(decode(self.panel.envelope())['sha256'], result['sha256'])
        self.assertEqual(decode((self.bundle / 'manifest.json').read_bytes())['content_hash'], self.hash)
        (self.bundle / 'catalog/atoms/a.json').write_bytes(encoded({'content_id': 'a', 'title': 'Outra edição'}))
        self.seal()
        reopened = Panel(self.bundle, [], b'x'*43, self.panel.selection_file, self.root)
        self.assertEqual(decode(reopened.envelope())['sha256'], result['sha256'])

    def test_failed_send_preserves_previous_delivery(self):
        self.panel.send({'expected_hash': self.hash})
        before = self.panel.selection_file.read_bytes()
        with self.assertRaises(ValueError): self.panel.send({'expected_hash': 'wrong'})
        self.assertEqual(before, self.panel.selection_file.read_bytes())
        (self.bundle / 'catalog/atoms/a.json').write_bytes(encoded({'content_id': 'a', 'title': 'Sem texto'}))
        self.seal()
        with self.assertRaises(ValueError): self.panel.send({'expected_hash': self.hash})
        self.assertEqual(before, self.panel.selection_file.read_bytes())

    def test_http_send_requires_admin_and_serves_authenticated_pi(self):
        service = server(self.bundle, [], b't'*43, panel=self.panel)
        threading.Thread(target=service.serve_forever, daemon=True).start()
        def request(path, method, token, value=None, capabilities=''):
            connection = http.client.HTTPConnection('127.0.0.1', service.server_port, timeout=5)
            connection.request(method, path, json.dumps(value) if value is not None else None,
                               {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
                                'X-ELO-Capabilities': capabilities})
            response = connection.getresponse(); status = response.status; body = response.read()
            connection.close()
            return status, body
        try:
            payload = {'expected_hash': self.hash}
            self.assertEqual(request('/manage/send', 'POST', 't'*43, payload)[0], 401)
            status, body = request('/manage/send', 'POST', 'x'*43, payload)
            self.assertEqual(status, 200)
            expected = json.loads(body)['sha256']
            status, body = request('/v1/presentation', 'GET', 't'*43, capabilities='image-v2,autoplay-v4')
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)['sha256'], expected)
        finally:
            service.shutdown(); service.server_close()

    def test_repeated_send_is_idempotent(self):
        a = self.panel.send({'expected_hash': self.hash})
        b = self.panel.send({'expected_hash': self.hash})
        self.assertEqual(a['sha256'], b['sha256'])
        self.assertEqual(len(list((self.root / 'state/deliveries').iterdir())), 1)


if __name__ == '__main__': unittest.main()
