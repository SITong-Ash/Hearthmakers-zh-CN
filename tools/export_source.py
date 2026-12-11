# -*- coding: utf-8 -*-
"""Export the original English UI strings from YOUR OWN copy of the game.

Nothing copyrighted ships in this repository: the English text lives inside the
game files you already have. This script reads the game bundle, cuts the strings
out at the recorded offsets, and writes a translator-friendly table:

    work/source-en.tsv        <path>\t<english>            (one line per entry)
    work/source-en/<section>.json   chunked JSON per top-level section

Usage:
    python tools/export_source.py
    python tools/export_source.py --game "C:\\path\\to\\game" --out work
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BUNDLE_REL = 'assets/index-CY7Tnx7_.js'
EXPECTED_SOURCE_SHA256 = 'a7e961a42fa029b4b617535e2484e807e1563fa5a6cd01ec1c05da3abd095a67'


def game_dir():
    appdata = os.environ.get('APPDATA')
    if not appdata:
        sys.exit('APPDATA is not set; pass --game DIR')
    return os.path.join(appdata, 'Hearthmakers', 'game')


def load_bundle(gdir):
    manifest_path = os.path.join(gdir, 'installed.json')
    if not os.path.exists(manifest_path):
        sys.exit('not found: %s' % manifest_path)
    with open(manifest_path, encoding='utf-8') as f:
        manifest = json.load(f)
    entry = manifest.get('files', {}).get(BUNDLE_REL)
    if not entry:
        sys.exit('manifest has no %s' % BUNDLE_REL)
    blob = os.path.join(gdir, 'files', entry['hash'])
    raw = open(blob, 'rb').read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != EXPECTED_SOURCE_SHA256:
        sys.exit('unsupported game build: bundle sha256 %s' % sha)
    return raw.decode('utf-8')


def unescape(text):
    out = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == '\\' and i + 1 < len(text):
            nxt = text[i + 1]
            mapping = {'n': '\n', 'r': '\r', 't': '\t', '0': '\0'}
            if nxt in mapping:
                out.append(mapping[nxt])
                i += 2
                continue
            if nxt == 'u' and i + 5 < len(text):
                try:
                    out.append(chr(int(text[i + 2:i + 6], 16)))
                    i += 6
                    continue
                except ValueError:
                    pass
            if nxt == 'x' and i + 3 < len(text):
                try:
                    out.append(chr(int(text[i + 2:i + 4], 16)))
                    i += 4
                    continue
                except ValueError:
                    pass
            out.append(nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return ''.join(out)


def main():
    ap = argparse.ArgumentParser(description='Export English UI strings for translation')
    ap.add_argument('--game', help='game data dir (default: %%APPDATA%%\\Hearthmakers\\game)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'work'), help='output dir')
    ap.add_argument('--limit', type=int, default=120, help='entries per section chunk')
    args = ap.parse_args()

    gdir = args.game or game_dir()
    src = load_bundle(gdir)
    with open(os.path.join(ROOT, 'data', 'leaves.json'), encoding='utf-8') as f:
        leaves = json.load(f)

    os.makedirs(args.out, exist_ok=True)
    tsv = open(os.path.join(args.out, 'source-en.tsv'), 'w', encoding='utf-8', newline='')
    tsv.write('path\tenglish\n')

    sections = {}
    for leaf in leaves:
        if leaf['kind'] == 'str':
            en = unescape(src[leaf['a']:leaf['b']])
        else:
            en = [unescape(src[p['a']:p['b']]) for p in leaf['parts']]
        sections.setdefault(leaf['path'].split('/')[1], []).append(
            {'path': leaf['path'], 'kind': leaf['kind'], 'en': en}
        )
        shown = en if isinstance(en, str) else ' || '.join(en)
        tsv.write('%s\t%s\n' % (leaf['path'], shown.replace('\n', '\\n')))
    tsv.close()

    sdir = os.path.join(args.out, 'source-en')
    os.makedirs(sdir, exist_ok=True)
    for section, items in sections.items():
        for i in range(0, len(items), args.limit):
            chunk = items[i:i + args.limit]
            name = '%s_%02d.json' % (section, i // args.limit + 1)
            with open(os.path.join(sdir, name), 'w', encoding='utf-8', newline='') as f:
                json.dump({'file': name, 'section': section, 'count': len(chunk), 'items': chunk},
                          f, ensure_ascii=False, indent=1)

    print('entries  : %d' % len(leaves))
    print('sections : %d' % len(sections))
    print('wrote    : %s' % os.path.join(args.out, 'source-en.tsv'))
    print('wrote    : %s' % sdir)


if __name__ == '__main__':
    main()
