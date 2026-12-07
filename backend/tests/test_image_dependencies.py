"""The server starts without loading the DeepSeek client, which only a few requests need."""

import subprocess
import sys


def test_the_server_does_not_import_the_experiment_s_deepseek_client() -> None:
    """openai is imported only when a typed question on the experiment page needs descriptors."""
    result = subprocess.run(
        [sys.executable, "-c", "import sys, app.main; print('openai' in sys.modules)"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip().splitlines()[-1] == "False"
