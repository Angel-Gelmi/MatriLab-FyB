"""Empaqueta solo el código web para una instalación vacía, sin datos locales."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def build(destination=None):
    root = Path(__file__).resolve().parents[1]
    target = Path(destination) if destination else root / 'dist' / 'matrilab-hosting.zip'
    target.parent.mkdir(parents=True, exist_ok=True)
    files = [root / name for name in (
        'app.py', 'importer.py', 'wsgi.py', 'serve.py', 'requirements.txt',
        'DEPLOYMENT.md',
    )]
    allowed = {
        'matrilab': {'.py', '.sql'},
        'templates': {'.html'},
        'static': {'.css', '.js', '.svg', '.png', '.jpg', '.jpeg', '.webp', '.ico', '.woff', '.woff2'},
    }
    for directory, extensions in allowed.items():
        files.extend(path for path in (root / directory).rglob('*')
                     if path.is_file() and not path.is_symlink()
                     and path.suffix.lower() in extensions
                     and '__pycache__' not in path.parts)
    with ZipFile(target, 'w', ZIP_DEFLATED) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(root).as_posix())
    return target


if __name__ == '__main__':
    print(build())
