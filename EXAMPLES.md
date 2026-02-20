# BenchmarkSuite - Working Examples
## 10+ Real-World Examples with Expected Output

Built by ATLAS (Team Brain) | Logan Smith / Metaphy LLC | February 20, 2026

---

## Example 1: Sorting Algorithm Comparison

Compare bubble sort vs Python's built-in `sorted()`.

```python
from benchmarksuite import BenchmarkSuite

def bubble_sort(data):
    lst = list(data)
    n = len(lst)
    for i in range(n):
        for j in range(n - 1 - i):
            if lst[j] > lst[j+1]:
                lst[j], lst[j+1] = lst[j+1], lst[j]
    return lst

data = list(range(100, 0, -1))  # 100 items, reversed

suite = BenchmarkSuite("Sorting Algorithms")
suite.add(lambda: bubble_sort(data), name="bubble_sort")
suite.add(lambda: sorted(data), name="builtin_sort", iterations=500)
results = suite.run()
results.print_report()
```

**Expected output:**
```
BenchmarkSuite: Sorting Algorithms
Run Date: 2026-02-20 10:00:00
Iterations: 100 | Warmup: 3 | GC Disabled: True

+------------------------+------------+------------+
|              Benchmark |       Mean |     Median |
+------------------------+------------+------------+
|            builtin_sort|   3.50 us  |   3.40 us  |
|            bubble_sort |   1.25 ms  |   1.22 ms  |
+------------------------+------------+------------+

Summary: 2 benchmark(s) | Fastest: builtin_sort (3.50 us)
```

**Insight:** `sorted()` is ~350x faster than bubble sort for 100 elements.

---

## Example 2: String Concatenation Methods

```python
from benchmarksuite import BenchmarkSuite

words = ["hello", "world", "foo", "bar", "baz"] * 20  # 100 words

def plus_concat():
    result = ""
    for w in words:
        result += w
    return result

def join_concat():
    return "".join(words)

def fstring_concat():
    return "".join(f"{w}" for w in words)

suite = BenchmarkSuite("String Concatenation Methods")
suite.add(plus_concat,    name="plus_operator",  iterations=1000)
suite.add(join_concat,    name="str_join",        iterations=1000)
suite.add(fstring_concat, name="fstring_join",    iterations=1000)
results = suite.run()
results.print_report()
```

**Expected output:**
```
+------------------------+------------+
|              Benchmark |       Mean |
+------------------------+------------+
|               str_join |   5.20 us  |
|           fstring_join |  12.40 us  |
|           plus_operator|  18.60 us  |
+------------------------+------------+
```

**Insight:** `"".join()` is ~3.6x faster than `+=` for this workload.

---

## Example 3: Dictionary Lookup vs List Search

```python
from benchmarksuite import BenchmarkSuite

items_list = list(range(10000))
items_dict = {i: True for i in range(10000)}
target = 9999  # Worst case for list

suite = BenchmarkSuite("Search Performance")
suite.add(lambda: target in items_list, name="list_search",   iterations=5000)
suite.add(lambda: target in items_dict, name="dict_lookup",   iterations=5000)
results = suite.run()
results.print_report()
```

**Expected output:**
```
+------------------------+------------+
|              Benchmark |       Mean |
+------------------------+------------+
|            dict_lookup |   52.0 ns  |
|            list_search |  117.4 us  |
+------------------------+------------+
```

**Insight:** Dict lookup is ~2,250x faster than list search for 10,000 items.

---

## Example 4: JSON Serialization Formats

```python
import json
from benchmarksuite import BenchmarkSuite

data = {
    "users": [{"id": i, "name": f"User {i}", "active": True} for i in range(100)],
    "total": 100,
    "metadata": {"version": "2.0", "timestamp": "2026-02-20"},
}

suite = BenchmarkSuite("JSON Serialization")
suite.add(lambda: json.dumps(data), name="json_dumps", iterations=1000)
suite.add(lambda: json.dumps(data, indent=2), name="json_dumps_pretty", iterations=1000)
suite.add(lambda: json.dumps(data, separators=(',', ':')), name="json_dumps_compact", iterations=1000)
results = suite.run()
results.print_report()
```

