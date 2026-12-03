"""Collect the testing metrics of docs/testing/README.md, and draw the charts.

Run from the repository root:

    uv run --no-project --with matplotlib python docs/testing/collect_metrics.py

It needs `gh` signed in (for the CI history) and `git`. It writes CSV files and
PNG charts to docs/testing/metrics/. With `--offline` it skips GitHub and
draws the charts from the CSV files already there.
"""

import csv
import json
import statistics
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

REPO = "eugene-chekan/libra"
OUT = Path(__file__).parent / "metrics"
BRANCH = "origin/dev"
TREND_DATES = [
    "2026-09-15",
    "2026-10-01",
    "2026-10-15",
    "2026-11-01",
    "2026-11-15",
    "2026-12-01",
    "2026-12-04",
]
JOBS = ["lint-and-test", "client", "e2e", "docker"]


def gh(path: str) -> dict:
    """Call the GitHub REST API through `gh`.

    Args:
        path: The API path, with its query.

    Returns:
        The decoded JSON answer.
    """
    out = subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True)
    return json.loads(out.stdout)


def git(*args: str) -> str:
    """Run git and return its output."""
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def when(stamp: str) -> datetime:
    """Parse a GitHub timestamp."""
    return datetime.fromisoformat(stamp)


def fetch_ci() -> None:
    """Write every run of the CI workflow, and its jobs, to two CSV files."""
    runs, page = [], 1
    while True:
        batch = gh(f"repos/{REPO}/actions/workflows/ci.yml/runs?per_page=100&page={page}")
        runs += batch["workflow_runs"]
        if len(runs) >= batch["total_count"] or not batch["workflow_runs"]:
            break
        page += 1
    with open(OUT / "ci-runs.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["run", "created", "conclusion", "event", "branch", "title"])
        for r in runs:
            w.writerow(
                [r["id"], r["created_at"], r["conclusion"], r["event"], r["head_branch"], r["display_title"]]
            )
    with open(OUT / "ci-jobs.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["run", "job", "conclusion", "seconds"])
        for r in runs:
            for j in gh(f"repos/{REPO}/actions/runs/{r['id']}/jobs?per_page=50")["jobs"]:
                if j["completed_at"] and j["started_at"]:
                    seconds = (when(j["completed_at"]) - when(j["started_at"])).total_seconds()
                    w.writerow([r["id"], j["name"], j["conclusion"], int(seconds)])


def count_tests(commit: str) -> tuple[int, int, int]:
    """Count the test functions at one commit: pytest, Vitest, Playwright."""

    def grep(pattern: str, *paths: str) -> int:
        out = subprocess.run(
            ["git", "grep", "-h", "-E", pattern, commit, "--", *paths],
            check=False,
            capture_output=True,
            text=True,
        ).stdout
        return len(out.splitlines())

    return (
        grep(r"^\s*(async )?def test_", "backend/tests/*.py"),
        grep(r"^\s*(it|test)(\.each\([^)]*\))?\(", "web/src/*.test.ts", "web/src/*.test.tsx"),
        grep(r"^\s*test\(", "web/e2e/*.spec.ts"),
    )


def fetch_trend() -> None:
    """Write the number of tests on the dev branch at each date of TREND_DATES."""
    with open(OUT / "test-trend.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "commit", "pytest", "vitest", "playwright"])
        for day in TREND_DATES:
            commit = git("rev-list", "-1", "--first-parent", f"--before={day}", BRANCH).strip()
            if commit:
                w.writerow([day, commit[:7], *count_tests(commit)])


def read(name: str) -> list[dict]:
    """Read one of the CSV files."""
    with open(OUT / name, newline="") as f:
        return list(csv.DictReader(f))


def draw() -> None:
    """Draw the three charts, and write the monthly summary."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    runs = read("ci-runs.csv")
    months = sorted({r["created"][:7] for r in runs})
    passed = [sum(r["created"][:7] == m and r["conclusion"] == "success" for r in runs) for m in months]
    failed = [sum(r["created"][:7] == m and r["conclusion"] == "failure" for r in runs) for m in months]

    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.bar(months, passed, label="passed", color="#4c8c4a")
    ax.bar(months, failed, bottom=passed, label="failed", color="#c0392b")
    for i, (p, x) in enumerate(zip(passed, failed, strict=True)):
        ax.text(i, p + x + 1, f"{100 * p / (p + x):.0f}%", ha="center", fontsize=9)
    ax.set_title("CI runs per month, and the share that passed")
    ax.set_ylabel("runs")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "ci-runs.png", dpi=150)

    month_of = {r["run"]: r["created"][:7] for r in runs}
    seconds = defaultdict(list)
    for j in read("ci-jobs.csv"):
        if j["conclusion"] == "success" and j["job"] in JOBS:
            seconds[(j["job"], month_of[j["run"]])].append(int(j["seconds"]))
    fig, ax = plt.subplots(figsize=(7, 3.5))
    for job in JOBS:
        xs = [m for m in months if seconds[(job, m)]]
        ax.plot(xs, [statistics.median(seconds[(job, m)]) / 60 for m in xs], marker="o", label=job)
    ax.set_title("Median time of a passing CI job, per month")
    ax.set_ylabel("minutes")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "ci-job-time.png", dpi=150)

    trend = read("test-trend.csv")
    fig, ax = plt.subplots(figsize=(7, 3.5))
    for key in ["pytest", "vitest", "playwright"]:
        ax.plot([t["date"] for t in trend], [int(t[key]) for t in trend], marker="o", label=key)
    ax.set_title("Test functions on the dev branch")
    ax.set_ylabel("tests")
    ax.tick_params(axis="x", rotation=30)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "test-trend.png", dpi=150)

    with open(OUT / "ci-monthly.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["month", "runs", "failed", "pass_rate", *[f"{j}_median_s" for j in JOBS]])
        for m, p, x in zip(months, passed, failed, strict=True):
            medians = [int(statistics.median(seconds[(j, m)])) if seconds[(j, m)] else "" for j in JOBS]
            w.writerow([m, p + x, x, f"{p / (p + x):.3f}", *medians])


def main() -> None:
    """Collect, then draw."""
    OUT.mkdir(exist_ok=True)
    if "--offline" not in sys.argv:
        git("fetch", "--quiet", "origin", "dev")
        fetch_ci()
        fetch_trend()
    draw()


if __name__ == "__main__":
    main()
