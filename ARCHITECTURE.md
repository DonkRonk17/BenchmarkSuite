# ARCHITECTURE: BenchmarkSuite
## ATLAS ToolForge Session - February 20, 2026

---

## 1. OVERVIEW

BenchmarkSuite is a zero-dependency Python CLI tool and library for precise performance
benchmarking with statistical analysis, baseline comparison, and beautiful terminal output.

**Core Principle:** Measure once, measure well. Statistical rigor over single-run guesses.

---

## 2. MODULE STRUCTURE

```
benchmarksuite.py (single-file architecture)
|
+-- Data Classes (frozen dataclasses for immutability)
|   +-- BenchmarkConfig      # Configuration for a single benchmark run
|   +-- FunctionStats        # Statistics for a single measured function/script
|   +-- BenchmarkResult      # Complete result for one benchmark
|   +-- SuiteResult          # Aggregated results from a BenchmarkSuite run
|   +-- ComparisonResult     # Result of comparing two runs (regression check)
|
+-- Core Engine
|   +-- _format_time()       # Convert seconds to human-readable (ns/us/ms/s)
|   +-- _run_timed()         # Execute callable N times, return raw timings
|   +-- _calculate_stats()   # Calculate all statistics from raw timings
|   +-- _disable_gc()        # Context manager: temporarily disable GC
|
+-- BenchmarkSuite Class      # Main orchestrator
|   +-- __init__()            # Initialize with name, config
|   +-- add()                 # Add a callable to the suite
|   +-- run()                 # Execute all benchmarks, return SuiteResult
|   +-- _run_one()            # Run a single benchmark
|
+-- Reporters
|   +-- TerminalReporter      # ASCII table output to stdout
|   +-- JSONReporter          # JSON file/string output
|   +-- MarkdownReporter      # Markdown table output
|   +-- CSVReporter           # CSV output for spreadsheets
|
+-- Baseline Management
|   +-- save_baseline()       # Save SuiteResult to JSON baseline file
|   +-- load_baseline()       # Load baseline from JSON file
|   +-- compare_baselines()   # Compare two SuiteResults, return ComparisonResult
|
+-- Decorators
|   +-- benchmark()           # @benchmark decorator for easy function timing
|
+-- CLI (main())
    +-- run subcommand        # Benchmark a script file
    +-- compare subcommand    # Compare two JSON result files
    +-- version subcommand    # Show version info
```

---

## 3. DATA FLOW

### Flow A: Function Benchmarking (API)

```
User calls suite.add(func, name="my_func", iterations=1000, warmup=5)
    |
    v
suite.run()
    |
    +-- For each registered function:
    |   +-- _disable_gc() context manager
    |   +-- Warm-up: call func warmup times (NOT measured)
    |   +-- Measurement: call func iterations times using time.perf_counter()
    |   +-- raw_timings = [t1, t2, t3, ...t_n]
    |   +-- _calculate_stats(raw_timings) -> FunctionStats
    |   +-- BenchmarkResult(name, config, stats)
    |
    +-- SuiteResult(name, results, total_time, metadata)
    |
    v
Reporter.format(suite_result) -> string output
```

### Flow B: Script Benchmarking (CLI)

```
benchmarksuite run script.py --iterations 100 --warmup 5 --format json
    |
    v
CLI parser extracts: script_path, iterations, warmup, format, output
    |
    v
BenchmarkSuite("CLI") with BenchmarkConfig
    |
    v
suite.add_script(script_path) -- wraps subprocess.run in a callable
    |
    v
suite.run() --> same flow as Function Benchmarking above
    |
    v
Reporter selected by --format flag
Reporter.output() -> stdout or file
```

### Flow C: Baseline Comparison (CLI)

```
benchmarksuite compare current.json baseline.json --threshold 10
    |
    v
load_baseline(current.json) -> SuiteResult
load_baseline(baseline.json) -> SuiteResult
    |
    v
compare_baselines(current, baseline, threshold=10.0)
    |
    +-- For each benchmark in current:
    |   +-- Find matching benchmark in baseline by name
    |   +-- Calculate delta: (current.mean - baseline.mean) / baseline.mean * 100
    |   +-- Tag: FASTER / SLOWER / REGRESSION / NEW / REMOVED
    |
    +-- ComparisonResult(comparisons, regressions, improvements)
    |
    v
TerminalReporter.format_comparison(result) -> comparison table
Exit code: 0 if no regressions, 1 if regressions found
```