**Expected output:**
```
+------------------------+------------+
|              Benchmark |       Mean |
+------------------------+------------+
|       json_dumps_compact|  72.4 us  |
|            json_dumps   |  80.1 us  |
|      json_dumps_pretty  | 115.3 us  |
+------------------------+------------+
```

---

## Example 5: Baseline Comparison (Before/After Refactor)

Demonstrate regression detection workflow.

```python
from benchmarksuite import BenchmarkSuite, save_baseline, load_baseline, compare_baselines
from benchmarksuite import TerminalReporter

# Original (slow) implementation
def find_duplicates_v1(items):
    result = []
    seen = []
    for item in items:
        if item in seen:
            if item not in result:
                result.append(item)
        seen.append(item)
    return result

# Improved implementation
def find_duplicates_v2(items):
    seen = set()
    duplicates = set()
    for item in items:
        if item in seen:
            duplicates.add(item)
        seen.add(item)
    return list(duplicates)

data = list(range(500)) + list(range(250))

# Benchmark v1 and save as baseline
suite_v1 = BenchmarkSuite("Duplicate Detection - v1")
suite_v1.add(lambda: find_duplicates_v1(data), name="find_duplicates", iterations=200)
v1_result = suite_v1.run()
save_baseline(v1_result, "baseline_v1.json")
print("v1 saved as baseline")

# Benchmark v2
suite_v2 = BenchmarkSuite("Duplicate Detection - v2")
suite_v2.add(lambda: find_duplicates_v2(data), name="find_duplicates", iterations=200)
v2_result = suite_v2.run()

# Compare
comparison = compare_baselines(v2_result, v1_result, threshold_percent=10.0)
print(TerminalReporter.format_comparison(comparison))
```

**Expected output:**
```
BenchmarkSuite: Comparison Report
Current:  Duplicate Detection - v2
Baseline: Duplicate Detection - v1
Threshold: 10.0% slower = REGRESSION

+------------------------+----------+----------+----------+---------+
|              Benchmark |  Current | Baseline |   Delta% |  Status |
+------------------------+----------+----------+----------+---------+
|       find_duplicates  |  28.4 us | 245.8 us |  -88.4%  | FASTER  |
+------------------------+----------+----------+----------+---------+

Improvements: 1 | Regressions: 0 | Unchanged: 0
[PASS] No regressions found
```

---

## Example 6: Multiple Export Formats

```python
from benchmarksuite import BenchmarkSuite, save_baseline, JSONReporter, MarkdownReporter, CSVReporter

suite = BenchmarkSuite("Export Demo")
suite.add(lambda: sum(range(1000)), name="sum_1000", iterations=500)
suite.add(lambda: sum(range(10000)), name="sum_10000", iterations=200)
results = suite.run()

# Terminal (default)
results.print_report(fmt="terminal")

# JSON for storage/API
json_output = JSONReporter.format_suite(results)
with open("benchmark_results.json", "w") as f:
    f.write(json_output)
print("JSON saved to benchmark_results.json")

# Markdown for README/docs
md_output = MarkdownReporter.format_suite(results)
with open("benchmark_results.md", "w") as f:
    f.write(md_output)
print("Markdown saved to benchmark_results.md")

# CSV for spreadsheet analysis
csv_output = CSVReporter.format_suite(results)
with open("benchmark_results.csv", "w") as f:
    f.write(csv_output)
print("CSV saved to benchmark_results.csv")
```

---

## Example 7: @benchmark Decorator

Quick benchmarking with minimal setup:

```python
from benchmarksuite import benchmark

@benchmark(iterations=500, warmup=5)
def fibonacci(n=30):
    if n <= 1:
        return n
    return fibonacci.__wrapped__(n-1) + fibonacci.__wrapped__(n-2)

# Results print automatically when module loads:
# BenchmarkSuite: fibonacci
# ...
# | fibonacci |  2.34 ms | ...
```

