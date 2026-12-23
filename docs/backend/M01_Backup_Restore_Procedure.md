# M01 – SQLite Backup and Restore Procedure

| Field | Value |
|---|---|
| Document ID | M01-BACKUP |
| Title | M01 SQLite Backup and Restore Procedure and Test Evidence |
| Version | 1.0.0 |
| Date | 2026-12-23 |
| Applies to | FarmTwin backend, SQLite only (DBR-01, DBR-07, DBR-10, SEC-358) |

## 1. Rules

- SQLite remains the only application database.
- Always create a backup before a migration or other schema change.
- Never test restore over the development database or delete project data.
- Do a restore test on a separate temporary database and separate folder.
- Store backups outside the web root (for example, `backend/backups/` on the
  server). The repository `.gitignore` ignores `*.db`, `*.sqlite*`,
  `*.bak` and `backups/`, so backup files and database files stay out of git.
- A backup contains password hashes, encrypted MFA secrets and audit data.
  Treat it as sensitive data. On Unix, restrict the folder (`chmod 700`) and
  file (`chmod 600`) to the backend service account. On Windows, restrict the
  folder ACL to the service account and administrators. Do not put backups in
  a public or frontend folder, chat, issue or document.
- Do not copy a live database with a plain file copy while WAL writes are
  active. Use the SQLite online backup API (shown below), which takes a
  consistent snapshot of committed pages.

## 2. Backup procedure (online, while the backend may be running)

Python standard library `sqlite3` backup API:

```python
import sqlite3

source = sqlite3.connect("FarmTwin.db", timeout=30)
dest = sqlite3.connect("backups/FarmTwin_2026-12-23.db")
try:
    source.backup(dest)
    dest.execute("PRAGMA wal_checkpoint(FULL)")
    result = dest.execute("PRAGMA integrity_check").fetchone()[0]
    if result != "ok":
        raise RuntimeError(f"backup integrity check failed: {result}")
    print(dest.execute("PRAGMA foreign_key_check").fetchall())
finally:
    dest.close()
    source.close()
```

For a consistent offline copy, stop the backend, checkpoint WAL, then copy the
database file to a protected backup folder.

## 3. Restore procedure (separate temporary target first)

1. Run the integrity check and `PRAGMA foreign_key_check` on the backup file.
2. Copy the backup to a separate new file path in a temporary restore folder.
   Do not overwrite the live database during the test.
3. Run the check on the restored copy.
4. Run `alembic upgrade head` with `FT_DATABASE_URL` pointing at the restored
   file. A backup at the current head must complete without error.
5. Start a backend instance pointed at the restored file (or run the test
   suite login check). Confirm that:
   - users, roles, permissions and role assignments match the source;
   - audit events match the source and remain append-only;
   - sessions match the source;
   - an administrator can log in with the existing password.
6. Only after the test passes, point the live service to the restored file
   using the normal deployment procedure. Keep the old file until acceptance.

## 4. Automated test evidence

Test file: `backend/tests/database/test_backup_restore.py`.

Command:

```
cd backend && python -m pytest tests/database/test_backup_restore.py -q
```

Result on 2026-12-23: passed as part of the 64-test full run.

What the test verifies on temporary SQLite files:

| Check | Evidence |
|---|---|
| Source database created by Alembic `upgrade head` | subprocess migration, exit 0 |
| Backup created with `sqlite3.Connection.backup` | backup file exists in `tmp_path/backups` |
| Backup integrity | `PRAGMA integrity_check` = `ok`; `PRAGMA foreign_key_check` empty |
| No plaintext passwords in backup bytes | raw file does not contain test passwords; contains `$argon2id$` |
| Restore to a separate DB | copy in `tmp_path/restore`; integrity and FK checks pass |
| Users, roles, permissions, user_roles, audit events, sessions consistent | full row comparison source vs restored |
| Expected seed state after restore | 3 roles, 19 permissions, 2 users, 2 role assignments, audit events include `account_created` and `login_success` |
| Migration compatibility | `alembic upgrade head` exit 0; `alembic current` shows `ef0620edcd78` |
| Restored DB is usable | admin login succeeds on restored engine |
| Safe backup handling | backup outside web root; `.gitignore` contains `*.db` and `backups/` |

No real development database was opened or overwritten. All test files were
created under pytest's temporary directory.

## 5. Remaining deployment action

A backup schedule, retention period and off-device copy location are deployment
decisions and are not yet set by the owner. The test proves the procedure and
data consistency; it does not prove a scheduled production backup job exists.