---

## 4. KEY DESIGN DECISIONS

### D-001: Single-File Architecture
**Decision:** All code in one file (benchmarksuite.py)
**Rationale:** Follows Team Brain standard (ProfileScope, ServiceMonitor all single-file)
**Trade-off:** Less modular but easier to deploy and use

### D-002: time.perf_counter() over timeit.timeit()
**Decision:** Use time.perf_counter() directly in a manual loop
**Rationale:** 
- timeit.timeit() runs in a fresh namespace, cannot benchmark closures or stateful functions easily
- Direct perf_counter() loop gives us raw timings for statistical analysis
- timeit only returns total time, not individual run times (needed for percentiles)
**Note:** Still disable GC like timeit does during measurement

### D-003: dataclasses for Results
**Decision:** Use frozen dataclasses for FunctionStats and BenchmarkResult
**Rationale:** 
- Immutable results prevent accidental modification
- Easy JSON serialization with asdict()
- Type hints for free
- Same pattern used by ProfileScope successfully

### D-004: ASCII-safe Output Only
**Decision:** NO Unicode characters in any output
**Rationale:** Windows PowerShell encoding issues (the reason ATLAS has this rule)
**Implementation:** Use | - + = characters only for tables, [PASS]/[FAIL] text only

### D-005: Configurable Regression Threshold
**Decision:** Default 10% slower = regression, configurable via --threshold
**Rationale:** ProfileScope uses same 10% threshold for consistency
**CLI:** `--threshold 5` for stricter, `--threshold 20` for looser

### D-006: GC Disable During Measurement
**Decision:** Temporarily disable garbage collection during timing loops
**Rationale:** GC can cause random pauses that inflate timing
**Implementation:** gc.disable() before loop, gc.enable() + gc.collect() after

### D-007: Warmup Phase
**Decision:** Default 3 warmup iterations, configurable
**Rationale:** 
- Python JIT-like optimizations (function lookup, attribute caching)
- OS scheduling effects in first iterations
- Cache warming (CPU instruction/data caches)

---

## 5. STATISTICAL ENGINE

All statistics calculated from raw timing list `[t1, t2, ..., tn]` in seconds:

```python
@dataclass(frozen=True)
class FunctionStats:
    iterations: int         # Number of measurement iterations
    total_time: float       # Sum of all measurements
    min_time: float         # Fastest run
    max_time: float         # Slowest run
    mean_time: float        # Arithmetic mean
    median_time: float      # 50th percentile
    stddev_time: float      # Standard deviation
    variance_time: float    # Variance
    p75_time: float         # 75th percentile
    p90_time: float         # 90th percentile
    p95_time: float         # 95th percentile
    p99_time: float         # 99th percentile
    cv_percent: float       # Coefficient of variation (stddev/mean * 100)
    ops_per_sec: float      # Operations per second (1 / mean)
```

Statistics library used: `statistics` module (stdlib)
Percentile calculation: Manual sort + linear interpolation (no numpy needed)

---

## 6. CLI DESIGN

```
benchmarksuite <command> [options]

Commands:
  run       Benchmark a Python script
  compare   Compare two benchmark JSON result files
  version   Show version information

benchmarksuite run script.py
  --iterations N      Number of measurement iterations (default: 100)
  --warmup N          Number of warmup iterations (default: 3)
  --format FORMAT     Output format: terminal, json, markdown, csv (default: terminal)
  --output FILE       Save output to file (default: stdout)
  --threshold N       Regression threshold percent (default: 10)
  --no-gc-disable     Don't disable GC during measurement
  --quiet             Suppress progress output

benchmarksuite compare current.json baseline.json
  --threshold N       Regression threshold percent (default: 10)
  --format FORMAT     Output format: terminal, markdown (default: terminal)
  --fail-on-regression  Exit code 1 if regressions found (default: True)

benchmarksuite version
```

---

## 7. OUTPUT FORMAT EXAMPLES

### Terminal Output (ASCII table)

