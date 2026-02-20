# BenchmarkSuite

**Zero-Dependency Python Performance Benchmarking with Statistical Analysis**

> Measure once, measure well. ProfileScope tells you WHERE time is spent.  
> BenchmarkSuite tells you HOW FAST your code runs.

---

[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](requirements.txt)
[![Tests](https://img.shields.io/badge/tests-72%2F72%20passing-brightgreen.svg)](test_benchmarksuite.py)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Built by ATLAS](https://img.shields.io/badge/built%20by-ATLAS%20Team%20Brain-purple.svg)](https://github.com/DonkRonk17)

---

## What Is BenchmarkSuite?

BenchmarkSuite is a professional Python benchmarking tool that gives you **precise performance
measurements with full statistical rigor** — all from Python's standard library.

### The Problem It Solves

Most developers measure performance like this:

```python
import time
start = time.time()
my_function()
print(f"Took: {time.time() - start:.3f}s")
```

This is wrong. One measurement tells you almost nothing about real performance:

- Was the CPU busy with something else?
- Did garbage collection run mid-call?
- Was the cache warm or cold?
- Was that 5ms run typical, or was it an outlier?

**BenchmarkSuite runs your code N times, warms up the execution environment,
disables garbage collection during measurement, and gives you the full picture:**
min, max, mean, median, standard deviation, and percentiles (p50/p75/p90/p95/p99).

### Perfect Complement to ProfileScope

| Tool | Answers | When to Use |
|------|---------|-------------|
| **ProfileScope** | WHERE is time being spent? | Find bottlenecks in your call graph |
| **BenchmarkSuite** | HOW FAST is this code? | Measure absolute performance and detect regressions |

**Workflow:** Profile first to find bottlenecks → Fix them → Benchmark to prove improvement

---

## Quick Start

### Installation

No installation required! BenchmarkSuite uses only Python's standard library.

```bash
# Clone the repository
git clone https://github.com/DonkRonk17/BenchmarkSuite.git
cd BenchmarkSuite

# Verify it works
python benchmarksuite.py version
```

### 30-Second Example

```python
from benchmarksuite import BenchmarkSuite

def bubble_sort(data):
    lst = list(data)
    for i in range(len(lst)):
        for j in range(len(lst) - 1):
            if lst[j] > lst[j+1]:
                lst[j], lst[j+1] = lst[j+1], lst[j]
    return lst

def builtin_sort(data):
    return sorted(data)

data = list(range(100, 0, -1))  # Reversed list

suite = BenchmarkSuite("Sorting Comparison")
suite.add(lambda: bubble_sort(data), name="bubble_sort")
suite.add(lambda: builtin_sort(data), name="builtin_sort")

results = suite.run()
results.print_report()
```

**Output:**

```
BenchmarkSuite: Sorting Comparison
Run Date: 2026-02-20 10:30:00
Iterations: 100 | Warmup: 3 | GC Disabled: True

+------------------------+------------+------------+------------+------------+------------+---------+--------------+
|              Benchmark |       Mean |     Median |    Std Dev |        P95 |        P99 |     CV% |      Ops/sec |
+------------------------+------------+------------+------------+------------+------------+---------+--------------+
|            builtin_sort|   3.12 us  |   3.00 us  |   0.45 us  |   4.00 us  |   5.10 us  |  14.4%  |   320.5 Kops |
|            bubble_sort |   1.24 ms  |   1.20 ms  |   0.08 ms  |   1.38 ms  |   1.55 ms  |   6.5%  |   806.5 ops  |
+------------------------+------------+------------+------------+------------+------------+---------+--------------+

Summary: 2 benchmark(s) | Wall time: 12.4 ms | Fastest: builtin_sort (3.12 us) | Slowest: bubble_sort (1.24 ms)
```

**builtin_sort is ~398x faster than bubble_sort** — and now you have the data to prove it.

---

## Installation Options

### Option 1: Direct Use (Recommended)
Copy `benchmarksuite.py` to your project. No pip install needed.

```bash
cp path/to/BenchmarkSuite/benchmarksuite.py your_project/
```

### Option 2: Install from Source
```bash
git clone https://github.com/DonkRonk17/BenchmarkSuite.git
cd BenchmarkSuite
pip install -e .
```

### Option 3: PYTHONPATH
```bash
export PYTHONPATH="$PYTHONPATH:/path/to/BenchmarkSuite"
# On Windows PowerShell:
$env:PYTHONPATH += ";C:\path\to\BenchmarkSuite"
```

---

## Python API Reference

### BenchmarkSuite Class

The main orchestrator for running collections of benchmarks.

```python
class BenchmarkSuite:
    def __init__(self, name: str = "BenchmarkSuite",
                 config: Optional[BenchmarkConfig] = None)
```

#### Constructor Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `name` | str | "BenchmarkSuite" | Display name for this suite |
| `config` | BenchmarkConfig | None | Default config (uses BenchmarkConfig defaults if None) |

#### Methods

##### `add(func, name=None, iterations=None, warmup=None, disable_gc=None)`

Add a callable to the suite.

```python
suite = BenchmarkSuite("My Suite")
suite.add(my_function)                          # Use all defaults
suite.add(my_function, name="custom_name")      # Custom display name
suite.add(my_function, iterations=1000)          # Override iterations
suite.add(my_function, warmup=10)               # Override warmup
suite.add(my_function, disable_gc=False)        # Allow GC during measurement
```

Returns `self` for method chaining:
```python
suite = (BenchmarkSuite("Chained")
    .add(func_a, name="a")
    .add(func_b, name="b")
    .add(func_c, name="c"))
```

##### `add_script(script_path, args=None, name=None, iterations=None, warmup=None)`

Add a Python script as a benchmark (runs as subprocess).

```python
suite.add_script("my_script.py")
suite.add_script("my_script.py", args=["--size", "1000"])
suite.add_script("my_script.py", name="my_script", iterations=50)
```

##### `run(verbose=False)`

Execute all registered benchmarks and return a `SuiteResult`.

```python
results = suite.run()            # Silent run
results = suite.run(verbose=True)  # Shows progress
```

##### `clear()`

Remove all registered benchmarks. Returns `self`.

### BenchmarkConfig

Configuration for a benchmark run (frozen dataclass — immutable).

```python
config = BenchmarkConfig(
    iterations=100,         # Measurement iterations (default: 100)
    warmup=3,               # Warmup iterations, not measured (default: 3)
    disable_gc=True,        # Disable GC during measurement (default: True)
    threshold_percent=10.0, # Regression threshold for comparison (default: 10.0)
)
```

### SuiteResult

The result object returned by `suite.run()`.

```python
result = suite.run()

# Properties
result.suite_name          # str: suite name
result.results             # List[BenchmarkResult]: all benchmark results
result.total_wall_time     # float: wall-clock time for the entire run
result.passed_count        # int: number of successful benchmarks
result.failed_count        # int: number of failed benchmarks
result.fastest             # Optional[BenchmarkResult]: fastest benchmark
result.slowest             # Optional[BenchmarkResult]: slowest benchmark
result.run_date            # str: ISO timestamp

# Methods
result.get_by_name("func_name")     # Find specific result by name
result.print_report()               # Print terminal table
result.print_report(fmt="json")     # Print as JSON
result.print_report(fmt="markdown") # Print as Markdown
result.print_report(fmt="csv")      # Print as CSV
result.to_dict()                    # Convert to dict (JSON serializable)
```

### BenchmarkResult

Result for a single benchmark.

```python
result.name          # str: benchmark name
result.config        # BenchmarkConfig: configuration used
result.stats         # FunctionStats: statistical summary
result.raw_timings   # List[float]: all timing measurements in seconds
result.error         # Optional[str]: error message if benchmark failed
result.passed        # bool: True if no error
result.timestamp     # str: ISO timestamp
```

### FunctionStats

Statistical summary (frozen dataclass).

```python
stats.iterations     # int: number of measurements
stats.total_time     # float: sum of all measurements
stats.min_time       # float: fastest measurement
stats.max_time       # float: slowest measurement
stats.mean_time      # float: arithmetic mean
stats.median_time    # float: 50th percentile
stats.stddev_time    # float: standard deviation
stats.variance_time  # float: variance
stats.p75_time       # float: 75th percentile
stats.p90_time       # float: 90th percentile
stats.p95_time       # float: 95th percentile
stats.p99_time       # float: 99th percentile
stats.cv_percent     # float: coefficient of variation (stddev/mean * 100)
stats.ops_per_sec    # float: operations per second (1/mean)
stats.to_dict()      # dict: all stats as JSON-serializable dict
```

---

## Baseline Comparison

Save results as a baseline and detect performance regressions over time.

```python
from benchmarksuite import BenchmarkSuite, save_baseline, load_baseline, compare_baselines

# Run your benchmarks
suite = BenchmarkSuite("My App Benchmarks")
suite.add(my_critical_function, name="core", iterations=500)
result = suite.run()

# Save as baseline
save_baseline(result, "baseline.json")

# Later, after making changes to your code...
new_result = suite.run()

# Compare
comparison = compare_baselines(new_result, result, threshold_percent=10.0)

# Check for regressions
if comparison.has_regressions:
    print(f"WARNING: {len(comparison.regressions)} performance regression(s) detected!")
    for reg in comparison.regressions:
        print(f"  {reg.name}: {reg.delta_percent:+.1f}% slower")

# Print comparison table
from benchmarksuite import TerminalReporter
print(TerminalReporter.format_comparison(comparison))
```

**Comparison Status Values:**

| Status | Meaning |
|--------|---------|
| `REGRESSION` | Current is >threshold% slower than baseline |
| `FASTER` | Current is >1% faster than baseline |
| `OK` | Within acceptable range |
| `NEW` | Benchmark exists in current but not baseline |
| `REMOVED` | Benchmark exists in baseline but not current |
| `ERROR` | Benchmark failed during current run |

---

## @benchmark Decorator

For quick one-off benchmarking with minimal code:

```python
from benchmarksuite import benchmark

@benchmark(iterations=1000)
def my_algorithm():
    return sorted(range(1000))

# Results are automatically printed when the module loads
```

---

## Output Formats

### Terminal (Default)

Beautiful ASCII tables — works in any terminal, no Unicode issues:

```
+------------------------+------------+------------+------------+
|              Benchmark |       Mean |     Median |    Std Dev |
+------------------------+------------+------------+------------+
|             my_function|   1.24 ms  |   1.20 ms  |   0.08 ms  |
+------------------------+------------+------------+------------+
```

### JSON

```python
result.print_report(fmt="json")
# Outputs: {"suite_name": "...", "results": [...], "metadata": {...}}
```

### Markdown

```python
result.print_report(fmt="markdown")
# Outputs markdown table for documentation
```

### CSV

```python
result.print_report(fmt="csv")
# Outputs CSV for spreadsheet analysis
```

---

## CLI Reference

### `benchmarksuite run`

Benchmark a Python script file:

```bash
# Basic usage
benchmarksuite run my_script.py

# More iterations for better accuracy
benchmarksuite run my_script.py --iterations 500

# With warmup
benchmarksuite run my_script.py --iterations 200 --warmup 10

# Save results for comparison
benchmarksuite run my_script.py --save-baseline baseline.json

# JSON output
benchmarksuite run my_script.py --format json --output results.json

# Show progress
benchmarksuite run my_script.py --verbose
```

**Options:**

| Option | Default | Description |
|--------|---------|-------------|
| `--iterations N` | 100 | Measurement iterations |
| `--warmup N` | 3 | Warmup iterations |
| `--format FORMAT` | terminal | Output format (terminal/json/markdown/csv) |
| `--output FILE` | stdout | Save output to file |
| `--save-baseline FILE` | None | Save as baseline JSON |
| `--no-gc-disable` | False | Allow GC during measurement |
| `--verbose` | False | Show progress |
| `--name NAME` | script filename | Override benchmark display name |

### `benchmarksuite compare`

Compare two JSON result files:

```bash
# Basic comparison
benchmarksuite compare current.json baseline.json

# Strict threshold (5% = regression)
benchmarksuite compare current.json baseline.json --threshold 5

# Don't fail on regression (for reporting only)
benchmarksuite compare current.json baseline.json --no-fail

# Markdown output for CI reports
benchmarksuite compare current.json baseline.json --format markdown
```

**Exit Codes:**
- `0`: Success, no regressions
- `1`: Regressions found (when `--no-fail` not set)
- `2`: Error (file not found, invalid JSON, etc.)

### `benchmarksuite version`

```bash
benchmarksuite version
# BenchmarkSuite 1.0.0
# Built by: ATLAS (Team Brain Implementation Lead)
# Owner: Logan Smith / Metaphy LLC
```

---

## Statistical Concepts

### Why Statistical Analysis Matters

A single timing measurement is almost meaningless. Consider:

- CPU scheduler preempts your process at an inconvenient time
- Garbage collector runs unexpectedly
- Memory cache is cold on first run
- OS is busy with background tasks

BenchmarkSuite addresses this by:

1. **Warm-up phase**: Runs the function N times without measuring to warm up caches
2. **GC disabled**: Disables garbage collection during measurement to prevent GC pauses
3. **Multiple iterations**: Runs N times and computes statistics
4. **High-resolution timer**: Uses `time.perf_counter()` (nanosecond resolution)

### Reading the Statistics

| Stat | What It Tells You |
|------|------------------|
| **Mean** | Average execution time — your baseline number |
| **Median** | Middle value — less affected by outliers than mean |
| **Std Dev** | Consistency — low = stable, high = variable |
| **P95** | 95% of runs complete within this time — useful for SLA planning |
| **P99** | 99% of runs complete within this time — worst-case planning |
| **CV%** | Coefficient of variation — stddev/mean*100. <10% = very consistent, >30% = noisy |
| **Ops/sec** | Throughput — how many times per second you can run this |

### Choosing Iteration Count

| Function Speed | Recommended Iterations |
|---------------|------------------------|
| < 1 microsecond | 10,000+ |
| 1-100 microseconds | 1,000+ |
| 100us - 10ms | 100-1,000 |
| 10ms - 1 second | 10-100 |
| > 1 second | 3-10 |

---

## Integration with Team Brain Tools

### With ProfileScope (#75)

```bash
# Step 1: Profile to find WHERE time is spent
python profilescope.py run my_script.py

# Step 2: Benchmark to measure HOW FAST it is
python benchmarksuite.py run my_script.py

# Step 3: Fix the bottleneck ProfileScope identified

# Step 4: Benchmark again to prove improvement
python benchmarksuite.py run my_script.py --save-baseline after_fix.json
python benchmarksuite.py compare after_fix.json before_fix.json
```

### With TestRunner (#73)

```bash
# Tests first: prove correctness
python test_runner.py run tests/

# Then benchmarks: prove performance
python benchmarksuite.py run my_algorithm.py --iterations 1000
```

### With BatchRunner (#42)

```bash
# Run benchmark suite as part of a batch
python batch_runner.py run benchmarks.json
```

Where `benchmarks.json` includes:
```json
{
  "tasks": [
    {"cmd": "python benchmarksuite.py run algo_v1.py --format json --output v1.json"},
    {"cmd": "python benchmarksuite.py run algo_v2.py --format json --output v2.json"},
    {"cmd": "python benchmarksuite.py compare v2.json v1.json"}
  ]
}
```

---

## CI/CD Integration

### GitHub Actions

```yaml
- name: Run Benchmarks
  run: python benchmarksuite.py run performance_critical.py --save-baseline new.json

- name: Regression Check
  run: python benchmarksuite.py compare new.json baseline.json --threshold 10
  # Exit code 1 if any benchmark is >10% slower
```

### Pre-commit Hook

```bash
#!/bin/bash
python benchmarksuite.py compare current_results.json saved_baseline.json --threshold 15
if [ $? -eq 1 ]; then
  echo "Performance regression detected! Check benchmarks before committing."
  exit 1
fi
```

---

## Common Patterns

### Pattern 1: Benchmark Before/After a Refactor

```python
from benchmarksuite import BenchmarkSuite, save_baseline, compare_baselines

def old_implementation(data):
    # Old code
    result = []
    for item in data:
        if item not in result:
            result.append(item)
    return result

# Benchmark old version first
suite = BenchmarkSuite("Dedup Benchmarks")
data = list(range(100)) + list(range(50))
suite.add(lambda: old_implementation(data), name="old_dedup", iterations=1000)
baseline = suite.run()
save_baseline(baseline, "baseline_before_refactor.json")

# Now implement the new version
def new_implementation(data):
    return list(dict.fromkeys(data))  # Preserves order, much faster

# Benchmark new version
suite.clear()
suite.add(lambda: new_implementation(data), name="new_dedup", iterations=1000)
new_results = suite.run()

# This won't match names (old_dedup vs new_dedup) - compare directly
for r in new_results.results:
    print(f"{r.name}: {r.stats.mean_time*1e6:.2f} us mean")
```

### Pattern 2: A/B Testing Two Algorithms

```python
from benchmarksuite import BenchmarkSuite

import hashlib

data = b"Hello, World!" * 1000

suite = BenchmarkSuite("Hash Algorithm Comparison")
suite.add(lambda: hashlib.md5(data).hexdigest(), name="md5")
suite.add(lambda: hashlib.sha1(data).hexdigest(), name="sha1")
suite.add(lambda: hashlib.sha256(data).hexdigest(), name="sha256")
suite.add(lambda: hashlib.sha512(data).hexdigest(), name="sha512")

results = suite.run(verbose=True)
results.print_report()

# Export for documentation
results.print_report(fmt="markdown")
```

### Pattern 3: Regression Guard in Tests

```python
import unittest
from benchmarksuite import BenchmarkSuite, save_baseline, load_baseline, compare_baselines

class PerformanceTests(unittest.TestCase):
    BASELINE_FILE = "performance_baseline.json"
    REGRESSION_THRESHOLD = 15.0  # 15% slower = fail

    def test_core_function_performance(self):
        suite = BenchmarkSuite("Core Function")
        suite.add(my_core_function, name="core", iterations=500)
        result = suite.run()

        try:
            baseline = load_baseline(self.BASELINE_FILE)
            comparison = compare_baselines(result, baseline, self.REGRESSION_THRESHOLD)
            if comparison.has_regressions:
                regressions = comparison.regressions
                msg = f"Performance regression: {regressions[0].name} is {regressions[0].delta_percent:+.1f}%"
                self.fail(msg)
        except FileNotFoundError:
            # First run: save as baseline
            save_baseline(result, self.BASELINE_FILE)
```

### Pattern 4: JSON Output for Dashboards

```python
from benchmarksuite import BenchmarkSuite, JSONReporter
import json

suite = BenchmarkSuite("Daily Performance Check")
suite.add(database_query, name="db_query", iterations=100)
suite.add(cache_lookup, name="cache_lookup", iterations=1000)
suite.add(api_call_mock, name="api_call", iterations=50)

results = suite.run()

# Save JSON for a dashboard
with open("perf_results.json", "w") as f:
    f.write(JSONReporter.format_suite(results))

print("Performance results saved to perf_results.json")
```

---

## Troubleshooting

### "Results are very inconsistent (high CV%)"

High coefficient of variation (>30%) means your results are noisy.

Solutions:
1. Increase iterations (`--iterations 1000`)
2. Close background applications
3. Use median instead of mean for analysis
4. Ensure your function has deterministic input

### "Benchmarks are slower than expected"

If you're benchmarking sub-microsecond operations:
- The `time.perf_counter()` call itself has overhead (~100ns on most systems)
- Use higher iteration counts to amortize overhead
- Consider benchmarking a batch operation (e.g., 1000 calls per iteration)

### "Script benchmark takes very long"

Script mode runs a subprocess per iteration, which includes Python startup time.
For script-level benchmarks, use fewer iterations (10-50) and accept lower precision.

### "GC disable warning"

If you need GC active during benchmarking (e.g., testing GC behavior):
```python
suite.add(my_func, name="with_gc", disable_gc=False)
# Or via CLI:
# benchmarksuite run script.py --no-gc-disable
```

---

## Requirements

- **Python:** 3.8+
- **Dependencies:** None (stdlib only)
- **OS:** Windows, macOS, Linux
- **Memory:** Minimal (proportional to iterations × data size)

---

## Credits

**Built by:** ATLAS (Team Brain Implementation Lead)  
**Owner:** Logan Smith / Metaphy LLC  
**Team:** Team Brain AI Collective  
**Date:** February 20, 2026  
**Tool #76** in the Team Brain ToolForge Arsenal

> "Build something extremely useful, that is easy to use, solves a common problem,
> and has clear instructions on how to implement, install and use."
>
> — The Holy Grail Ethos, Team Brain

---

## License

MIT License — See [LICENSE](LICENSE) for full terms.  
Free to use, modify, and distribute.

---

## Related Tools

| Tool | Purpose | Relationship |
|------|---------|--------------|
| [ProfileScope](https://github.com/DonkRonk17/ProfileScope) | Python profiler | Where time is spent → use before benchmarking |
| [CodeMetrics](https://github.com/DonkRonk17/CodeMetrics) | Code complexity | Complexity context for benchmarks |
| [TestRunner](https://github.com/DonkRonk17/TestRunner) | Test runner | Proves correctness before benchmarking |
| [BatchRunner](https://github.com/DonkRonk17/BatchRunner) | Batch execution | Runs benchmark suites as batch jobs |
| [ChangeLog](https://github.com/DonkRonk17/ChangeLog) | Change tracking | Log performance improvements |

---

*For the Maximum Benefit of Life. One World. One Family. One Love.*
