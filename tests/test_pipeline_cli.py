import io, json, sys, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from env_report_analyser.analyser import analyse_reports
from env_report_analyser.cli import main
from env_report_analyser.config import Config
from env_report_analyser.export import to_csv, to_json, to_text
from env_report_analyser.ingest import read_file, split_reports
from env_report_analyser.providers import ProviderError

SAMPLE = ("Severe smoke and smog in Rohini on 2026-12-28. Hazardous PM2.5, "
          "school children choking in foul smell.")


class TestPipeline(unittest.TestCase):
    def test_analyse_single(self):
        [r] = analyse_reports([SAMPLE], Config())
        self.assertEqual(r.report_id, "R001")
        self.assertEqual(r.cluster_id, 0)
        self.assertEqual(r.provider, "mock")
        self.assertGreater(r.severity.score, 25)
        self.assertTrue(r.summary)

    def test_analyse_empty_list(self):
        self.assertEqual(analyse_reports([], Config()), [])

    def test_very_long_text_truncated(self):
        cfg = Config(max_chars=500)
        [r] = analyse_reports(["smoke " * 5000], cfg)
        self.assertTrue(r.truncated)

    def test_failing_provider_falls_back(self):
        class Boom:
            name = "boom"
            def complete(self, messages, max_tokens=512):
                raise ProviderError("down")
        [r] = analyse_reports([SAMPLE], Config(), provider=Boom())
        self.assertEqual(r.provider, "extractive-fallback")
        self.assertIn("fallback", r.summary)

    def test_export_json_csv_text(self):
        results = analyse_reports([SAMPLE, "Sewage in the canal, dead fish."], Config())
        data = json.loads(to_json(results))
        self.assertEqual(len(data), 2)
        self.assertIn("severity", data[0])
        csv_text = to_csv(results)
        self.assertTrue(csv_text.startswith("report_id,cluster_id"))
        self.assertEqual(len(csv_text.strip().splitlines()), 3)
        self.assertIn("R001", to_text(results))


class TestIngest(unittest.TestCase):
    def test_split_on_separators(self):
        self.assertEqual(len(split_reports("one\n---\ntwo\n===\nthree")), 3)
        self.assertEqual(split_reports(""), [])
        self.assertEqual(split_reports("---\n---"), [])

    def test_read_malformed_file(self):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as f:
            f.write(b"smoke \xff\xfe in Delhi")
            name = f.name
        self.assertIn("smoke", read_file(name))

    def test_read_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            read_file("/nonexistent/nope.txt")


class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_text(self):
        code, out, _ = self.run_cli(["--text", SAMPLE])
        self.assertEqual(code, 0)
        self.assertIn("severity=", out)

    def test_cli_json_file(self):
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt") as f:
            f.write(SAMPLE + "\n---\nSewage entered the canal. Dead fish found.")
            name = f.name
        code, out, _ = self.run_cli([name, "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)), 2)

    def test_cli_csv_and_output_file(self):
        with tempfile.TemporaryDirectory() as d:
            dest = str(Path(d) / "out.csv")
            code, _, err = self.run_cli(["--text", SAMPLE, "--format", "csv", "-o", dest])
            self.assertEqual(code, 0)
            self.assertIn("report_id", Path(dest).read_text())

    def test_cli_no_input_errors(self):
        code, _, err = self.run_cli([])
        self.assertEqual(code, 2)
        self.assertIn("error", err)

    def test_cli_missing_file_errors(self):
        code, _, _ = self.run_cli(["/nonexistent/nope.txt"])
        self.assertEqual(code, 2)

    def test_cli_empty_file_errors(self):
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt") as f:
            f.write("   \n")
            name = f.name
        code, _, _ = self.run_cli([name])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
