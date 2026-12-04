import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from jev_audit import cli, reporting
from jev_audit.runtime_bridge import RuntimeDependencyError


class CLITests(unittest.TestCase):
    def test_guardrail_options_are_forwarded(self):
        with patch.object(cli, "run_audit", return_value=type("Report", (), {"status": "clear"})()) as run_audit, patch.object(
            cli, "format_report", return_value="clear"
        ), redirect_stdout(io.StringIO()) as output:
            exit_code = cli.main(
                [
                    ".",
                    "--max-files",
                    "12",
                    "--max-total-chars",
                    "3456",
                    "--max-batches",
                    "7",
                ]
            )

        self.assertEqual(exit_code, 0)
        run_audit.assert_called_once()
        kwargs = run_audit.call_args.kwargs
        self.assertEqual(kwargs["max_files"], 12)
        self.assertEqual(kwargs["max_total_chars"], 3456)
        self.assertEqual(kwargs["max_batches"], 7)

    def test_clean_changed_only_can_complete_without_api_key(self):
        output = io.StringIO()
        with patch.dict("os.environ", {}, clear=True), patch.object(
            cli, "run_audit", return_value=type("Report", (), {"status": "clear"})()
        ) as run_audit, patch.object(cli, "format_report", return_value="clear"), redirect_stdout(output):
            exit_code = cli.main([".", "--changed-only"])

        self.assertEqual(exit_code, 0)
        run_audit.assert_called_once()
        self.assertEqual(output.getvalue(), "clear\n")

    def test_save_failure_is_reported_without_traceback(self):
        error_output = io.StringIO()
        with patch.dict("os.environ", {"TYPESAFE_API_KEY": "test"}, clear=True), patch.object(
            cli, "run_audit", return_value=object()
        ), patch.object(cli, "write_json", side_effect=OSError("disk full")), redirect_stderr(error_output):
            exit_code = cli.main([".", "--save", "result.json"])

        self.assertEqual(exit_code, 2)
        self.assertIn("ERROR: could not save report: disk full", error_output.getvalue())
        self.assertNotIn("Traceback", error_output.getvalue())

    def test_json_output_and_save_share_one_render_and_preserve_output_modes(self):
        data = {"overall": {"status": "review"}, "paths": ["日本語.py"], "usage": None}
        expected = json.dumps(data, ensure_ascii=False, indent=2)
        for save, as_json in ((True, True), (True, False), (False, True), (False, False)):
            with self.subTest(save=save, as_json=as_json), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "nested" / "report.json"
                report = Mock(status="review")
                report.to_dict.return_value = data
                args = [".", "--fail-on", "review"]
                if save:
                    args.extend(["--save", str(path)])
                if as_json:
                    args.append("--json")
                output = io.StringIO()
                with patch.object(cli, "run_audit", return_value=report), patch.object(
                    cli, "record_completed_audit"
                ), patch.object(cli, "format_report", return_value="text report"), patch.object(
                    reporting.json, "dumps", wraps=json.dumps
                ) as dumps, redirect_stdout(output):
                    exit_code = cli.main(args)

                self.assertEqual(exit_code, 1)
                self.assertEqual(report.to_dict.call_count, int(save or as_json))
                self.assertEqual(dumps.call_count, int(save or as_json))
                self.assertEqual(output.getvalue(), (expected if as_json else "text report") + "\n")
                self.assertEqual(path.exists(), save)
                if save:
                    self.assertEqual(path.read_text(encoding="utf-8"), expected)

    def test_combined_json_save_failure_never_prints_report(self):
        report = Mock(status="clear")
        report.to_dict.return_value = {"status": "clear"}
        output, errors = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "existing-directory"
            target.mkdir()
            with patch.object(cli, "run_audit", return_value=report), patch.object(
                cli, "record_completed_audit"
            ), redirect_stdout(output), redirect_stderr(errors):
                exit_code = cli.main([".", "--save", str(target), "--json"])

        self.assertEqual(exit_code, 2)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("ERROR: could not save report:", errors.getvalue())
        report.to_dict.assert_called_once_with()

    def test_runtime_dependency_failure_is_explicit_exit_two(self):
        error_output = io.StringIO()
        with patch.object(
            cli,
            "run_audit",
            side_effect=RuntimeDependencyError("kinotch-runtime missing"),
        ), redirect_stderr(error_output):
            exit_code = cli.main(["."])

        self.assertEqual(exit_code, 2)
        self.assertIn("DEPENDENCY_ERROR", error_output.getvalue())


    def test_base_ref_is_forwarded_with_changed_only(self):
        report = type("Report", (), {"status": "clear"})()
        with patch.object(cli, "run_audit", return_value=report) as run_audit, patch.object(
            cli, "format_report", return_value="clear"
        ), redirect_stdout(io.StringIO()):
            exit_code = cli.main([".", "--changed-only", "--base-ref", "base123"])
        self.assertEqual(exit_code, 0)
        self.assertTrue(run_audit.call_args.kwargs["changed_only"])
        self.assertEqual(run_audit.call_args.kwargs["base_ref"], "base123")

    def test_base_ref_without_changed_only_uses_existing_invalid_input_exit(self):
        error_output = io.StringIO()
        with patch.object(
            cli, "run_audit", side_effect=ValueError("base_ref requires changed_only=True")
        ), redirect_stderr(error_output):
            exit_code = cli.main([".", "--base-ref", "base123"])
        self.assertEqual(exit_code, 2)
        self.assertIn("base_ref requires changed_only=True", error_output.getvalue())

    def test_base_ref_help_explains_current_head_and_requirement(self):
        help_text = " ".join(cli._parser().format_help().split())
        self.assertIn("current HEAD", help_text)
        self.assertIn("requires --changed-only", help_text)

    def test_completed_audit_is_recorded_as_cli_surface(self):
        report = type("Report", (), {"status": "clear"})()
        with patch.object(cli, "run_audit", return_value=report), patch.object(
            cli, "record_completed_audit"
        ) as record, patch.object(cli, "format_report", return_value="clear"), redirect_stdout(io.StringIO()):
            exit_code = cli.main(["."])
        self.assertEqual(exit_code, 0)
        record.assert_called_once_with(report, surface="cli")

if __name__ == "__main__":
    unittest.main()
