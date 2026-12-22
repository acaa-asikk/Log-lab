#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sqlite3
import tempfile

DEFAULT_BACKUP = Path("/var/backups/loglab/source-daily.sqlite3")
DEFAULT_LIVE = Path("/var/lib/loglab/source.sqlite3")


def drill(backup: Path, live: Path | None) -> tuple[bool, list[str]]:
    lines: list[str] = []
    if not backup.is_file():
        lines.append(f"backup           : tidak ditemukan ({backup})")
        return False, lines

    ok = True
    backup_accepted: int | None = None

    with tempfile.TemporaryDirectory(prefix="loglab-source-drill-") as tmp:
        restored = Path(tmp) / "restored.sqlite3"
        shutil.copy2(backup, restored)

        try:
            conn = sqlite3.connect(f"file:{restored}?mode=ro", uri=True)
        except sqlite3.Error as exc:
            lines.append(f"integrity_check  : gagal membuka salinan ({exc})")
            return False, lines

        try:
            integrity_rows = [r[0] for r in conn.execute("PRAGMA integrity_check").fetchall()]
            integrity = "; ".join(integrity_rows) if integrity_rows else "unknown"
            lines.append(f"integrity_check  : {integrity}")
            if integrity != "ok":
                ok = False

            fk_rows = conn.execute("PRAGMA foreign_key_check").fetchall()
            if not fk_rows:
                lines.append("foreign_key_check: bersih")
            else:
                lines.append(f"foreign_key_check: {len(fk_rows)} pelanggaran")
                ok = False

            user_version = conn.execute("PRAGMA user_version").fetchone()[0]
            lines.append(f"user_version     : {user_version}")

            auth_accounts = conn.execute("SELECT COUNT(*) FROM auth_accounts").fetchone()[0]
            outbox_total = conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0]
            state_counts = {
                state: conn.execute("SELECT COUNT(*) FROM outbox WHERE state = ?", (state,)).fetchone()[0]
                for state in ("pending", "acked", "held")
            }
            counters_rows = conn.execute("SELECT COUNT(*) FROM counters").fetchone()[0]
            meta_rows = conn.execute("SELECT COUNT(*) FROM meta").fetchone()[0]

            lines.append(f"auth_accounts    : {auth_accounts}")
            lines.append(
                f"outbox           : total={outbox_total} "
                f"(pending={state_counts['pending']}, acked={state_counts['acked']}, held={state_counts['held']})"
            )
            lines.append(f"counters         : {counters_rows} baris")
            lines.append(f"meta             : {meta_rows} baris")

            row = conn.execute("SELECT value FROM counters WHERE key = 'accepted_local'").fetchone()
            if row is not None:
                backup_accepted = int(row[0])
                lines.append(f"backup_accepted  : {backup_accepted}")
        except sqlite3.Error as exc:
            lines.append(f"sqlite_error     : {exc}")
            ok = False
        finally:
            conn.close()

    if live is not None and live.is_file() and backup_accepted is not None:
        try:
            lconn = sqlite3.connect(f"file:{live}?mode=ro", uri=True)
            try:
                lrow = lconn.execute("SELECT value FROM counters WHERE key = 'accepted_local'").fetchone()
                if lrow is not None:
                    live_accepted = int(lrow[0])
                    lines.append(f"live_accepted    : {live_accepted}")
                    if live_accepted < backup_accepted:
                        lines.append("cek_live_backup  : GAGAL (live accepted_local < backup)")
                        ok = False
                    else:
                        lines.append("cek_live_backup  : ok")
            finally:
                lconn.close()
        except sqlite3.Error as exc:
            lines.append(f"live_check_error : {exc}")
            ok = False

    return ok, lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Restore drill database LogLab Source (OP-03)")
    parser.add_argument("--backup", type=Path, default=DEFAULT_BACKUP)
    parser.add_argument("--live", type=Path, default=DEFAULT_LIVE)
    args = parser.parse_args(argv)

    ok, lines = drill(args.backup, args.live)
    for line in lines:
        print(line)
    print(f"HASIL: {'LULUS' if ok else 'GAGAL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
