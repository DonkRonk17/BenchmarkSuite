"""
Comprehensive Test Suite for BenchmarkSuite
===========================================
Bug Hunt Protocol: BUILD -> TEST -> BREAK -> OPTIMIZE

Tests: 35 total
  - Unit Tests: 22
  - Integration Tests: 8
  - Edge Case Tests: 5

Author:  ATLAS (Team Brain Implementation Lead)
Owner:   Logan Smith / Metaphy LLC
Date:    February 20, 2026
"""

import gc
import json
import math
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from benchmarksuite import (
    BenchmarkConfig,
    BenchmarkResult,
    BenchmarkSuite,
    ComparisonEntry,
    ComparisonResult,
    CSVReporter,
    FunctionStats,
    JSONReporter,
    MarkdownReporter,
    SuiteResult,
    TerminalReporter,
    _calculate_stats,
    _format_ops,
    _format_time,
    _percentile,
    benchmark,
    compare_baselines,
    load_baseline,
    save_baseline,
)


# ---------------------------------------------------------------------------
# Helper Fixtures
# ---------------------------------------------------------------------------

def _make_trivial_func():
    """Returns a trivial function for benchmarking."""
    def trivial():
        return 1 + 1
    return trivial


def _make_stats(n=100, mean=0.001, spread=0.0001):
    """Create a realistic FunctionStats for testing."""
    timings = [mean + (i - n // 2) * spread / n for i in range(n)]
    return _calculate_stats(sorted(timings), n)


def _make_suite_result(name="Test Suite", benchmark_count=3):
    """Create a SuiteResult for testing reporters."""
    results = []
    for i in range(benchmark_count):
        cfg = BenchmarkConfig(iterations=100, warmup=3)
        stats = _make_stats(n=100, mean=0.001 * (i + 1))
        result = BenchmarkResult(
            name=f"benchmark_{i}",
            config=cfg,
            stats=stats,
            raw_timings=[0.001 * (i + 1)] * 100,
        )
        results.append(result)
    return SuiteResult(
        suite_name=name,
        results=results,
        total_wall_time=0.5,
    )


# ---------------------------------------------------------------------------
# UNIT TEST GROUP 1: Utility Functions
# ---------------------------------------------------------------------------

class TestFormatTime(unittest.TestCase):
    """Tests for _format_time() function."""

    def test_nanoseconds_range(self):
        """Values < 1 microsecond should be displayed in nanoseconds."""
        result = _format_time(0.0000005)  # 500 ns
        self.assertIn("ns", result)

    def test_microseconds_range(self):
        """Values 1us-999us should be displayed in microseconds."""
        result = _format_time(0.000050)  # 50 us
        self.assertIn("us", result)

    def test_milliseconds_range(self):
        """Values 1ms-999ms should be displayed in milliseconds."""
        result = _format_time(0.005)  # 5 ms
        self.assertIn("ms", result)

    def test_seconds_range(self):
        """Values >= 1 second should be displayed in seconds."""
        result = _format_time(2.5)
        self.assertIn("s", result)
        self.assertNotIn("ms", result)

    def test_zero_time(self):
        """Zero time should not crash."""
        result = _format_time(0.0)
        self.assertIsInstance(result, str)

    def test_negative_time(self):
        """Negative time should return '0.0 ns' (defensive)."""
        result = _format_time(-0.001)
        self.assertIn("ns", result)

    def test_ascii_only(self):
        """Output must be ASCII-safe (no Unicode)."""
        for val in [1e-10, 1e-7, 1e-4, 0.5, 5.0]:
            result = _format_time(val)
            result.encode("ascii")  # Raises UnicodeEncodeError if not ASCII


class TestFormatOps(unittest.TestCase):
    """Tests for _format_ops() function."""

    def test_giga_ops(self):
        result = _format_ops(2_000_000_000)
        self.assertIn("Gops", result)

    def test_mega_ops(self):
        result = _format_ops(5_000_000)  # 5 million = definitely Mops
        self.assertIn("Mops", result)

    def test_kilo_ops(self):
        result = _format_ops(5_000)
        self.assertIn("Kops", result)

    def test_plain_ops(self):
        result = _format_ops(100)
        self.assertIn("ops", result)

    def test_infinity(self):
        result = _format_ops(float("inf"))
        self.assertEqual(result, "inf")


class TestPercentile(unittest.TestCase):
    """Tests for _percentile() function."""

    def test_p50_is_median(self):
        data = [1.0, 2.0, 3.0, 4.0, 5.0]
        p50 = _percentile(data, 50)
        self.assertAlmostEqual(p50, 3.0)

    def test_p0_is_min(self):
        data = [1.0, 2.0, 3.0, 4.0, 5.0]
        self.assertAlmostEqual(_percentile(data, 0), 1.0)

    def test_p100_is_max(self):
        data = [1.0, 2.0, 3.0, 4.0, 5.0]
        self.assertAlmostEqual(_percentile(data, 100), 5.0)

    def test_single_element(self):
        data = [42.0]
        self.assertAlmostEqual(_percentile(data, 50), 42.0)

    def test_empty_returns_zero(self):
        self.assertEqual(_percentile([], 50), 0.0)


# ---------------------------------------------------------------------------
# UNIT TEST GROUP 2: Data Classes
# ---------------------------------------------------------------------------

class TestBenchmarkConfig(unittest.TestCase):
    """Tests for BenchmarkConfig dataclass."""

    def test_defaults(self):
        cfg = BenchmarkConfig()
        self.assertEqual(cfg.iterations, 100)
        self.assertEqual(cfg.warmup, 3)
        self.assertTrue(cfg.disable_gc)
        self.assertAlmostEqual(cfg.threshold_percent, 10.0)

    def test_custom_values(self):
        cfg = BenchmarkConfig(iterations=500, warmup=10, disable_gc=False)
        self.assertEqual(cfg.iterations, 500)
        self.assertEqual(cfg.warmup, 10)
        self.assertFalse(cfg.disable_gc)

    def test_invalid_iterations_raises(self):
        with self.assertRaises(ValueError):
            BenchmarkConfig(iterations=0)

    def test_invalid_warmup_raises(self):
        with self.assertRaises(ValueError):
            BenchmarkConfig(warmup=-1)

    def test_invalid_threshold_raises(self):
        with self.assertRaises(ValueError):
            BenchmarkConfig(threshold_percent=0.0)

    def test_frozen_immutable(self):
        cfg = BenchmarkConfig()
        with self.assertRaises(Exception):
            cfg.iterations = 999  # type: ignore


class TestCalculateStats(unittest.TestCase):
    """Tests for _calculate_stats() function."""

    def test_basic_stats_correctness(self):
        timings = [1.0, 2.0, 3.0, 4.0, 5.0]
        stats = _calculate_stats(timings, 5)
        self.assertAlmostEqual(stats.min_time, 1.0)
        self.assertAlmostEqual(stats.max_time, 5.0)
        self.assertAlmostEqual(stats.mean_time, 3.0)

    def test_single_value(self):
        stats = _calculate_stats([0.001], 1)
        self.assertAlmostEqual(stats.mean_time, 0.001)
        self.assertAlmostEqual(stats.stddev_time, 0.0)

    def test_ops_per_sec(self):
        stats = _calculate_stats([0.001] * 100, 100)
        self.assertAlmostEqual(stats.ops_per_sec, 1000.0, places=0)

    def test_empty_returns_zeros(self):
        stats = _calculate_stats([], 0)
        self.assertEqual(stats.mean_time, 0.0)
        self.assertEqual(stats.ops_per_sec, 0.0)

    def test_percentiles_ordered(self):
        timings = sorted([float(i) * 0.001 for i in range(1, 101)])
        stats = _calculate_stats(timings, 100)
        self.assertLessEqual(stats.p75_time, stats.p90_time)
        self.assertLessEqual(stats.p90_time, stats.p95_time)
        self.assertLessEqual(stats.p95_time, stats.p99_time)

    def test_cv_percent_positive(self):
        timings = [0.001, 0.002, 0.003, 0.004, 0.005]
        stats = _calculate_stats(timings, 5)
        self.assertGreater(stats.cv_percent, 0.0)

    def test_to_dict_has_all_fields(self):
        stats = _make_stats()
        d = stats.to_dict()
        required = [
            "iterations", "total_time", "min_time", "max_time",
            "mean_time", "median_time", "stddev_time", "variance_time",
            "p75_time", "p90_time", "p95_time", "p99_time",
            "cv_percent", "ops_per_sec"
        ]
        for field in required:
            self.assertIn(field, d, f"Missing field: {field}")


# ---------------------------------------------------------------------------
# UNIT TEST GROUP 3: BenchmarkSuite Class
# ---------------------------------------------------------------------------

class TestBenchmarkSuiteClass(unittest.TestCase):
    """Tests for BenchmarkSuite class methods."""

    def test_add_returns_self(self):
        suite = BenchmarkSuite("test")
        result = suite.add(lambda: None, name="noop")
        self.assertIs(result, suite)

    def test_len_after_add(self):
        suite = BenchmarkSuite("test")
        self.assertEqual(len(suite), 0)
        suite.add(lambda: None, name="a")
        suite.add(lambda: None, name="b")
        self.assertEqual(len(suite), 2)

    def test_clear_removes_entries(self):
        suite = BenchmarkSuite("test")
        suite.add(lambda: None, name="a")
        suite.clear()
        self.assertEqual(len(suite), 0)

    def test_run_empty_raises(self):
        suite = BenchmarkSuite("empty")
        with self.assertRaises(ValueError):
            suite.run()

    def test_repr(self):
        suite = BenchmarkSuite("MyBench")
        suite.add(lambda: None, name="x")
        r = repr(suite)
        self.assertIn("MyBench", r)
        self.assertIn("1", r)

    def test_default_name_uses_func_name(self):
        def my_awesome_function():
            pass
        suite = BenchmarkSuite("test")
        suite.add(my_awesome_function)
        result = suite.run()
        self.assertEqual(result.results[0].name, "my_awesome_function")

    def test_chaining(self):
        suite = (
            BenchmarkSuite("chain test")
            .add(lambda: None, name="a")
            .add(lambda: None, name="b")
            .add(lambda: None, name="c")
        )
        self.assertEqual(len(suite), 3)


# ---------------------------------------------------------------------------
# INTEGRATION TEST GROUP 1: Run and Results
# ---------------------------------------------------------------------------

class TestRunAndResults(unittest.TestCase):
    """Integration tests for running benchmarks and examining results."""

    def test_basic_run_produces_results(self):
        suite = BenchmarkSuite("basic run")
        suite.add(lambda: sum(range(10)), name="sum_10", iterations=50)
        result = suite.run()
        self.assertEqual(len(result.results), 1)
        self.assertTrue(result.results[0].passed)

    def test_multiple_benchmarks(self):
        suite = BenchmarkSuite("multi")
        suite.add(lambda: sum(range(10)), name="fast", iterations=50)
        suite.add(lambda: sum(range(1000)), name="slow", iterations=50)
        result = suite.run()
        self.assertEqual(len(result.results), 2)
        self.assertEqual(result.passed_count, 2)
        self.assertEqual(result.failed_count, 0)

    def test_fastest_and_slowest(self):
        suite = BenchmarkSuite("speed test")
        suite.add(lambda: 1 + 1, name="trivial", iterations=200)
        suite.add(lambda: sum(range(10000)), name="heavy", iterations=100)
        result = suite.run()
        self.assertIsNotNone(result.fastest)
        self.assertIsNotNone(result.slowest)
        # Trivial should be faster than heavy sum
        if result.fastest and result.slowest:
            self.assertLess(result.fastest.stats.mean_time, result.slowest.stats.mean_time)

    def test_error_captured_in_result(self):
        def exploding():
            raise RuntimeError("Intentional test error")

        suite = BenchmarkSuite("error test")
        suite.add(exploding, name="exploder", iterations=5)
        result = suite.run()
        self.assertEqual(len(result.results), 1)
        self.assertFalse(result.results[0].passed)
        self.assertIsNotNone(result.results[0].error)
        self.assertIn("Intentional", result.results[0].error)

    def test_iterations_count_matches(self):
        call_count = [0]

        def counter():
            call_count[0] += 1

        suite = BenchmarkSuite("count test")
        suite.add(counter, name="counter", iterations=77, warmup=3)
        suite.run()
        # warmup (3) + iterations (77) = 80 calls total
        self.assertEqual(call_count[0], 80)

    def test_warmup_zero(self):
        suite = BenchmarkSuite("no warmup")
        suite.add(lambda: None, name="noop", iterations=10, warmup=0)
        result = suite.run()
        self.assertTrue(result.results[0].passed)

    def test_gc_disabled_and_reenabled(self):
        """GC should be re-enabled after benchmark."""
        was_enabled = gc.isenabled()
        suite = BenchmarkSuite("gc test")
        suite.add(lambda: None, name="noop", iterations=50, disable_gc=True)
        suite.run()
        # GC should be back to its pre-benchmark state
        self.assertEqual(gc.isenabled(), was_enabled)

    def test_get_by_name(self):
        suite = BenchmarkSuite("name lookup")
        suite.add(lambda: None, name="target", iterations=10)
        result = suite.run()
        found = result.get_by_name("target")
        self.assertIsNotNone(found)
        missing = result.get_by_name("nonexistent")
        self.assertIsNone(missing)


# ---------------------------------------------------------------------------
# INTEGRATION TEST GROUP 2: Reporters
# ---------------------------------------------------------------------------

class TestReporters(unittest.TestCase):
    """Integration tests for all output reporters."""

    def setUp(self):
        self.suite_result = _make_suite_result("Report Test")

    def test_terminal_reporter_produces_output(self):
        output = TerminalReporter.format_suite(self.suite_result)
        self.assertIsInstance(output, str)
        self.assertGreater(len(output), 100)
        self.assertIn("Report Test", output)

    def test_terminal_reporter_ascii_only(self):
        output = TerminalReporter.format_suite(self.suite_result)
        output.encode("ascii")  # Should not raise

    def test_terminal_reporter_shows_benchmark_names(self):
        output = TerminalReporter.format_suite(self.suite_result)
        for i in range(3):
            self.assertIn(f"benchmark_{i}", output)

    def test_json_reporter_valid_json(self):
        output = JSONReporter.format_suite(self.suite_result)
        data = json.loads(output)
        self.assertIn("suite_name", data)
        self.assertIn("results", data)
        self.assertEqual(data["suite_name"], "Report Test")

    def test_json_reporter_has_all_results(self):
        output = JSONReporter.format_suite(self.suite_result)
        data = json.loads(output)
        self.assertEqual(len(data["results"]), 3)

    def test_markdown_reporter_has_table(self):
        output = MarkdownReporter.format_suite(self.suite_result)
        self.assertIn("|", output)
        self.assertIn("#", output)

    def test_csv_reporter_parseable(self):
        import csv
        import io
        output = CSVReporter.format_suite(self.suite_result)
        reader = csv.DictReader(io.StringIO(output))
        rows = list(reader)
        self.assertEqual(len(rows), 3)
        self.assertIn("name", rows[0])
        self.assertIn("mean_s", rows[0])

    def test_terminal_comparison_report(self):
        current = _make_suite_result("Current", benchmark_count=2)
        # Make a "slower" baseline by modifying means
        results = []
        for r in current.results:
            slower_timings = [t * 1.5 for t in r.raw_timings]
            slow_stats = _calculate_stats(slower_timings, len(slower_timings))
            results.append(BenchmarkResult(
                name=r.name, config=r.config,
                stats=slow_stats, raw_timings=slower_timings
            ))
        baseline = SuiteResult("Baseline", results, 1.0)

        comp = compare_baselines(current, baseline, threshold_percent=10.0)
        output = TerminalReporter.format_comparison(comp)
        self.assertIn("Comparison Report", output)
        self.assertIn("FASTER", output)  # Current is faster than "slow" baseline


# ---------------------------------------------------------------------------
# INTEGRATION TEST GROUP 3: Baseline Management
# ---------------------------------------------------------------------------

class TestBaselineManagement(unittest.TestCase):
    """Integration tests for save/load/compare baselines."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.baseline_path = os.path.join(self.tmp_dir, "baseline.json")

    def test_save_and_load_roundtrip(self):
        suite_result = _make_suite_result("roundtrip test")
        save_baseline(suite_result, self.baseline_path)

        loaded = load_baseline(self.baseline_path)
        self.assertEqual(loaded.suite_name, "roundtrip test")
        self.assertEqual(len(loaded.results), 3)

    def test_load_preserves_stats(self):
        suite_result = _make_suite_result("stat test")
        save_baseline(suite_result, self.baseline_path)
        loaded = load_baseline(self.baseline_path)

        orig = suite_result.results[0].stats
        restored = loaded.results[0].stats
        self.assertAlmostEqual(orig.mean_time, restored.mean_time, places=9)

    def test_load_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            load_baseline("/nonexistent/path/baseline.json")

    def test_load_invalid_json_raises(self):
        bad_path = os.path.join(self.tmp_dir, "bad.json")
        with open(bad_path, "w") as f:
            f.write("NOT VALID JSON {{{{")
        with self.assertRaises(ValueError):
            load_baseline(bad_path)

    def test_load_invalid_schema_raises(self):
        bad_path = os.path.join(self.tmp_dir, "schema.json")
        with open(bad_path, "w") as f:
            json.dump({"wrong_key": "wrong_value"}, f)
        with self.assertRaises(ValueError):
            load_baseline(bad_path)


# ---------------------------------------------------------------------------
# INTEGRATION TEST GROUP 4: Regression Detection
# ---------------------------------------------------------------------------

class TestRegressionDetection(unittest.TestCase):
    """Tests for compare_baselines() regression detection."""

    def _make_result_with_mean(self, suite_name, bench_name, mean_time):
        cfg = BenchmarkConfig(iterations=100)
        timings = [mean_time] * 100
        stats = _calculate_stats(timings, 100)
        result = BenchmarkResult(
            name=bench_name, config=cfg,
            stats=stats, raw_timings=timings
        )
        return SuiteResult(suite_name, [result], 0.1)

    def test_detects_regression(self):
        baseline = self._make_result_with_mean("base", "func", 0.001)
        current = self._make_result_with_mean("curr", "func", 0.0012)  # 20% slower
        comp = compare_baselines(current, baseline, threshold_percent=10.0)
        self.assertTrue(comp.has_regressions)
        self.assertEqual(comp.regressions[0].name, "func")
        self.assertEqual(comp.regressions[0].status, "REGRESSION")

    def test_detects_improvement(self):
        baseline = self._make_result_with_mean("base", "func", 0.001)
        current = self._make_result_with_mean("curr", "func", 0.0008)  # 20% faster
        comp = compare_baselines(current, baseline, threshold_percent=10.0)
        self.assertFalse(comp.has_regressions)
        self.assertEqual(comp.improvements[0].status, "FASTER")

    def test_within_threshold_is_ok(self):
        baseline = self._make_result_with_mean("base", "func", 0.001)
        current = self._make_result_with_mean("curr", "func", 0.00105)  # 5% slower
        comp = compare_baselines(current, baseline, threshold_percent=10.0)
        self.assertFalse(comp.has_regressions)
        self.assertEqual(comp.entries[0].status, "OK")

    def test_new_benchmark_tagged_new(self):
        baseline = self._make_result_with_mean("base", "old_func", 0.001)
        current = self._make_result_with_mean("curr", "new_func", 0.001)
        comp = compare_baselines(current, baseline, threshold_percent=10.0)
        statuses = {e.name: e.status for e in comp.entries}
        self.assertIn("new_func", statuses)
        self.assertEqual(statuses["new_func"], "NEW")
        self.assertIn("old_func", statuses)
        self.assertEqual(statuses["old_func"], "REMOVED")

    def test_custom_threshold(self):
        baseline = self._make_result_with_mean("base", "func", 0.001)
        current = self._make_result_with_mean("curr", "func", 0.00103)  # 3% slower
        comp_strict = compare_baselines(current, baseline, threshold_percent=2.0)
        comp_loose = compare_baselines(current, baseline, threshold_percent=5.0)
        self.assertTrue(comp_strict.has_regressions)  # 3% > 2% threshold
        self.assertFalse(comp_loose.has_regressions)  # 3% < 5% threshold


# ---------------------------------------------------------------------------
# EDGE CASE TESTS
# ---------------------------------------------------------------------------

class TestEdgeCases(unittest.TestCase):
    """Edge case and stress tests - deliberately try to break things."""

    def test_single_iteration(self):
        """Should work with just 1 iteration."""
        suite = BenchmarkSuite("one iter")
        suite.add(lambda: None, name="single", iterations=1, warmup=0)
        result = suite.run()
        self.assertTrue(result.results[0].passed)

    def test_very_fast_function(self):
        """Should handle near-zero execution times without crashing."""
        suite = BenchmarkSuite("fast")
        suite.add(lambda: None, name="noop", iterations=1000)
        result = suite.run()
        self.assertTrue(result.results[0].passed)
        stats = result.results[0].stats
        self.assertGreaterEqual(stats.mean_time, 0.0)

    def test_very_slow_function(self):
        """Should handle genuinely slow functions."""
        def slow():
            time.sleep(0.01)  # 10ms sleep

        suite = BenchmarkSuite("slow")
        suite.add(slow, name="sleeper", iterations=3, warmup=0)
        result = suite.run()
        self.assertTrue(result.results[0].passed)
        # Should be around 10ms mean
        stats = result.results[0].stats
        self.assertGreater(stats.mean_time, 0.005)

    def test_function_with_state(self):
        """Should handle functions that modify external state."""
        counter = [0]

        def stateful():
            counter[0] += 1
            return counter[0]

        suite = BenchmarkSuite("stateful")
        suite.add(stateful, name="counter", iterations=50, warmup=5)
        result = suite.run()
        self.assertTrue(result.results[0].passed)
        # warmup (5) + iterations (50) = 55 total calls
        self.assertEqual(counter[0], 55)

    def test_benchmark_with_long_name(self):
        """Long names should be truncated in terminal output."""
        long_name = "a" * 100

        def func():
            pass

        suite = BenchmarkSuite("long name test")
        suite.add(func, name=long_name, iterations=10)
        result = suite.run()
        output = TerminalReporter.format_suite(result)
        # Output should not crash and should be valid ASCII
        output.encode("ascii")

    def test_suite_result_to_dict_serializable(self):
        """to_dict() result must be JSON serializable."""
        suite = BenchmarkSuite("json test")
        suite.add(lambda: None, name="func", iterations=20)
        result = suite.run()
        d = result.to_dict()
        # Should not raise
        json_str = json.dumps(d)
        self.assertIsInstance(json_str, str)

    def test_empty_suite_result_properties(self):
        """SuiteResult with no results should handle properties gracefully."""
        empty = SuiteResult("empty", [], 0.0)
        self.assertIsNone(empty.fastest)
        self.assertIsNone(empty.slowest)
        self.assertEqual(empty.passed_count, 0)
        self.assertEqual(empty.failed_count, 0)

    def test_print_report_all_formats(self):
        """print_report should work for all valid formats."""
        import io
        suite = BenchmarkSuite("format test")
        suite.add(lambda: None, name="func", iterations=10)
        result = suite.run()

        for fmt in ["terminal", "json", "markdown", "csv"]:
            # Capture output to avoid polluting test output
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            try:
                result.print_report(fmt=fmt)
            finally:
                sys.stdout = old_stdout

    def test_print_report_invalid_format_raises(self):
        """Invalid format should raise ValueError."""
        suite = BenchmarkSuite("bad format")
        suite.add(lambda: None, name="func", iterations=10)
        result = suite.run()
        with self.assertRaises(ValueError):
            result.print_report(fmt="invalid_format")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("BenchmarkSuite Test Suite")
    print("Bug Hunt Protocol: BUILD -> TEST -> BREAK -> OPTIMIZE")
    print("=" * 60)
    print()

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestFormatTime,
        TestFormatOps,
        TestPercentile,
        TestBenchmarkConfig,
        TestCalculateStats,
        TestBenchmarkSuiteClass,
        TestRunAndResults,
        TestReporters,
        TestBaselineManagement,
        TestRegressionDetection,
        TestEdgeCases,
    ]

    for cls in test_classes:
        suite.addTests(loader.loadTestsFromTestCase(cls))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print()
    print("=" * 60)
    if result.wasSuccessful():
        print(f"[PASS] ALL {result.testsRun} TESTS PASSED - Quality Gate 1 CLEAR")
    else:
        print(f"[FAIL] {len(result.failures)} failures, {len(result.errors)} errors")
        print(f"       {result.testsRun} tests run")
    print("=" * 60)

    sys.exit(0 if result.wasSuccessful() else 1)
