"""Only read status metadata. No thread titles, message bodies, or credentials."""
from contextlib import closing
import os
import sqlite3
import time
import tomllib

from .common import SafeError, safe


def _scalar(home, filename, table, query):
    path = safe(home, filename)
    # SQLite can also consult adjacent journal files. Reject links on each one.
    for suffix in ('-wal', '-shm', '-journal'):
        safe(home, filename + suffix)
    if not path.is_file():
        raise SafeError('Activity information unavailable.')
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=.12)) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('PRAGMA query_only=ON')
        if not db.execute("SELECT 1 FROM sqlite_schema WHERE name=? AND type='table'", (table,)).fetchone():
            raise SafeError('Unsupported status schema.')
        deadline = time.monotonic() + .4
        db.set_progress_handler(lambda: int(time.monotonic() > deadline), 2000)
        return db.execute(query).fetchone()[0]


# A crash can leave an older turn marked inProgress. Only a strictly later
# turn of the same thread supersedes it. Ties and unknown states fail closed.
_TURNS = """
WITH latest AS (
  SELECT thread_id, max(rollout_ordinal) AS ordinal FROM thread_turns GROUP BY thread_id
), current_turns AS (
  SELECT status, completed_at FROM thread_turns t JOIN latest l
  ON t.thread_id IS l.thread_id AND t.rollout_ordinal IS l.ordinal
)
SELECT CASE
  WHEN EXISTS (SELECT 1 FROM current_turns WHERE status='inProgress') THEN 'busy'
  WHEN EXISTS (SELECT 1 FROM current_turns WHERE status IS NULL OR
       status NOT IN ('completed','interrupted','failed') OR completed_at IS NULL) THEN 'unknown'
  WHEN EXISTS (SELECT 1 FROM thread_turns WHERE thread_id IS NULL OR rollout_ordinal IS NULL) THEN 'unknown'
  WHEN EXISTS (SELECT 1 FROM current_turns WHERE completed_at > CAST(strftime('%s','now') AS INTEGER)-8) THEN 'busy'
  ELSE 'idle' END
"""


def check(profile):
    try:
        # A redirected database would make a check of this directory misleading.
        if os.environ.get('CODEX_SQLITE_HOME'):
            return 'unknown'
        config = safe(profile.path, 'config.toml')
        if config.exists():
            with config.open('rb') as handle:
                redirected = tomllib.load(handle).get('sqlite_home')
            if redirected is not None and str(profile.path).casefold() != str(redirected).casefold():
                return 'unknown'
        state = _scalar(profile.path, 'thread_history_1.sqlite', 'thread_turns', _TURNS)
        if state != 'idle':
            return state
        if _scalar(profile.path, 'queue_1.sqlite', 'queued_items', 'SELECT EXISTS(SELECT 1 FROM queued_items)'):
            return 'busy'
        if _scalar(profile.path, 'goals_1.sqlite', 'thread_goals',
                   "SELECT EXISTS(SELECT 1 FROM thread_goals WHERE status IS NULL OR status NOT IN ('complete','completed','paused','cancelled','canceled'))"):
            return 'busy'
        return 'idle'
    except (OSError, sqlite3.Error, SafeError, ValueError, TypeError):
        return 'unknown'
