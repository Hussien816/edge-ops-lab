import unittest
from monitor import Collector, replay


class Tests(unittest.TestCase):
    def test_replay(self):
        self.assertEqual([(e['status'], e['outcome'], e['attempts']) for e in replay()],
                         [(403,'denied',0), (200,'overlap_skipped',0),
                          (503,'dependency_timeout',2), (200,'saved',2),
                          (200,'duplicate',1)])

    def test_auth_before_read(self):
        job = Collector()
        self.addCleanup(job.db.close)
        for method, token in [('POST',b''), ('GET',job.key)]:
            self.assertEqual(job.handle(method, token, self.fail),403)

    def test_log_fields(self):
        for e in replay():
            self.assertEqual(set(e), {'timestamp','service','status','outcome','attempts'})

    def test_lock_release(self):
        job = Collector()
        self.addCleanup(job.db.close)
        with self.assertRaises(ValueError):
            job.handle('POST',job.key,lambda: int('invalid'))
        self.assertEqual(job.handle('POST',job.key,lambda: 'ok'),200)