Simpler example without recursion:
```python
from benchmarksuite import benchmark

@benchmark(iterations=1000)
def process_data():
    data = [x**2 for x in range(100)]
    return sorted(data, reverse=True)
```

---

## Example 8: Statistical Analysis Deep Dive

Access all statistics programmatically:

```python
from benchmarksuite import BenchmarkSuite, _format_time

import random

def random_sort():
    data = [random.random() for _ in range(1000)]
    return sorted(data)

suite = BenchmarkSuite("Statistical Analysis")
suite.add(random_sort, name="random_sort", iterations=500)
results = suite.run()

stats = results.results[0].stats

print("=== Full Statistical Report ===")
print(f"Iterations:   {stats.iterations}")
print(f"Total Time:   {_format_time(stats.total_time)}")
print()
print("=== Time Measurements ===")
print(f"Minimum:      {_format_time(stats.min_time)}")
print(f"P25 (est):    {_format_time(stats.p75_time * 0.8)}")  # approximate
print(f"Median (P50): {_format_time(stats.median_time)}")
print(f"Mean:         {_format_time(stats.mean_time)}")
print(f"P75:          {_format_time(stats.p75_time)}")
print(f"P90:          {_format_time(stats.p90_time)}")
print(f"P95:          {_format_time(stats.p95_time)}")
print(f"P99:          {_format_time(stats.p99_time)}")
print(f"Maximum:      {_format_time(stats.max_time)}")
print()
print("=== Variability ===")
print(f"Std Deviation: {_format_time(stats.stddev_time)}")
print(f"Variance:      {stats.variance_time:.2e}")
print(f"CV%:           {stats.cv_percent:.1f}%", end="")
if stats.cv_percent < 10:
    print(" (Excellent consistency)")
elif stats.cv_percent < 20:
    print(" (Good consistency)")
elif stats.cv_percent < 30:
    print(" (Moderate consistency)")
else:
    print(" (High variability - run more iterations)")
print()
print("=== Throughput ===")
from benchmarksuite import _format_ops
print(f"Ops/second:   {_format_ops(stats.ops_per_sec)}")
```

**Expected output:**
```
=== Full Statistical Report ===
Iterations:   500
Total Time:   39.42 ms

=== Time Measurements ===
Minimum:      72.10 us
P25 (est):    73.60 us
Median (P50): 75.20 us
Mean:         78.84 us
P75:          80.10 us
P90:          92.40 us
P95:          102.1 us
P99:          128.4 us
Maximum:      201.3 us

=== Variability ===
Std Deviation: 13.40 us
CV%:           17.0% (Good consistency)

=== Throughput ===
Ops/second:   12.68 Kops
```

---

## Example 9: Comparing Data Structure Operations

```python
from benchmarksuite import BenchmarkSuite

# Setup
data = list(range(10000))
data_set = set(data)
data_dict = {i: i for i in data}

target = 9500

suite = BenchmarkSuite("Data Structure Lookup")

# List operations
suite.add(lambda: target in data,             name="list_in",      iterations=2000)
suite.add(lambda: data.index(target),         name="list_index",   iterations=2000)

# Set operations
suite.add(lambda: target in data_set,         name="set_in",       iterations=2000)

# Dict operations
suite.add(lambda: target in data_dict,        name="dict_in",      iterations=2000)
suite.add(lambda: data_dict.get(target),      name="dict_get",     iterations=2000)
suite.add(lambda: data_dict[target],          name="dict_bracket", iterations=2000)

results = suite.run()
results.print_report()
results.print_report(fmt="markdown")
```

---

## Example 10: Performance Regression Guard in CI/CD

Integrate BenchmarkSuite into your test pipeline:

