# BenchmarkSuite - Integration Examples
## Copy-Paste Code for Team Brain Integration

Built by ATLAS | February 20, 2026

---

## Example 1: ProfileScope + BenchmarkSuite Full Workflow

```python
"""
Complete performance engineering workflow:
1. Profile with ProfileScope (find WHERE)
2. Measure with BenchmarkSuite (measure HOW FAST)
3. Fix bottleneck
4. Prove improvement with comparison
"""
import subprocess
import sys
from pathlib import Path

BENCHMARKSUITE = str(Path(__file__).parent.parent / "BenchmarkSuite" / "benchmarksuite.py")
PROFILESCOPE   = str(Path(__file__).parent.parent / "ProfileScope" / "profilescope.py")

def full_performance_workflow(script_path: str):
    print("=== Step 1: Profile (find bottlenecks) ===")
    subprocess.run([sys.executable, PROFILESCOPE, "run", script_path])

    print("\n=== Step 2: Baseline Benchmark ===")
    subprocess.run([
        sys.executable, BENCHMARKSUITE, "run", script_path,
        "--iterations", "100",
        "--format", "json",
        "--output", "perf_before.json"
    ])

    print("\n[ACTION REQUIRED] Fix the bottleneck identified by ProfileScope")
    print("Then run this script again with --compare flag")

full_performance_workflow("my_algorithm.py")
```

---

## Example 2: Regression Guard Decorator

```python
"""
Use as a decorator to add performance regression detection to any function.
"""
import functools
import json
from pathlib import Path
from benchmarksuite import BenchmarkSuite, save_baseline, load_baseline, compare_baselines

def perf_guard(baseline_dir="./baselines", threshold=15.0, iterations=200):
    """
    Decorator that benchmarks a function and checks for regressions.
    First call: saves baseline.
    Subsequent calls: compares against baseline.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)

        # Run benchmark
        suite = BenchmarkSuite(f"PerfGuard: {func.__name__}")
        suite.add(lambda: func(), name=func.__name__, iterations=iterations)
        current = suite.run()

        baseline_path = Path(baseline_dir) / f"{func.__name__}_baseline.json"
        baseline_path.parent.mkdir(exist_ok=True)

        if not baseline_path.exists():
            save_baseline(current, str(baseline_path))
            print(f"[PerfGuard] Baseline saved for {func.__name__}")
        else:
            baseline = load_baseline(str(baseline_path))
            comp = compare_baselines(current, baseline, threshold)
            if comp.has_regressions:
                print(f"[PerfGuard WARNING] {func.__name__} regression detected!")

        return wrapper
    return decorator

# Usage:
@perf_guard(threshold=10.0, iterations=500)
def my_critical_function():
    return sorted(range(10000))
```

---

## Example 3: BatchRunner-Compatible JSON Output

```python
"""
Generate BatchRunner-compatible task configuration for benchmark suite.
"""
import json
from pathlib import Path

def generate_batch_config(scripts: list, output_dir: str = "./bench_results"):
    """Generate a BatchRunner JSON config for a list of scripts to benchmark."""
    tasks = []
    bench_tool = "C:/Users/logan/OneDrive/Documents/AutoProjects/BenchmarkSuite/benchmarksuite.py"

    for script in scripts:
        name = Path(script).stem
        tasks.append({
            "name": f"Benchmark {name}",
            "cmd": (f"python {bench_tool} run {script} "
                    f"--iterations 100 --format json "
                    f"--output {output_dir}/{name}_results.json"),
            "timeout": 300,
        })

    # Add comparison tasks (compare each to baseline)
    for script in scripts:
        name = Path(script).stem
        tasks.append({
            "name": f"Regression Check {name}",
            "cmd": (f"python {bench_tool} compare "
                    f"{output_dir}/{name}_results.json "
                    f"{output_dir}/{name}_baseline.json "
                    f"--threshold 10"),
            "fail_on_error": True,
        })

    config = {"suite_name": "Daily Benchmark Suite", "tasks": tasks}
    with open("benchmark_batch.json", "w") as f:
        json.dump(config, f, indent=2)
    print("Generated benchmark_batch.json")
    return config

# Usage:
generate_batch_config(["core_algo.py", "db_layer.py", "api_handler.py"])
```

