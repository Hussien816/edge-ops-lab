"""Offline scheduler replay. No sockets, credentials or customer data."""
import hmac
import json
import secrets
import sqlite3
from datetime import datetime, timezone
from threading import Lock


class Collector:
    def __init__(self):
        self.key = secrets.token_bytes(32)
        self.lock = Lock()
        self.db = sqlite3.connect(':memory:', check_same_thread=False)
        self.db.execute('CREATE TABLE observations (event_id TEXT PRIMARY KEY)')
        self.events = []

    def emit(self, status, outcome, attempts=0):
        self.events.append(dict(timestamp=datetime.now(timezone.utc).isoformat(),
                                service='collector', status=status,
                                outcome=outcome, attempts=attempts))
        return status

    def handle(self, method, credential, read):
        if method != 'POST' or not hmac.compare_digest(credential, self.key):
            return self.emit(403, 'denied')
        if not self.lock.acquire(blocking=False):
            return self.emit(200, 'overlap_skipped')
        try:
            for attempt in (1, 2):
                try:
                    event_id = read()
                except TimeoutError:
                    if attempt == 2:
                        return self.emit(503, 'dependency_timeout', attempt)
                    continue
                with self.db:
                    row = self.db.execute('INSERT OR IGNORE INTO observations VALUES (?)',
                                          (event_id,))
                return self.emit(200, 'saved' if row.rowcount else 'duplicate', attempt)
        finally:
            self.lock.release()


def timeout():
    raise TimeoutError('synthetic timeout')


def replay():
    job = Collector()
    job.handle('POST', b'', timeout)
    with job.lock:
        job.handle('POST', job.key, timeout)
    job.handle('POST', job.key, timeout)
    answers = iter([timeout, lambda: 'event-1'])
    job.handle('POST', job.key, lambda: next(answers)())
    job.handle('POST', job.key, lambda: 'event-1')
    job.db.close()
    return job.events


if __name__ == '__main__':
    for entry in replay():
        print(json.dumps(entry))
