"""Keep private state separate from installed files and project outputs."""
from pathlib import Path
import stat
import sys


def _check(path, *, directory):
    info = path.lstat()
    regular = stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR(info.st_mode) if directory else regular)):
        raise ValueError("Expected a local directory or single regular file for private data")


def protect_cache(folder):
    """Create an ignore rule inside the cache only. Respect existing project rules."""
    _check(folder, directory=True)
    ignore = folder / ".gitignore"
    try:
        with ignore.open("xb") as stream:
            stream.write(b"*\n")
    except FileExistsError:
        _check(ignore, directory=False)


def state_directory(path):
    home = Path(path).expanduser()
    if not home.is_absolute() or ".." in home.parts or home == home.parent:
        raise ValueError("Use an absolute private directory for --home or CODEX_HOME")
    skill = Path(__file__).resolve().parents[1]
    if home.resolve().is_relative_to(skill) or any(
            p.name.casefold() == "mailpilot" and p.parent.name.casefold() == "skills"
            for p in (home, *home.parents)):
        raise ValueError("Keep private state outside the skill installation")
    # A system temporary directory can have a canonical parent, e.g. /var on macOS.
    for folder in (*reversed(home.parents), home):
        if (sys.platform == "darwin" and folder != home and str(folder) in ("/tmp", "/var")
                and folder.resolve() == Path("/private") / folder.name):
            continue
        try:
            _check(folder, directory=True)
        except FileNotFoundError:
            folder.mkdir(mode=0o700, exist_ok=True)
            _check(folder, directory=True)
        if folder.name == ".codex-mail":
            protect_cache(folder)
    for suffix in ("", "-journal", "-shm", "-wal"):
        try:
            _check(home / ("state.sqlite3" + suffix), directory=False)
        except FileNotFoundError:
            pass
    return home