---

## Example 4: Performance Dashboard Data Collector

```python
"""
Collect performance metrics across all tools for a dashboard.
"""
import json
from datetime import datetime
from pathlib import Path
from benchmarksuite import BenchmarkSuite, JSONReporter

TOOLS_DIR = Path("C:/Users/logan/OneDrive/Documents/AutoProjects")
DASHBOARD_OUTPUT = Path("D:/BEACON_HQ/PERF_DASHBOARD.json")

def collect_tool_benchmarks():
    """Benchmark key functions in major Team Brain tools."""
    dashboard_data = {
        "collected_at": datetime.now().isoformat(),
        "tools": {}
    }

    # Add benchmarks for each tool's critical path
    benchmarks = {
        "SynapseLink": ("SynapseLink", lambda: None),  # placeholder
        # Add real functions here
    }

    for tool_name, (module, func) in benchmarks.items():
        suite = BenchmarkSuite(f"Dashboard: {tool_name}")
        suite.add(func, name=tool_name, iterations=100)
        result = suite.run()

        if result.fastest:
            stats = result.fastest.stats
            dashboard_data["tools"][tool_name] = {
                "mean_ms": stats.mean_time * 1000,
                "p99_ms": stats.p99_time * 1000,
                "ops_per_sec": stats.ops_per_sec,
                "cv_percent": stats.cv_percent,
            }

    DASHBOARD_OUTPUT.parent.mkdir(exist_ok=True)
    with open(DASHBOARD_OUTPUT, "w") as f:
        json.dump(dashboard_data, f, indent=2)

    print(f"Dashboard data saved: {DASHBOARD_OUTPUT}")
    return dashboard_data
```

---

## Example 5: SynapseLink Notification After Benchmark

```python
"""
Send benchmark results to Team Brain via SynapseLink.
"""
import json
from benchmarksuite import BenchmarkSuite, TerminalReporter

def benchmark_and_notify(func, name, iterations=200):
    """Run benchmark and send results to Synapse."""
    suite = BenchmarkSuite(f"Benchmark: {name}")
    suite.add(func, name=name, iterations=iterations)
    results = suite.run()

    stats = results.fastest.stats if results.fastest else None
    if stats:
        msg = (
            f"BenchmarkSuite Result for {name}: "
            f"Mean={stats.mean_time*1000:.2f}ms, "
            f"P99={stats.p99_time*1000:.2f}ms, "
            f"Ops/sec={stats.ops_per_sec:.0f}"
        )
    else:
        msg = f"BenchmarkSuite: All benchmarks failed for {name}"

    # Send to Synapse (ATLAS outbox)
    try:
        with open("D:/BEACON_HQ/bch_outbox_Cursor_Atlas.txt", "w", encoding="utf-8") as f:
            f.write(f"{msg} @logan")
        print("Notified via BCH")
    except Exception:
        pass  # BCH not required for benchmark to work

    results.print_report()
    return results
```

---

## Example 6: Memory-Aware Benchmarking Pattern

```python
"""
Benchmark while also tracking memory usage (using tracemalloc from stdlib).
"""
import tracemalloc
from benchmarksuite import BenchmarkSuite, FunctionStats, BenchmarkResult, SuiteResult, _calculate_stats

def memory_benchmark(func, name: str, iterations: int = 100):
    """Run a function and measure both time AND memory allocation."""
    # Time benchmark (BenchmarkSuite standard)
    suite = BenchmarkSuite(f"Memory + Time: {name}")
    suite.add(func, name=name, iterations=iterations)
    time_result = suite.run()

    # Memory measurement
    tracemalloc.start()
    func()
    snapshot = tracemalloc.take_snapshot()
    tracemalloc.stop()

    top_stats = snapshot.statistics('lineno')
    total_memory_kb = sum(stat.size for stat in top_stats) / 1024

    # Print combined report
    time_result.print_report()
    print(f"Memory Allocation: {total_memory_kb:.1f} KB (single call)")

    return time_result, total_memory_kb

# Usage:
result, mem_kb = memory_benchmark(
    lambda: [x**2 for x in range(10000)],
    name="list_comprehension",
    iterations=500,
)
```

