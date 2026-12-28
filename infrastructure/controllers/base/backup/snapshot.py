"""Take a consistent copy of every SQLite database before restic runs."""
import os
import shutil
import sqlite3
import sys
from pathlib import Path

VOLUMES = Path("/volumes")
STAGING = Path("/staging")
MAGIC = b"SQLite format 3\x00"


def is_sqlite(path):
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as f:
        return f.read(16) == MAGIC


def copy_db(src, dst):
    try:
        # Online backup: safe while the app is running
        source = sqlite3.connect(f"{src.as_uri()}?mode=ro", uri=True, timeout=60)
        target = sqlite3.connect(dst)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
    except sqlite3.OperationalError:
        if Path(f"{src}-shm").exists():
            raise
        # App is stopped, so a plain copy (plus any leftover WAL) is safe
        dst.unlink(missing_ok=True)
        shutil.copyfile(src, dst)
        if Path(f"{src}-wal").exists():
            shutil.copyfile(f"{src}-wal", f"{dst}-wal")

    check = sqlite3.connect(dst)
    check.execute("PRAGMA journal_mode=DELETE")  # fold any WAL into the file
    result = check.execute("PRAGMA integrity_check").fetchone()[0]
    check.close()
    if result != "ok":
        raise RuntimeError(f"integrity check failed: {result}")
    st = src.stat()
    os.chown(dst, st.st_uid, st.st_gid)
    os.chmod(dst, st.st_mode & 0o7777)


includes, excludes, errors = [], [], []
for volume in os.environ["VOLUMES"].split():
    matches = list(VOLUMES.glob(f"pvc-*_{volume}"))
    if len(matches) != 1:
        errors.append(f"{volume}: expected 1 folder on this node, found {len(matches)}")
        continue
    root = matches[0]
    includes.append(str(root))
    for path in root.rglob("*"):
        if not is_sqlite(path):
            continue
        rel = path.relative_to(root)
        dst = STAGING / "databases" / volume / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            copy_db(path, dst)
        except Exception as e:
            errors.append(f"{volume}/{rel}: {e}")
            continue
        excludes += [str(path) + s for s in ("", "-wal", "-shm", "-journal")]
        print(f"copied {volume}/{rel}")

(STAGING / "databases").mkdir(exist_ok=True)
(STAGING / "include").write_text("\n".join([*includes, str(STAGING / "databases")]) + "\n")
(STAGING / "exclude").write_text("\n".join(excludes) + "\n")
if errors:
    sys.exit("Backup stopped:\n" + "\n".join(errors))
