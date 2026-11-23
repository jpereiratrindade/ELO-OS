# SPDX-License-Identifier: GPL-3.0-only
"""Prepare a bounded terminal snapshot without changing editorial publications."""
import hashlib
from pathlib import Path
import subprocess
import tempfile

from elo_content import encoded
from elo_import import snapshot, records, project


def prepare_delivery(bundle, destination, expected_hash):
    manifest, files = snapshot(bundle)
    if manifest['content_hash'] != expected_hash:
        raise ValueError('A publicação mudou. Envie novamente para usar a versão atual.')
    atoms = records(files, 'atoms') or records(files, 'objects')
    variants = records(files, 'variants')
    selected = manifest.get('atom_ids') or list(atoms)
    if not variants:
        # Older Studio versions export atoms without runtime scenes.
        for atom_id in selected:
            atom = atoms[atom_id]
            text = '\n\n'.join(f['statement'] for f in atom.get('canonical_facts', []) if f.get('statement')) or atom.get('summary')
            if not text:
                raise ValueError(f'A cena “{atom.get("title", atom_id)}” precisa de texto antes do envio.')
            key = 'var_' + atom_id + '_ambient'
            variants[key] = {'variant_id': key, 'content_id': atom_id, 'role': 'ambient',
                             'interaction': 'none', 'presentation': {'title': atom['title'], 'text': text, 'media': []}}
    ids = [key for atom_id in selected for key, v in variants.items()
           if v.get('content_id') == atom_id and v.get('role', 'ambient') == 'ambient']
    if not 1 <= len(ids) <= 32:
        raise ValueError('Selecione de 1 a 32 cenas de apresentação para enviar.')
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.delivery-', dir=destination) as staging:
        root = Path(staging)
        for name, raw in files.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        # Keep explicit scene images authoritative; otherwise inherit atom images.
        for index, key in enumerate(ids):
            variant = variants[key]
            atom = atoms[variant['content_id']]
            media = variant['presentation'].get('media', [])
            images = [r for r in media if Path(r).suffix.lower() in ('.png', '.jpg', '.jpeg')]
            if not images and not any(Path(r).suffix.lower() in ('.mp4', '.webm') for r in media):
                images = atom.get('modalities', {}).get('image', [])
            if len(images) > 1:
                raise ValueError('Escolha uma imagem por cena antes de enviar.')
            if images:
                reference = images[0]
                name = reference if reference.startswith('assets/') else 'assets/' + reference
                if name not in files:
                    raise ValueError('Imagem de cena não encontrada na publicação.')
                # A compact transport image avoids Pi Wi-Fi transfer deadlines.
                target = f'assets/terminal/scene-{index}.jpg'
                (root / target).parent.mkdir(parents=True, exist_ok=True)
                try:
                    subprocess.run(['magick', '-limit', 'memory', '64MiB', '-limit', 'map', '128MiB',
                                    str(root / name), '-auto-orient', '-resize', '1100x1100>', '-background', 'white',
                                    '-alpha', 'remove', '-strip', '-quality', '65', str(root / target)],
                                   check=True, timeout=20, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
                except (OSError, subprocess.SubprocessError) as error:
                    raise ValueError('Não foi possível preparar a imagem para o Raspberry Pi. Verifique a imagem e a instalação do ImageMagick.') from error
                variant['presentation']['media'] = [r for r in media if r not in images] + [target]
        for path in (root / 'catalog/variants').glob('*.json'):
            path.unlink()
        (root / 'catalog/variants').mkdir(parents=True, exist_ok=True)
        (root / 'catalog/variants/variants.json').write_bytes(encoded(list(variants.values())))
        digest = hashlib.sha256()
        for path in sorted([p for folder in ('catalog', 'assets') for p in (root / folder).rglob('*') if p.is_file()],
                           key=lambda p: p.relative_to(root).as_posix()):
            digest.update(path.relative_to(root).as_posix().encode()); digest.update(path.read_bytes())
        manifest = dict(manifest, content_hash='sha256:' + digest.hexdigest(), parent_bundle=expected_hash)
        (root / 'manifest.json').write_bytes(encoded(manifest))
        payload, _ = project(root, ids)  # Exact runtime validation before activation.
        final = destination / hashlib.sha256(payload).hexdigest()
        if not final.exists():
            root.rename(final)
        return final, ids, manifest
