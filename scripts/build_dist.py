#!/usr/bin/env python3
"""Publish only customer-facing static files; API dependencies stay server-side."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
PUBLIC_ROOT_FILES = (
    '401f797bde80e9494cd6fd48629423d0.txt', 'apple-touch-icon.png',
    'assessment.html', 'email-trust-check.html', 'favicon-48.png', 'favicon.svg',
    'funnel.css', 'funnel.js', 'index.html', 'llms.txt', 'noise.png',
    'og-image.png', 'og-image.svg', 'poll-og-image.png', 'privacy.html',
    'robots.txt', 'sitemap.xml', 'styles.css', 'terms.html',
)
PUBLIC_PAGE_DIRS = (
    'about', 'account-hacked', 'accounting-software', 'ai-check', 'ai-governance',
    'blog', 'cpa-check', 'cybersecurity', 'email-problems', 'email-quiz',
    'fractional-it', 'handoff', 'industries', 'law-firm-check',
    'managed-it-charlotte', 'poll', 'pricing', 'security-check',
)
PUBLIC_ASSET_DIRS = {'fonts': {'.woff2'}, 'images': {'.jpg', '.png', '.webp', '.svg'}}


def public_files():
    files = [ROOT / name for name in PUBLIC_ROOT_FILES]
    for directory in PUBLIC_PAGE_DIRS:
        files.extend((ROOT / directory).rglob('*.html'))
    for directory, extensions in PUBLIC_ASSET_DIRS.items():
        files.extend(p for p in (ROOT / directory).rglob('*') if p.suffix in extensions)
    for source in files:
        if source.is_symlink() or any(parent.is_symlink() for parent in source.parents if parent != ROOT):
            raise RuntimeError(f'Public symlink refused: {source.relative_to(ROOT)}')
        if not source.is_file():
            raise RuntimeError(f'Missing public file: {source.relative_to(ROOT)}')
    return sorted(set(files))


def build():
    files = public_files()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for source in files:
        destination = DIST / source.relative_to(ROOT)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    print(f'Built {len(files)} public static files; server libraries and internal files excluded.')


if __name__ == '__main__':
    build()