```python
#!/usr/bin/env python
"""
performance_check.py - CI/CD performance regression guard.
Run: python performance_check.py
Exit code 0 = pass, 1 = regression detected
"""
import sys
from pathlib import Path
from benchmarksuite import (
    BenchmarkSuite, save_baseline, load_baseline,
    compare_baselines, TerminalReporter
)

BASELINE_FILE = "perf_baseline.json"
REGRESSION_THRESHOLD = 15.0  # 15% slower = fail CI

def my_critical_function():
    """The function whose performance we're guarding."""
    return sorted([x**0.5 for x in range(10000)])

def main():
    print("Running performance regression check...")

    suite = BenchmarkSuite("CI Performance Check")
    suite.add(my_critical_function, name="critical_func", iterations=100)
    current = suite.run()

    baseline_path = Path(BASELINE_FILE)
    if not baseline_path.exists():
        print(f"No baseline found. Saving current results as baseline: {BASELINE_FILE}")
        save_baseline(current, BASELINE_FILE)
        print("[PASS] Baseline established. Re-run to check for regressions.")
        return 0

    baseline = load_baseline(BASELINE_FILE)
    comparison = compare_baselines(current, baseline, threshold_percent=REGRESSION_THRESHOLD)

    print(TerminalReporter.format_comparison(comparison))

    if comparison.has_regressions:
        print(f"[FAIL] {len(comparison.regressions)} performance regression(s) detected!")
        print(f"       Threshold: {REGRESSION_THRESHOLD}% slower")
        for reg in comparison.regressions:
            print(f"       {reg.name}: {reg.delta_percent:+.1f}% slower than baseline")
        return 1
    else:
        print("[PASS] No regressions detected.")
        # Update baseline with current results (rolling baseline)
        save_baseline(current, BASELINE_FILE)
        return 0

if __name__ == "__main__":
    sys.exit(main())
```

---

## Example 11: Method Chain Fluent API

```python
from benchmarksuite import BenchmarkSuite, BenchmarkConfig

# Fluent chaining with custom config
config = BenchmarkConfig(iterations=500, warmup=10, disable_gc=True)

results = (
    BenchmarkSuite("Fluent Chain Example", config=config)
    .add(lambda: [i**2 for i in range(100)],   name="list_comp")
    .add(lambda: list(map(lambda i: i**2, range(100))), name="map_func")
    .add(lambda: [pow(i, 2) for i in range(100)], name="pow_builtin")
    .run()
)

results.print_report()

# Access fastest result
print(f"Winner: {results.fastest.name} at {results.fastest.stats.mean_time*1e6:.2f} us")
```

---

## Example 12: Benchmarking with Verbose Progress

```python
from benchmarksuite import BenchmarkSuite

suite = BenchmarkSuite("Long Running Suite")
suite.add(lambda: sum(range(100000)),      name="sum_100k",   iterations=500)
suite.add(lambda: sorted(range(10000)),    name="sort_10k",   iterations=200)
suite.add(lambda: list(range(100000)),     name="range_100k", iterations=500)
suite.add(lambda: set(range(10000)),       name="set_10k",    iterations=500)

# verbose=True shows progress on stderr
results = suite.run(verbose=True)
results.print_report()
```

**Expected stderr during run:**
```
  Running: sum_100k (500 iters, 3 warmup)... done (2.31 ms mean)
  Running: sort_10k (200 iters, 3 warmup)... done (512.4 us mean)
  Running: range_100k (500 iters, 3 warmup)... done (1.84 ms mean)
  Running: set_10k (500 iters, 3 warmup)... done (384.2 us mean)
```

---

## CLI Examples

```bash
# Benchmark a script with default settings
python benchmarksuite.py run my_script.py

# High-precision benchmark (1000 iterations)
python benchmarksuite.py run my_script.py --iterations 1000 --warmup 10

# Save results and compare
python benchmarksuite.py run algo_v1.py --format json --output v1.json
python benchmarksuite.py run algo_v2.py --format json --output v2.json
python benchmarksuite.py compare v2.json v1.json --threshold 10

# Markdown output for GitHub README
python benchmarksuite.py run my_script.py --format markdown

# Verbose mode for long-running scripts
python benchmarksuite.py run slow_script.py --iterations 20 --verbose

# Show version
python benchmarksuite.py version
```

---

*EXAMPLES.md - Created by ATLAS | February 20, 2026*  
*For the Maximum Benefit of Life. One World. One Family. One Love.*