---

## Example 7: Continuous Performance Monitoring

```python
"""
Monitor performance of a function over multiple runs across different days.
Log results to a time-series file for trend analysis.
"""
import json
from datetime import datetime
from pathlib import Path
from benchmarksuite import BenchmarkSuite

HISTORY_FILE = Path("D:/BEACON_HQ/perf_history.json")

def record_performance(func, name: str, iterations: int = 100):
    """Record performance measurement to time-series history."""
    suite = BenchmarkSuite(f"Monitor: {name}")
    suite.add(func, name=name, iterations=iterations)
    results = suite.run()

    if not results.fastest:
        return

    stats = results.fastest.stats
    entry = {
        "timestamp": datetime.now().isoformat(),
        "name": name,
        "mean_ms": stats.mean_time * 1000,
        "median_ms": stats.median_time * 1000,
        "p95_ms": stats.p95_time * 1000,
        "p99_ms": stats.p99_time * 1000,
        "ops_per_sec": stats.ops_per_sec,
        "cv_percent": stats.cv_percent,
    }

    # Load existing history
    history = []
    if HISTORY_FILE.exists():
        with open(HISTORY_FILE) as f:
            history = json.load(f)

    history.append(entry)

    # Save updated history
    HISTORY_FILE.parent.mkdir(exist_ok=True)
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)

    print(f"Recorded: {name} @ {entry['mean_ms']:.2f}ms (history: {len(history)} entries)")
    return entry
```

---

## Example 8: Unittest Integration for Performance Testing

```python
"""
Integrate BenchmarkSuite into unittest for performance-as-a-test pattern.
"""
import unittest
from benchmarksuite import BenchmarkSuite, save_baseline, load_baseline, compare_baselines

class PerformanceTestCase(unittest.TestCase):
    """Base class for performance tests with BenchmarkSuite."""

    BASELINE_DIR = "./test_baselines"
    REGRESSION_THRESHOLD = 20.0  # 20% slower = fail

    def assertPerformance(self, func, name: str, max_mean_ms: float = None,
                          iterations: int = 200):
        """Assert function performance meets requirements."""
        suite = BenchmarkSuite(f"PerfTest: {name}")
        suite.add(func, name=name, iterations=iterations)
        result = suite.run()

        self.assertTrue(result.fastest is not None, f"Benchmark {name} failed to run")

        # Absolute performance check
        if max_mean_ms is not None:
            mean_ms = result.fastest.stats.mean_time * 1000
            self.assertLess(
                mean_ms, max_mean_ms,
                f"{name} mean {mean_ms:.2f}ms exceeds budget {max_mean_ms}ms"
            )

    def assertNoRegression(self, func, name: str, baseline_file: str = None,
                           iterations: int = 200):
        """Assert no performance regression vs saved baseline."""
        import os
        baseline_path = baseline_file or f"{self.BASELINE_DIR}/{name}_baseline.json"

        suite = BenchmarkSuite(f"RegressionTest: {name}")
        suite.add(func, name=name, iterations=iterations)
        current = suite.run()

        if not os.path.exists(baseline_path):
            save_baseline(current, baseline_path)
            return  # First run, skip comparison

        baseline = load_baseline(baseline_path)
        comp = compare_baselines(current, baseline, self.REGRESSION_THRESHOLD)

        if comp.has_regressions:
            regs = comp.regressions
            self.fail(
                f"Performance regression: {regs[0].name} is "
                f"{regs[0].delta_percent:+.1f}% slower than baseline"
            )


class MyAlgorithmPerformanceTests(PerformanceTestCase):
    """Example usage of PerformanceTestCase."""

    def test_sort_performance_budget(self):
        """Sort 1000 items must complete in under 1ms on average."""
        self.assertPerformance(
            lambda: sorted(range(1000, 0, -1)),
            name="sort_1000",
            max_mean_ms=1.0,
            iterations=500,
        )

    def test_sort_no_regression(self):
        """Sort must not regress vs saved baseline."""
        self.assertNoRegression(
            lambda: sorted(range(1000, 0, -1)),
            name="sort_1000",
        )
```

