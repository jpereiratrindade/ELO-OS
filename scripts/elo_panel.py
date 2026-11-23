#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Local distribution administration; existing ELO Studio stays the editor."""
import http.client
import hashlib
import hmac
from http.cookies import SimpleCookie
from pathlib import Path
import threading
from urllib.parse import urlsplit, unquote

from elo_content import decode, encoded, sync_dir
from elo_import import snapshot, records, project, project_snapshot
from elo_receipts import Receipts
from elo_terminals import Terminals
import os
import tempfile


class Panel:
    def __init__(self, bundle, variants, token, selection_file, web_root, studio_port=8080):
        self.bundle = bundle
        self.defaults = variants
        self.token = token
        self.selection_file = Path(selection_file)
        self.web_root = Path(web_root)
        self.studio_port = studio_port
        self.lock = threading.RLock()
        self.receipts = Receipts(self.selection_file.parent / "receipt.json")
        self.terminals = Terminals(self.selection_file.parent / "terminals.json", self.receipts)

    def variants(self):
        with self.lock:
            if not self.selection_file.exists():
                return self.defaults
            return decode(self.selection_file.read_bytes())['variants']

    def exposure_seconds(self):
        with self.lock:
            if not self.selection_file.exists(): return 0
            return decode(self.selection_file.read_bytes()).get('exposure_seconds', 0)

    def presentation_bundle(self):
        selection = decode(self.selection_file.read_bytes()) if self.selection_file.exists() else {}
        runtime = selection.get('runtime_bundle')
        if runtime and (not isinstance(runtime, str) or len(runtime) != 64 or any(c not in '0123456789abcdef' for c in runtime)):
            raise ValueError('Invalid delivery snapshot')
        return self.selection_file.parent / 'deliveries' / runtime if runtime else self.bundle

    def envelope(self):
        from elo_server import envelope
        with self.lock:
            return envelope(self.presentation_bundle(), self.variants(), self.exposure_seconds())

    def status(self):
        manifest, files = snapshot(self.presentation_bundle())
        variants = records(files, 'variants')
        atoms = records(files, 'atoms') or records(files, 'objects')
        selected = manifest.get('atom_ids', [])
        choices = []
        for key, value in variants.items():
            presentation = value.get('presentation', {})
            image_info = None
            media_info = None
            try:
                projected, _ = project_snapshot(manifest, files, [key])
                projected_page = decode(projected)['pages'][0]
                image = projected_page.get('image')
                if projected_page.get('media'):
                    media_info = {k: projected_page['media'][k] for k in ('kind', 'mime')}
                if image:
                    image_info = {'alt': image['alt'], 'mime': image['mime']}
                supported = True
            except (ValueError, TypeError, KeyError):
                supported = False
            choices.append({'id': key, 'title': presentation.get('title', key),
                            'text': presentation.get('text', ''), 'supported': supported, 'image': image_info, 'media': media_info, 'interaction': value.get('interaction', 'none')})
        return {'manifest': manifest, 'variants': choices, 'selected': self.variants(),
                'terminals': self.terminal_status(), 'exposure_seconds': self.exposure_seconds(), 'studio_available': self.studio_available(), 'delivery': self.delivery()}

    def delivery(self):
        try:
            payload = decode(self.envelope())['presentation'].encode()
            expected = hashlib.sha256(payload).hexdigest()
        except (ValueError, OSError, KeyError):
            expected = None
        return self.receipts.status(expected)

    def terminal_status(self):
        try:
            expected = decode(self.envelope())['sha256']
        except (ValueError, OSError, KeyError): expected = None
        return self.terminals.status(expected)

    def studio_available(self):
        try:
            connection = http.client.HTTPConnection('127.0.0.1', self.studio_port, timeout=2)
            connection.request('GET', '/api/status', headers={'Authorization': 'Bearer ' + self.token.decode()})
            response = connection.getresponse()
            response.read(1024 * 1024)
            return response.status == 200
        except (OSError, http.client.HTTPException):
            return False
        finally:
            connection.close()

    def select(self, value):
        from elo_server import envelope
        with self.lock:
            if not isinstance(value, dict) or set(value) not in ({'variants', 'expected_hash'}, {'variants', 'expected_hash', 'exposure_seconds'}):
                raise ValueError('Seleção inválida')
            seconds = value.get('exposure_seconds', 0)
            if type(seconds) is not int or (seconds != 0 and not 5 <= seconds <= 3600):
                raise ValueError('Tempo deve ser entre 5 e 3600 segundos')
            variants = value['variants']
            if not isinstance(variants, list) or any(not isinstance(x, str) for x in variants):
                raise ValueError('Lista de variantes inválida')
            result = decode(envelope(self.presentation_bundle(), variants, seconds))
            if result['source']['content_hash'] != value['expected_hash']:
                raise ValueError('Publicação mudou; atualize a página antes de confirmar')
            self.selection_file.parent.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(prefix='.selection-', dir=self.selection_file.parent)
            os.close(fd)
            try:
                with open(name, 'wb') as stream:
                    selection = decode(self.selection_file.read_bytes()) if self.selection_file.exists() else {}
                    selection.update(variants=variants, exposure_seconds=seconds)
                    stream.write(encoded(selection))
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(name, self.selection_file)
                sync_dir(self.selection_file.parent)
            finally:
                Path(name).unlink(missing_ok=True)
            return result['source']

    def send(self, value):
        from elo_delivery import prepare_delivery
        if not isinstance(value, dict) or set(value) != {'expected_hash'}:
            raise ValueError('Envio inválido')
        with self.lock:
            seconds = self.exposure_seconds() or 10
            bundle, ids, _ = prepare_delivery(self.bundle, self.selection_file.parent / 'deliveries', value['expected_hash'])
            if snapshot(self.bundle)[0]['content_hash'] != value['expected_hash']:
                raise ValueError('A publicação mudou durante o envio. Tente novamente.')
            selection = {'variants': ids, 'exposure_seconds': seconds, 'runtime_bundle': bundle.name,
                         'source_hash': value['expected_hash']}
            fd, name = tempfile.mkstemp(prefix='.selection-', dir=self.selection_file.parent)
            try:
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(encoded(selection)); stream.flush(); os.fsync(stream.fileno())
                os.replace(name, self.selection_file)
                sync_dir(self.selection_file.parent)
            finally:
                Path(name).unlink(missing_ok=True)
            return {'success': True, 'pages': len(ids), 'sha256': decode(self.envelope())['sha256'],
                    'message': 'Envio preparado. Aguardando o Raspberry Pi receber e apresentar.'}

    def media_cookie(self):
        return hashlib.sha256(b'ELO_MEDIA_SESSION\0' + self.token).hexdigest()

    def media_authorized(self, value):
        cookie = SimpleCookie()
        try:
            cookie.load(value or '')
            return 'elo_media' in cookie and hmac.compare_digest(cookie['elo_media'].value, self.media_cookie())
        except (ValueError, TypeError):
            return False

    def proxy(self, method, path, body, content_type):
        # Fixed loopback upstream. Never accept an upstream host from a request.
        parsed = urlsplit(path)
        if parsed.scheme or parsed.netloc or not parsed.path.startswith(('/api/', '/assets/')) or '\r' in path or '\n' in path:
            raise ValueError('Rota editorial inválida')
        if any(part == '..' for part in unquote(parsed.path).split('/')) or '\\' in unquote(parsed.path):
            raise ValueError('Caminho inválido')
        connection = http.client.HTTPConnection('127.0.0.1', self.studio_port, timeout=15)
        try:
            connection.request(method, path, body=body, headers={
                'Authorization': 'Bearer ' + self.token.decode(), 'Content-Type': content_type})
            response = connection.getresponse()
            data = response.read(32 * 1024 * 1024 + 1)
            if len(data) > 32 * 1024 * 1024:
                raise ValueError('Resposta editorial excedeu limite')
            mime = response.getheader('Content-Type', 'application/json')
            if response.status == 400 and mime.startswith('application/json'):
                value = decode(data)
                if isinstance(value, dict) and 'increment the semantic version' in value.get('error', ''):
                    value['error'] = 'Esta versão já foi publicada com conteúdo diferente. Edite a aplicação, aumente a versão (por exemplo, 0.1.0 para 0.1.1), salve e ative novamente.'
                    value['code'] = 'version_conflict'
                    data = encoded(value)
            return response.status, mime, data
        finally:
            connection.close()
