# -*- coding: utf-8 -*-
"""Publish this repository to GitHub without git installed.

Uses the GitHub REST API (no third-party dependencies) to create the repository
and push every file in a single commit.

Usage:
    set GH_TOKEN=ghp_xxx            :: fine-grained or classic token with "repo" scope
    python tools/upload_github.py --name Hearthmakers-zh-CN
    python tools/upload_github.py --name Hearthmakers-zh-CN --private
    python tools/upload_github.py --dry-run          :: just list what would be pushed

Notes:
  * Never hardcode the token; the script only reads the GH_TOKEN / GITHUB_TOKEN
    environment variable and never prints it.
  * A fine-grained token needs: Administration (read/write) for creating the repo,
    Contents (read/write) for pushing. Delete the token when you are done.
  * If the repository already exists the script exits with a clear message; it does
    not force-push over anything.

After a successful run, add the printed remote URL to README.md if you like.
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = 'https://api.github.com'
SKIP_DIRS = {'.git', '__pycache__', 'patch', 'work', 'build'}
SKIP_SUFFIX = ('.pyc', '.zip')
TEXT_EXT = ('.md', '.json', '.py', '.ps1', '.bat', '.txt', '.yml', '.yaml', '.gitignore')


def token():
    for key in ('GH_TOKEN', 'GITHUB_TOKEN'):
        value = os.environ.get(key)
        if value:
            return value.strip()
    sys.exit('GH_TOKEN is not set. Create a token at https://github.com/settings/tokens\n'
             'then run (PowerShell):  $env:GH_TOKEN="ghp_..."; python tools/upload_github.py')


def request(method, path, tok, payload=None):
    url = path if path.startswith('http') else API + path
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header('Authorization', 'Bearer ' + tok)
    req.add_header('Accept', 'application/vnd.github+json')
    req.add_header('X-GitHub-Api-Version', '2022-11-28')
    req.add_header('User-Agent', 'hearthmakers-zh-cn-uploader')
    if data:
        req.add_header('Content-Type', 'application/json')
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode('utf-8')
            return resp.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as exc:
        body = exc.read().decode('utf-8', 'replace')
        try:
            message = json.loads(body).get('message', body)
        except ValueError:
            message = body
        sys.exit('GitHub API %s %s -> %d: %s' % (method, path, exc.code, message))


def collect_files():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith('.git')]
        for name in filenames:
            if name.endswith(SKIP_SUFFIX):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, ROOT).replace('\\', '/')
            if rel.startswith('installer/patch/'):
                continue
            out.append((rel, full))
    return sorted(out)


def main():
    ap = argparse.ArgumentParser(description='Create the GitHub repo and push all files in one commit')
    ap.add_argument('--name', default='Hearthmakers-zh-CN', help='repository name')
    ap.add_argument('--description', default='Hearthmakers 简体中文汉化补丁 / Simplified Chinese patch (unofficial fan localization)')
    ap.add_argument('--private', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    files = collect_files()
    print('files to upload: %d' % len(files))
    for rel, _full in files:
        print('  ' + rel)
    if args.dry_run:
        return

    tok = token()
    status, me = request('GET', '/user', tok)
    owner = me.get('login')
    print('authenticated as: %s' % owner)

    status, repo = request('POST', '/user/repos', tok, {
        'name': args.name,
        'description': args.description,
        'private': args.private,
        'has_issues': True,
        'has_wiki': False,
        'auto_init': False,
    })
    print('created: %s' % repo['html_url'])

    blobs = []
    for rel, full in files:
        raw = open(full, 'rb').read()
        status, blob = request('POST', '/repos/%s/%s/git/blobs' % (owner, args.name), tok, {
            'content': base64.b64encode(raw).decode('ascii'),
            'encoding': 'base64',
        })
        blobs.append({'path': rel, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
        print('  blob %s (%d bytes)' % (rel, len(raw)))

    status, tree = request('POST', '/repos/%s/%s/git/trees' % (owner, args.name), tok, {
        'tree': blobs,
    })
    status, commit = request('POST', '/repos/%s/%s/git/commits' % (owner, args.name), tok, {
        'message': 'Hearthmakers zh-CN: 3946/3946 UI strings + build/install tooling',
        'tree': tree['sha'],
    })
    request('POST', '/repos/%s/%s/git/refs' % (owner, args.name), tok, {
        'ref': 'refs/heads/main',
        'sha': commit['sha'],
    })
    # the repo's default branch may still point at nothing; set it to main
    request('PATCH', '/repos/%s/%s' % (owner, args.name), tok, {'default_branch': 'main'})

    print('\ndone: https://github.com/%s/%s' % (owner, args.name))


if __name__ == '__main__':
    main()
