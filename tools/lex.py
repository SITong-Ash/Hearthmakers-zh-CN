"""Tiny JS lexer: yields string-literal segments with source positions.

Handles ' " ` (with ${} interpolation => only the static text chunks are
yielded, the expressions are skipped) plus // and /* */ comments and
regex literals, so offsets stay aligned with the original file.
"""
import re

ID = re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*')
NUM = re.compile(r'(?:0[xX][0-9a-fA-F]+|0[bB][01]+|0[oO][0-7]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)n?')
REGEX_PREV = set('(,=:[!&|?{};+-*~^%<>')
ESC = {'n': '\n', 't': '\t', 'r': '\r', 'b': '\b', 'f': '\f', 'v': '\v', '0': '\0'}


def decode(raw):
    """Decode JS escapes of a string body (raw is the text between quotes)."""
    out = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch != '\\':
            out.append(ch)
            i += 1
            continue
        if i + 1 >= n:
            out.append('\\')
            break
        e = raw[i + 1]
        if e in ESC:
            out.append(ESC[e])
            i += 2
        elif e == 'x' and i + 3 < n:
            out.append(chr(int(raw[i + 2:i + 4], 16)))
            i += 4
        elif e == 'u':
            if i + 2 < n and raw[i + 2] == '{':
                j = raw.find('}', i + 3)
                out.append(chr(int(raw[i + 3:j], 16)))
                i = j + 1
            else:
                out.append(chr(int(raw[i + 2:i + 6], 16)))
                i += 6
        elif e == '\n':
            i += 2
        elif e == '\r':
            i += 3 if raw[i + 2:i + 3] == '\n' else 2
        else:
            out.append(e)
            i += 2
    return ''.join(out)


def lex(src):
    """Yield dicts: kind ('q' quoted, 't' template chunk), a, b (offsets of the
    body, quotes excluded), raw, text (decoded), line."""
    n = len(src)
    i = 0
    stack = []           # frames: 'tpl' | 'interp' | bracket char
    last_sig = ''        # last significant char, for regex detection
    line = 1
    line_counted = 0

    def count_lines(a, b):
        nonlocal line
        c = src.count('\n', a, b)
        line += c

    chunks = []          # current template static-chunk start; used only in tpl frame

    while i < n:
        ch = src[i]
        # --- template static chunk collection is handled inside 'tpl' branch
        if stack and stack[-1] == 'tpl':
            # in a template: scan until ` or ${
            a = i
            j = i
            while j < n:
                c = src[j]
                if c == '\\':
                    j += 2
                    continue
                if c == '`':
                    break
                if c == '$' and src[j + 1:j + 2] == '{':
                    break
                j += 1
            raw = src[a:j]
            chunks.append((a, j, raw))
            if j >= n:
                for (x, y, r) in chunks:
                    yield dict(kind='t', a=x, b=y, raw=r, text=decode(r), line=line)
                chunks = []
                break
            if src[j] == '`':
                # end of template literal
                for (x, y, r) in chunks:
                    yield dict(kind='t', a=x, b=y, raw=r, text=decode(r), line=line)
                chunks = []
                count_lines(a, j)
                stack.pop()
                last_sig = '`'
                i = j + 1
            else:
                stack.append('interp')
                count_lines(a, j)
                last_sig = '{'
                i = j + 2
            continue

        # --- code mode
        if ch == '\n':
            line += 1
            i += 1
            continue
        if ch in ' \t\r\ufeff\u2028\u2029':
            i += 1
            continue
        if ch == '/' and src[i + 1:i + 2] == '/':
            j = src.find('\n', i)
            i = n if j < 0 else j
            continue
        if ch == '/' and src[i + 1:i + 2] == '*':
            j = src.find('*/', i + 2)
            if j < 0:
                break
            count_lines(i, j)
            i = j + 2
            continue
        if ch in '\'"':
            q = ch
            j = i + 1
            while j < n:
                c = src[j]
                if c == '\\':
                    j += 2
                    continue
                if c == q:
                    break
                j += 1
            raw = src[i + 1:j]
            yield dict(kind='q', a=i + 1, b=j, raw=raw, text=decode(raw), line=line)
            count_lines(i, j)
            i = j + 1
            last_sig = q
            continue
        if ch == '`':
            stack.append('tpl')
            i += 1
            continue
        if ch == '/':
            # regex or division: decide by previous significant char
            if last_sig == '' or last_sig in REGEX_PREV:
                j = i + 1
                in_class = False
                while j < n:
                    c = src[j]
                    if c == '\\':
                        j += 2
                        continue
                    if c == '[':
                        in_class = True
                    elif c == ']':
                        in_class = False
                    elif c == '/' and not in_class:
                        break
                    elif c == '\n':
                        break
                    j += 1
                if j < n and src[j] == '/':
                    j += 1
                    while j < n and src[j] in 'dgimsuyv':
                        j += 1
                    count_lines(i, j)
                    i = j
                    last_sig = '/'
                    continue
            i += 1
            last_sig = '/'
            continue
        if ch in '([{':
            stack.append(ch)
            i += 1
            last_sig = ch
            continue
        if ch in ')]}':
            if stack:
                stack.pop()      # interp closes back into its template
            i += 1
            last_sig = ch
            continue
        m = ID.match(src, i)
        if m:
            i = m.end()
            last_sig = 'a'
            continue
        m = NUM.match(src, i)
        if m:
            i = m.end()
            last_sig = '0'
            continue
        last_sig = ch
        i += 1
    for (x, y, r) in chunks:      # unterminated template at EOF
        yield dict(kind='t', a=x, b=y, raw=r, text=decode(r), line=line)


def scan_file(path):
    with open(path, encoding='utf-8', errors='surrogateescape') as f:
        src = f.read()
    out = []
    for seg in lex(src):
        out.append(seg)
    return src, out
