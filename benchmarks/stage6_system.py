"""Discover and run the entire unittest suite, recording each case."""
import argparse
from pathlib import Path
from time import perf_counter
import unittest

from benchmarks.stage6_environment import environment
from benchmarks.stage6_search import write_csv, write_json


class RecordingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def startTest(self, test):
        self.started = perf_counter()
        self.records.append({"test": test.id(), "status": "passed"})
        super().startTest(test)

    def stopTest(self, test):
        self.records[-1]["seconds"] = perf_counter() - self.started
        super().stopTest(test)

    def addError(self, test, error):
        self.records[-1]["status"] = "error"
        super().addError(test, error)

    def addFailure(self, test, error):
        self.records[-1]["status"] = "failed"
        super().addFailure(test, error)

    def addSkip(self, test, reason):
        self.records[-1]["status"] = "skipped"
        super().addSkip(test, reason)

    def addExpectedFailure(self, test, error):
        self.records[-1]["status"] = "expected_failure"
        super().addExpectedFailure(test, error)

    def addUnexpectedSuccess(self, test):
        self.records[-1]["status"] = "unexpected_success"
        super().addUnexpectedSuccess(test)

    def addSubTest(self, test, subtest, error):
        if error is not None:
            self.records[-1]["status"] = "failed"
        super().addSubTest(test, subtest, error)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    suite = unittest.defaultTestLoader.discover("tests")
    env = environment()
    start = perf_counter()
    result = unittest.TextTestRunner(verbosity=2, resultclass=RecordingResult).run(suite)
    elapsed = perf_counter() - start
    args.output.mkdir(parents=True, exist_ok=True)
    summary = {status: sum(row["status"] == status for row in result.records)
               for status in ("passed", "failed", "error", "skipped", "expected_failure", "unexpected_success")}
    write_json(args.output / "system_tests.json", {"environment": env, "seconds": elapsed,
               "tests_run": result.testsRun, "successful": result.wasSuccessful(),
               "summary": summary, "results": result.records})
    if result.records:
        write_csv(args.output / "system_tests.csv", result.records)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
