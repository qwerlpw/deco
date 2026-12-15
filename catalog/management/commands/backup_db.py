import os
import re
import sqlite3
from contextlib import closing
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


BACKUP_NAME = re.compile(r"^deco-\d{8}-\d{6}\.sqlite3$")
RETENTION = timedelta(days=30)


class Command(BaseCommand):
    help = "使用 SQLite 在线备份 API 保存数据库快照，并清理本命令创建的 30 天前备份。"

    def handle(self, *args, **options):
        database = settings.DATABASES["default"]
        if "sqlite3" not in database["ENGINE"].lower():
            raise CommandError("backup_db 只支持 SQLite；其他数据库请使用其原生备份工具。")
        configured_source = database["NAME"]
        if not configured_source or configured_source == ":memory:":
            raise CommandError("需要文件型 SQLite 数据库才能备份。")
        try:
            source_path = Path(configured_source).expanduser().resolve(strict=True)
        except OSError as exc:
            raise CommandError("SQLite 源数据库文件不存在或不可访问。") from exc
        if not source_path.is_file():
            raise CommandError("SQLite 源数据库路径必须指向现有文件。")
        source_uri = source_path.as_uri() + "?mode=ro"

        project_dir = Path(settings.BASE_DIR).resolve()
        backup_dir = project_dir / "backups"
        if backup_dir.is_symlink():
            raise CommandError("备份目录不可为符号链接。")
        backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        if backup_dir.resolve().parent != project_dir:
            raise CommandError("备份目录必须位于项目的 backups 子目录中。")

        now = timezone.localtime()
        destination = backup_dir / f"deco-{now:%Y%m%d-%H%M%S}.sqlite3"
        try:
            fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise CommandError(f"備份檔已存在：{destination.name}") from exc
        os.close(fd)

        try:
            with closing(sqlite3.connect(source_uri, uri=True)) as source, closing(sqlite3.connect(str(destination))) as target:
                source.backup(target)
                result = target.execute("PRAGMA integrity_check").fetchone()
                if not result or result[0] != "ok":
                    raise CommandError("備份完整性檢查失敗。")
            os.chmod(destination, 0o600)
        except Exception:
            destination.unlink(missing_ok=True)
            raise

        cutoff = now.timestamp() - RETENTION.total_seconds()
        removed = 0
        for candidate in backup_dir.iterdir():
            if not BACKUP_NAME.fullmatch(candidate.name) or candidate.is_symlink():
                continue
            try:
                if candidate.is_file() and candidate.stat(follow_symlinks=False).st_mtime < cutoff:
                    candidate.unlink()
                    removed += 1
            except FileNotFoundError:
                continue
        self.stdout.write(self.style.SUCCESS(f"已备份至 {destination.relative_to(project_dir)}；清理 {removed} 个超过 30 天的本命令备份。"))