```
BenchmarkSuite: My Suite
Run Date: 2026-02-20 10:30:00
Iterations: 100 | Warmup: 3

+--------------------+---------+---------+---------+---------+---------+--------+----------+
| Benchmark          | Mean    | Median  | Std Dev |     P95 |     P99 |    CV% |  Ops/sec |
+--------------------+---------+---------+---------+---------+---------+--------+----------+
| fast_sort          |  1.2 us |  1.1 us |  0.1 us |  1.4 us |  1.8 us |  8.3% |  833,333 |
| medium_sort        | 12.4 us | 12.1 us |  0.8 us | 13.6 us | 15.2 us |  6.5% |   80,645 |
| slow_sort          |  1.4 ms |  1.3 ms |  0.1 ms |  1.6 ms |  1.9 ms |  7.1% |      714 |
+--------------------+---------+---------+---------+---------+---------+--------+----------+

Summary: 3 benchmarks | Total time: 0.147s | Fastest: fast_sort | Slowest: slow_sort
```

### Comparison Output

```
BenchmarkSuite: Comparison Report
Current vs Baseline

+--------------------+-----------+-----------+----------+----------+
| Benchmark          | Current   | Baseline  |   Delta% | Status   |
+--------------------+-----------+-----------+----------+----------+
| fast_sort          |    1.2 us |    1.3 us |   -7.7%  | FASTER   |
| medium_sort        |   12.4 us |   11.1 us |  +11.7%  | [REGRESS]|
| slow_sort          |    1.4 ms |    1.4 ms |   +0.0%  | OK       |
+--------------------+-----------+-----------+----------+----------+

Regressions: 1 | Improvements: 1 | Unchanged: 1
[FAIL] 1 regression found (threshold: 10.0%)
```

---

## 8. ERROR HANDLING

| Error Condition | Handling |
|----------------|----------|
| Script file not found | Clear error message, exit code 2 |
| Script raises exception during benchmark | Catch, report error, skip benchmark |
| Baseline file not found/corrupt | Clear error message, exit code 2 |
| Zero iterations requested | Raise ValueError with message |
| Division by zero in stats (0 mean) | Handle: ops_per_sec = float('inf') |
| Import error in benchmarked script | Catch ImportError, report, skip |
| KeyboardInterrupt during long benchmark | Graceful exit, show partial results |

---

## 9. FILE LAYOUT (DELIVERABLES)

```
BenchmarkSuite/
+-- benchmarksuite.py           # Main tool (~880 LOC)
+-- test_benchmarksuite.py      # Test suite (~600 LOC, 30+ tests)
+-- README.md                   # 400+ lines
+-- EXAMPLES.md                 # 10+ working examples
+-- CHEAT_SHEET.txt             # Quick reference
+-- LICENSE                     # MIT
+-- requirements.txt            # Empty (stdlib only)
+-- setup.py                    # pip installable
+-- .gitignore                  # Python standard
+-- BUILD_COVERAGE_PLAN.md      # Phase 1 output
+-- BUILD_AUDIT.md              # Phase 2 output
+-- ARCHITECTURE.md             # Phase 3 output (this file)
+-- BUILD_REPORT.md             # Phase 8 output
+-- branding/
|   +-- BRANDING_PROMPTS.md    # DALL-E prompts
+-- INTEGRATION_PLAN.md         # Phase 7 output
+-- QUICK_START_GUIDES.md       # Phase 7 output
+-- INTEGRATION_EXAMPLES.md     # Phase 7 output
```

---

## 10. INTEGRATION ARCHITECTURE

### With ProfileScope (Primary Partner)
```
Workflow: Profile first, then benchmark
1. profilescope run script.py           # Find WHERE time is spent
2. benchmarksuite run script.py         # Measure HOW FAST overall
3. Fix bottleneck
4. benchmarksuite compare new.json old.json  # Prove improvement
```

### With BatchRunner
```
BatchRunner runs: benchmarksuite run script.py --format json --output results.json
BatchRunner collects all JSON results
BatchRunner generates aggregate report
```

### With TestRunner
```
TestRunner validates correctness FIRST
Then BenchmarkSuite measures performance
"Tests prove it works, benchmarks prove it's fast"
```

---

*ARCHITECTURE.md - Created by ATLAS | February 20, 2026*  
*For the Maximum Benefit of Life. One World. One Family. One Love.*
