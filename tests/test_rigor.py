from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import sqlite3
import json
from contextlib import closing
from rigor.workspace import Workspace
from rigor.ingest import ingest
from rigor.validate import profile_csv
from rigor.audit import summary, write_report
from rigor.backup import backup_database
from rigor.watch import scan
from rigor.cli import main

class RigorTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ws = Workspace(self.root / "ws").initialize()

    def file(self, name, data):
        p = self.root / name
        p.write_bytes(data)
        return p

    def test_workspace(self):
        self.assertTrue(self.ws.inbox.is_dir())
        self.assertTrue(self.ws.database.is_file())
        self.assertEqual(summary(self.ws)["artifacts"], 0)

    def test_ingestion_preserves_source(self):
        p = self.file("a.txt", b"alpha")
        out = ingest(self.ws, p)
        self.assertEqual(out["status"], "ingested")
        self.assertEqual(p.read_bytes(), b"alpha")
        self.assertEqual((self.ws.archive / out["digest"]).read_bytes(), b"alpha")

    def test_duplicate_across_names(self):
        p = self.file("a.txt", b"alpha")
        q = self.file("b.txt", b"alpha")
        ingest(self.ws, p)
        self.assertEqual(ingest(self.ws, q)["status"], "duplicate")
        self.assertEqual(summary(self.ws)["artifacts"], 1)
        self.assertEqual(summary(self.ws)["events"], {"duplicate": 1, "ingested": 1})

    def test_new_content(self):
        p = self.file("a.txt", b"alpha")
        a = ingest(self.ws, p)
        p.write_bytes(b"beta")
        b = ingest(self.ws, p)
        self.assertNotEqual(a["digest"], b["digest"])
        self.assertEqual(summary(self.ws)["artifacts"], 2)

    def test_csv_profile(self):
        p = self.file("a.csv", b"Record ID,Value\n1,2\n3,\n,\n")
        result = profile_csv(p)
        self.assertEqual(result["valid_rows"], 2)
        self.assertEqual(result["empty_rows"], 1)
        self.assertEqual(result["missing_by_column"], {"record_id": 0, "value": 1})

    def test_delimiter(self):
        p = self.file("a.csv", b"x;y\n1;2\n")
        self.assertEqual(ingest(self.ws, p, ";")["profile"]["columns"], ["x","y"])

    def test_malformed_rejected(self):
        p = self.file("a.csv", b"a,b\n1\n")
        with self.assertRaises(ValueError): ingest(self.ws, p)
        self.assertEqual(summary(self.ws)["events"], {"error": 1})
        self.assertFalse(list(self.ws.archive.iterdir()))
        self.assertFalse(list(self.ws.staging.iterdir()))

    def test_duplicate_headers(self):
        p = self.file("a.csv", b"A,a\n1,2\n")
        with self.assertRaises(ValueError): profile_csv(p)

    def test_tampering_detected(self):
        p = self.file("a.txt", b"alpha")
        out = ingest(self.ws, p)
        (self.ws.archive / out["digest"]).write_bytes(b"bad")
        with self.assertRaises(ValueError): ingest(self.ws, p)
        self.assertEqual(main(["--root", str(self.ws.root), "verify"]), 1)

    def test_backup(self):
        ingest(self.ws, self.file("a.txt", b"alpha"))
        p = backup_database(self.ws)
        with closing(sqlite3.connect(p)) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0], 1)
            self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_watch(self):
        p = self.ws.inbox / "a.txt"
        p.write_bytes(b"abc")
        prev, rows = scan(self.ws)
        self.assertEqual(rows[0]["status"], "ingested")
        _, second = scan(self.ws, prev)
        self.assertEqual(second, [])
        self.assertTrue(p.exists())

    def test_report(self):
        ingest(self.ws, self.file("a.txt", b"abc"))
        result = json.loads(write_report(self.ws).read_text())
        self.assertEqual(result["artifacts"], 1)
        self.assertEqual(result["archived_bytes"], 3)

    def test_workspace_internal_rejected(self):
        p = self.ws.reports / "a.txt"
        p.write_text("test")
        with self.assertRaises(ValueError): ingest(self.ws, p)

    def test_orphan_adoption(self):
        from rigor.ingest import digest_file
        p = self.file("a.txt", b"abc")
        digest = digest_file(p)
        (self.ws.archive / digest).write_bytes(b"abc")
        self.assertEqual(ingest(self.ws, p)["status"], "ingested")
        self.assertEqual(summary(self.ws)["artifacts"], 1)

if __name__ == "__main__":
    unittest.main()
