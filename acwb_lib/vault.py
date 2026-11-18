from __future__ import annotations
import hashlib, json, os, re, shutil, sqlite3, tempfile
from datetime import datetime, timezone
from pathlib import Path

CHUNK = 16 * 1024 * 1024

def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(CHUNK)
            if not block: break
            h.update(block)
    return h.hexdigest()

def safe_name(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value) or value in {".", ".."}:
        raise ValueError("Project name must use 1-64 letters, digits, dot, underscore or hyphen.")
    return value

def copy_atomic(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=destination.name + ".", suffix=".tmp", dir=destination.parent)
    try:
        with os.fdopen(fd, "wb") as out, source.open("rb") as src:
            shutil.copyfileobj(src, out, CHUNK)
            out.flush(); os.fsync(out.fileno())
        shutil.copystat(source, temp_name, follow_symlinks=True)
        os.replace(temp_name, destination)
    except Exception:
        try: os.unlink(temp_name)
        except OSError: pass
        raise

class Vault:
    def __init__(self, root: str | Path):
        self.root = Path(root).expanduser().resolve()
        self.projects = self.root / "projects"
        self.backups = self.root / "backups"
        self.builds = self.root / "builds"
        self.reports = self.root / "reports"
        for p in (self.projects, self.backups, self.builds, self.reports): p.mkdir(parents=True, exist_ok=True)
        self.db_path = self.root / "vault.sqlite3"
        self._db_init()

    def _db(self):
        db = sqlite3.connect(self.db_path); db.row_factory = sqlite3.Row
        return db

    def _db_init(self):
        with self._db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS projects(name TEXT PRIMARY KEY, created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS files(project TEXT NOT NULL, path TEXT NOT NULL, source_path TEXT,
                original_sha256 TEXT NOT NULL, imported_at TEXT NOT NULL, PRIMARY KEY(project,path));
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
                path TEXT NOT NULL, action TEXT NOT NULL, details TEXT NOT NULL, created_at TEXT NOT NULL);
            """)

    def project_dir(self, project: str) -> Path:
        project = safe_name(project); p = (self.projects / project).resolve()
        if p.parent != self.projects.resolve(): raise ValueError("Invalid project path")
        if not p.is_dir(): raise FileNotFoundError(f"Project not found: {project}")
        return p

    def create_project(self, project: str) -> dict:
        project = safe_name(project); base = self.projects / project
        if base.exists(): raise FileExistsError(f"Project already exists: {project}")
        for name in ("original", "work", "reports"): (base / name).mkdir(parents=True, exist_ok=True)
        with self._db() as db: db.execute("INSERT INTO projects VALUES(?,?)", (project, now_utc()))
        self.event(project, "", "project-created", {})
        return {"project": project, "path": str(base)}

    def list_projects(self) -> list[dict]:
        with self._db() as db: rows = db.execute("SELECT name,created_at FROM projects ORDER BY name").fetchall()
        return [dict(r) for r in rows]

    def event(self, project: str, path: str, action: str, details: dict) -> None:
        with self._db() as db:
            db.execute("INSERT INTO events(project,path,action,details,created_at) VALUES(?,?,?,?,?)",
                       (project, path, action, json.dumps(details, ensure_ascii=False), now_utc()))

    def import_file(self, project: str, source: str | Path, overwrite: bool = False) -> dict:
        base = self.project_dir(project); src = Path(source).expanduser().resolve()
        if not src.is_file(): raise FileNotFoundError(src)
        name = src.name; original = base / "original" / name; working = base / "work" / name
        if (original.exists() or working.exists()) and not overwrite:
            raise FileExistsError(f"{name} already exists in {project}; use --overwrite to replace it")
        if overwrite and working.exists(): self.backup_file(project, name, reason="before-reimport")
        digest = sha256_file(src); copy_atomic(src, original); copy_atomic(src, working)
        with self._db() as db:
            db.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?,?)", (project, name, str(src), digest, now_utc()))
        self.event(project, name, "import", {"source": str(src), "sha256": digest, "bytes": src.stat().st_size})
        return {"project": project, "file": name, "bytes": src.stat().st_size, "sha256": digest,
                "original": str(original), "working": str(working)}

    def work_file(self, project: str, relative: str | Path) -> Path:
        base = self.project_dir(project) / "work"; rel = Path(relative)
        if rel.is_absolute() or ".." in rel.parts: raise ValueError("File path must be relative to the project work folder")
        target = (base / rel).resolve()
        if not target.is_relative_to(base.resolve()): raise ValueError("Path escapes project work folder")
        if not target.is_file(): raise FileNotFoundError(target)
        return target

    def list_files(self, project: str) -> list[dict]:
        base = self.project_dir(project) / "work"; result = []
        for p in sorted(base.rglob("*")):
            if p.is_file():
                result.append({"path": p.relative_to(base).as_posix(), "bytes": p.stat().st_size, "sha256": sha256_file(p)})
        return result

    def backup_file(self, project: str, relative: str, reason: str = "manual") -> dict:
        src = self.work_file(project, relative)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        dest = self.backups / project / stamp / relative
        copy_atomic(src, dest)
        meta = {"project": project, "path": relative, "reason": reason, "sha256": sha256_file(dest),
                "bytes": dest.stat().st_size, "created_at": now_utc()}
        dest.with_name(dest.name + ".backup.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        self.event(project, relative, "backup", meta)
        return {"backup": str(dest), **meta}

    def restore_backup(self, project: str, backup_path: str | Path, relative: str) -> dict:
        backup = Path(backup_path).expanduser().resolve()
        project_backup_root = (self.backups / safe_name(project)).resolve()
        if not backup.is_file() or not backup.is_relative_to(project_backup_root):
            raise ValueError("Backup must be an existing file inside this project's backup folder")
        target = self.work_file(project, relative)
        self.backup_file(project, relative, reason="before-restore")
        copy_atomic(backup, target); digest = sha256_file(target)
        self.event(project, relative, "restore", {"backup": str(backup), "sha256": digest})
        return {"restored": str(target), "sha256": digest}

    def status(self) -> dict:
        projects = self.list_projects(); total = 0
        for p in self.projects.rglob("*"):
            if p.is_file(): total += p.stat().st_size
        stat = shutil.disk_usage(self.root)
        return {"root": str(self.root), "projects": len(projects), "vault_file_bytes": total,
                "disk_free_bytes": stat.free, "disk_total_bytes": stat.total,
                "project_names": [p["name"] for p in projects]}
