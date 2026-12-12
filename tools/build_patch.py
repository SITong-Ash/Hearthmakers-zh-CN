# -*- coding: utf-8 -*-
"""Build the Simplified-Chinese (zh-CN) language patch for Hearthmakers 0.1.10.

The patch never touches Hearthmakers.exe or app.asar. The game ships its web
bundle as a content-addressed blob inside the launcher data directory:

    %APPDATA%\\Hearthmakers\\game\\installed.json      manifest (path -> sha256,size)
    %APPDATA%\\Hearthmakers\\game\\files\\<sha256>      file contents

This script reads the *user's own* copy of `assets/index-CY7Tnx7_.js`, injects the
zh-CN string table from data/zh-CN.json at the recorded source offsets, writes the
result to installer/patch/index-CY7Tnx7_.js plus a patched installed.json, and
verifies the output.

Usage:
    python tools/build_patch.py                # build into installer/patch/
    python tools/build_patch.py --out DIR      # custom output directory
    python tools/build_patch.py --check        # verify current game is supported

Requires only Python 3.8+. No third-party packages.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'data')
DEFAULT_OUT = os.path.join(ROOT, 'installer', 'patch')

BUNDLE_REL = 'assets/index-CY7Tnx7_.js'
# sha256 of the official, unmodified bundle for game build a40fe9ab (v0.1.10)
EXPECTED_SOURCE_SHA256 = 'a7e961a42fa029b4b617535e2484e807e1563fa5a6cd01ec1c05da3abd095a67'

# The english/portuguese language table ends with this exact statement; we append
# a third language and keep the original two intact.
ANCHOR_YM = ',YM={en:{name:`English`,strings:qM},"pt-BR":{name:`Português (Brasil)`,strings:JM}};'
ANCHOR_DEFAULT_LOCALE = 'aj={locale:`en`,masterVolume:.8'
NEW_DEFAULT_LOCALE = 'aj={locale:/^zh/i.test(navigator.language||``)?`zh-CN`:`en`,masterVolume:.8'

MERGE_FN = (
    'function(a,b){let o={};for(let k in a)o[k]=a[k];'
    'for(let k in b){let x=a[k],y=b[k];'
    'o[k]=(x!==null&&y!==null&&typeof x==="object"&&typeof y==="object"'
    '&&!Array.isArray(x)&&!Array.isArray(y))?HMMerge(x,y):y}'
    'return o}'
)


def game_dir():
    appdata = os.environ.get('APPDATA')
    if not appdata:
        sys.exit('APPDATA is not set; pass --game DIR')
    return os.path.join(appdata, 'Hearthmakers', 'game')


def read_manifest(gdir):
    path = os.path.join(gdir, 'installed.json')
    if not os.path.exists(path):
        sys.exit('not found: %s\nStart the game once so the launcher downloads it.' % path)
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def read_bundle(gdir, manifest):
    entry = manifest.get('files', {}).get(BUNDLE_REL)
    if not entry:
        sys.exit('manifest has no %s - unsupported game build' % BUNDLE_REL)
    blob = os.path.join(gdir, 'files', entry['hash'])
    if not os.path.exists(blob):
        sys.exit('missing blob %s; start the game once to re-download it' % blob)
    raw = open(blob, 'rb').read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != EXPECTED_SOURCE_SHA256:
        sys.exit(
            'unsupported game build\n'
            '  expected bundle sha256: %s\n'
            '  your bundle sha256:     %s\n'
            'This patch is for Hearthmakers 0.1.10 (commit a40fe9ab). '
            'If the game updated, the text offsets changed and the patch must be '
            'regenerated for the new build.' % (EXPECTED_SOURCE_SHA256, sha)
        )
    return raw.decode('utf-8'), entry


def esc(text):
    """Escape a fragment that goes inside a JS template literal."""
    out = []
    for ch in text:
        if ch == '\\':
            out.append('\\\\')
        elif ch == '`':
            out.append('\\`')
        elif ch == '\n':
            out.append('\\n')
        elif ch == '\r':
            out.append('\\r')
        elif ch == '\t':
            out.append('\\t')
        else:
            out.append(ch)
    return ''.join(out).replace('${', '\\${')


def js_string(text):
    return json.dumps(text, ensure_ascii=False)


def js_single_quoted(text):
    """Write a fragment as the inside of a single-quoted JS string."""
    out = []
    for ch in text:
        if ch == '\\':
            out.append('\\\\')
        elif ch == "'":
            out.append("\\'")
        elif ch == '\n':
            out.append('\\n')
        elif ch == '\r':
            out.append('\\r')
        elif ch == '\t':
            out.append('\\t')
        else:
            out.append(ch)
    return ''.join(out)


def literal_style(src, leaf):
    """Which quotes the original literal at this leaf is written with.

    The spans in leaves.json cover only the *text* of a literal, so the patch has
    to put the translation back inside the same quotes: the bundle stores its
    text in template literals, and writing a JSON string there would show the
    quotes on screen.
    """
    a, b = leaf['a'], leaf['b']
    before = src[a - 1] if a > 0 else ''
    after = src[b] if b < len(src) else ''
    for style, quote in (('template', '`'), ('double', '"'), ('single', "'")):
        if before == quote and after == quote:
            return style
    return None


def load_leaves():
    with open(os.path.join(DATA, 'leaves.json'), encoding='utf-8') as f:
        return json.load(f)


def load_translations():
    with open(os.path.join(DATA, 'zh-CN.json'), encoding='utf-8') as f:
        return json.load(f)


def build_replacements(src, leaves, zh):
    """Return sorted (start, end, new_text) edits; raises on shape mismatch."""
    edits = []
    seen = set()
    for leaf in leaves:
        path = leaf['path']
        if path not in zh:
            continue
        value = zh[path]
        if leaf['kind'] == 'str':
            if not isinstance(value, str):
                raise SystemExit('%s must be a string' % path)
            style = literal_style(src, leaf)
            if style == 'template':
                edits.append((leaf['a'], leaf['b'], esc(value)))
            elif style == 'double':
                edits.append((leaf['a'], leaf['b'], js_string(value)[1:-1]))
            elif style == 'single':
                edits.append((leaf['a'], leaf['b'], js_single_quoted(value)))
            else:
                raise SystemExit('%s: cannot tell how its literal is quoted' % path)
        else:
            parts = leaf['parts']
            if not isinstance(value, list) or len(value) != len(parts):
                raise SystemExit('%s needs %d parts, got %r' % (path, len(parts), value))
            for span, text in zip(parts, value):
                if not text:
                    continue
                if '${' in text or '`' in text:
                    raise SystemExit('%s: fragments must not contain ${ or `' % path)
                edits.append((span['a'], span['b'], esc(text)))
        seen.add(path)
    unknown = set(zh) - seen
    if unknown:
        raise SystemExit('translations for unknown paths: %s' % sorted(unknown)[:5])
    edits.sort(key=lambda e: e[0])
    for (a1, b1, _), (a2, b2, _) in zip(edits, edits[1:]):
        if a2 < b1:
            raise SystemExit('overlapping edits at %d' % a2)
    return edits


def apply_edits(src, edits):
    out = []
    pos = 0
    for start, end, text in edits:
        out.append(src[pos:start])
        out.append(text)
        pos = end
    out.append(src[pos:])
    return ''.join(out)


def render_zh_object(zh, leaves):
    r"""Nest the flat path -> text map back into {section:{key:...}} literal.

    Only the plain strings go in: a path written as a function of its parts
    (`/hud/cleanViewBackKey` is `e=>\`Leave clean view (${e})\``) is already
    translated in place, and putting an array there would break the lookup that
    calls it. The merge keeps the function from the base table instead.
    """
    order = [leaf['path'] for leaf in leaves if leaf['kind'] == 'str']
    plain = {leaf['path'] for leaf in leaves if leaf['kind'] == 'str'}
    index = {p: i for i, p in enumerate(order)}
    root = {}
    for path in sorted((p for p in zh if p in plain), key=lambda p: index.get(p, 0)):
        node = root
        parts = path.strip('/').split('/')
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        value = zh[path]
        node[parts[-1]] = js_string(value)

    import re
    ident = re.compile(r'^[A-Za-z_$][A-Za-z0-9_$]*$')

    def render(node):
        items = []
        for key, value in node.items():
            k = key if ident.match(key) else js_string(key)
            if isinstance(value, dict):
                items.append('%s:%s' % (k, render(value)))
            else:
                items.append('%s:%s' % (k, value))
        return '{' + ','.join(items) + '}'

    return render(root)


def build(gdir, outdir):
    manifest = read_manifest(gdir)
    src, entry = read_bundle(gdir, manifest)
    leaves = load_leaves()
    zh = load_translations()

    if src.count(ANCHOR_YM) != 1:
        sys.exit('language-table anchor not unique (%d) - unsupported build' % src.count(ANCHOR_YM))

    # 1) swap translated literals in place
    patched = apply_edits(src, build_replacements(src, leaves, zh))
    if patched.count(ANCHOR_YM) != 1 or patched.count(ANCHOR_DEFAULT_LOCALE) != 1:
        sys.exit('anchors broken after literal edits; aborting')

    # 2) register the zh-CN table next to en / pt-BR
    zhobj = render_zh_object(zh, leaves)
    new_table = (
        ',HMZH=%s,HMMerge=%s,HMZHV=HMMerge(qM,HMZH),'
        'YM={en:{name:`English`,strings:qM},"pt-BR":{name:`Português (Brasil)`,strings:JM},'
        '"zh-CN":{name:`简体中文`,strings:HMZHV}};' % (zhobj, MERGE_FN)
    )
    patched = patched.replace(ANCHOR_YM, new_table, 1)

    # 3) default to zh-CN on Chinese systems (a fresh install has no stored locale)
    patched = patched.replace(ANCHOR_DEFAULT_LOCALE, NEW_DEFAULT_LOCALE, 1)

    os.makedirs(outdir, exist_ok=True)
    out_js = os.path.join(outdir, 'index-CY7Tnx7_.js')
    with open(out_js, 'w', encoding='utf-8', newline='') as f:
        f.write(patched)

    raw = open(out_js, 'rb').read()
    new_hash = hashlib.sha256(raw).hexdigest()

    patched_manifest = json.loads(json.dumps(manifest))
    new_entry = dict(entry)
    new_entry['hash'] = new_hash
    new_entry['size'] = len(raw)
    patched_manifest['files'][BUNDLE_REL] = new_entry
    out_manifest = os.path.join(outdir, 'installed.json')
    with open(out_manifest, 'w', encoding='utf-8', newline='') as f:
        json.dump(patched_manifest, f, ensure_ascii=False, separators=(',', ':'))

    return {
        'translated': len(zh),
        'leaves': len(leaves),
        'old_hash': entry['hash'],
        'old_size': entry['size'],
        'new_hash': new_hash,
        'new_size': len(raw),
        'out_js': out_js,
        'out_manifest': out_manifest,
    }


def verify(result, leaves, zh):
    """Cheap structural checks on the produced bundle."""
    src = open(result['out_js'], encoding='utf-8', newline='').read()
    problems = []
    if src.count('"zh-CN"') < 1 or src.count('简体中文') != 1:
        problems.append('zh-CN table missing')
    if src.count(ANCHOR_YM) != 0:
        problems.append('old language table still present')
    if 'HMZHV=HMMerge(qM,HMZH)' not in src:
        problems.append('merge call missing')
    for leaf in leaves[:50]:
        value = zh.get(leaf['path'])
        if isinstance(value, str) and value and value not in src:
            problems.append('missing text for %s' % leaf['path'])
    if src.count('{\\${') > src.count('${'):
        problems.append('escaped placeholder mismatch')
    return problems


def main():
    ap = argparse.ArgumentParser(description='Build the zh-CN patch for Hearthmakers 0.1.10')
    ap.add_argument('--game', help='game data dir (default: %%APPDATA%%\\Hearthmakers\\game)')
    ap.add_argument('--out', default=DEFAULT_OUT, help='output dir (default: installer/patch)')
    ap.add_argument('--check', action='store_true', help='only check the installed game build')
    args = ap.parse_args()

    gdir = args.game or game_dir()
    manifest = read_manifest(gdir)
    if args.check:
        _src, entry = read_bundle(gdir, manifest)
        print('game build supported: %s (%d bytes)' % (entry['hash'], entry['size']))
        return

    result = build(gdir, args.out)
    problems = verify(result, load_leaves(), load_translations())
    print('translated      : %d / %d' % (result['translated'], result['leaves']))
    print('original bundle : %s (%d bytes)' % (result['old_hash'], result['old_size']))
    print('patched bundle  : %s (%d bytes)' % (result['new_hash'], result['new_size']))
    print('wrote           : %s' % result['out_js'])
    print('wrote           : %s' % result['out_manifest'])
    print('self-check      : %s' % ('OK' if not problems else 'FAILED'))
    for p in problems:
        print('  - ' + p)
    if problems:
        sys.exit(5)
    print('\nNext: run installer/install.bat (Windows) to apply it to your game.')


if __name__ == '__main__':
    main()
