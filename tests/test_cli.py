"""
Command line interface: license filter.
"""

import json

from typer.testing import CliRunner

from uim.cli import app

runner = CliRunner()


def test_metrics_marks_and_filters_restricted_metrics():
    listing = runner.invoke(app, ["metrics"]).output.splitlines()
    marked = {line.split()[0] for line in listing if "no commercial use" in line}
    assert {"m9", "m10", "m18", "m20", "m30"} <= marked
    result = runner.invoke(app, ["metrics", "--commercial-only", "--json"])
    assert result.exit_code == 0, result.output
    ids = set(json.loads(result.output))
    assert "m1" in ids and not ids & marked


def test_evaluate_and_batch_refuse_restricted_metrics(tmp_path):
    shot = tmp_path / "shot.png"
    shot.write_bytes(b"")
    evaluate = runner.invoke(app, ["evaluate", str(shot), "-m", "m9", "--commercial-only"])
    assert evaluate.exit_code == 1
    assert "m9" in evaluate.output
    batch = runner.invoke(app, ["batch", str(tmp_path), "-m", "m9", "--commercial-only"])
    assert batch.exit_code == 1
    assert "m9" in batch.output