---

## Example 9: CSV Export for Excel/Google Sheets Analysis

```python
"""
Export benchmark results to CSV for spreadsheet trend analysis.
"""
from benchmarksuite import BenchmarkSuite, CSVReporter
from pathlib import Path

def export_to_csv(functions: dict, output_path: str, iterations: int = 200):
    """
    Benchmark multiple functions and export to CSV.

    Args:
        functions: {name: callable} dict
        output_path: CSV file path
        iterations: iterations per function
    """
    suite = BenchmarkSuite("CSV Export")
    for name, func in functions.items():
        suite.add(func, name=name, iterations=iterations)

    results = suite.run()
    csv_content = CSVReporter.format_suite(results)

    output = Path(output_path)
    output.parent.mkdir(exist_ok=True)
    with open(output, "w", newline="", encoding="utf-8") as f:
        f.write(csv_content)

    print(f"CSV exported to: {output_path}")
    print(f"Open in Excel/Google Sheets for trend analysis")
    return results

# Usage:
export_to_csv(
    functions={
        "md5_hash":    lambda: __import__("hashlib").md5(b"data").hexdigest(),
        "sha1_hash":   lambda: __import__("hashlib").sha1(b"data").hexdigest(),
        "sha256_hash": lambda: __import__("hashlib").sha256(b"data").hexdigest(),
    },
    output_path="hash_benchmarks.csv",
    iterations=1000,
)
```

---

## Example 10: Full Build Protocol Performance Validation

```python
"""
Phase 5 performance validation for Team Brain Build Protocol.
Include this in your BUILD_REPORT.md metrics section.
"""
from benchmarksuite import BenchmarkSuite, _format_time, _format_ops

def build_protocol_perf_check(tool_module, critical_functions: dict):
    """
    Run performance validation as part of Build Protocol Phase 5.

    Args:
        tool_module: The module being benchmarked
        critical_functions: {display_name: callable} dict of key functions

    Returns:
        dict: Performance metrics for BUILD_REPORT.md
    """
    print("=== Build Protocol Phase 5: Performance Validation ===\n")

    suite = BenchmarkSuite(f"Build Protocol: {tool_module.__name__ if hasattr(tool_module, '__name__') else 'Tool'}")

    for name, func in critical_functions.items():
        suite.add(func, name=name, iterations=300)

    results = suite.run(verbose=True)
    results.print_report()

    # Build report metrics
    metrics = {
        "performance_validated": results.failed_count == 0,
        "benchmarks": {}
    }

    for r in results.results:
        if r.passed:
            metrics["benchmarks"][r.name] = {
                "mean": _format_time(r.stats.mean_time),
                "p99": _format_time(r.stats.p99_time),
                "throughput": _format_ops(r.stats.ops_per_sec),
                "cv_pct": f"{r.stats.cv_percent:.1f}%",
            }

    print("\n=== Performance Metrics for BUILD_REPORT.md ===")
    for name, m in metrics["benchmarks"].items():
        print(f"  {name}: mean={m['mean']}, P99={m['p99']}, {m['throughput']}")

    return metrics
```

---

*INTEGRATION_EXAMPLES.md - Created by ATLAS | February 20, 2026*  
*10 integration patterns with copy-paste code for immediate use.*  
*For the Maximum Benefit of Life. One World. One Family. One Love.*
