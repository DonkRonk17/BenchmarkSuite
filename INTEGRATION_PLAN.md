# BenchmarkSuite - Integration Plan
## Phase 7: Team Brain Integration Architecture

Built by ATLAS | February 20, 2026

---

## Overview

BenchmarkSuite (#76) integrates with the existing Team Brain tool ecosystem to form
a complete performance engineering pipeline. This document outlines all integration
points, data flows, and usage patterns.

---

## 1. Primary Integration: ProfileScope (#75)

**Relationship:** BenchmarkSuite and ProfileScope form a complete performance analysis duo.

### Workflow

```
Step 1: Run ProfileScope to find WHERE time is spent
        profilescope run my_script.py
        -> Identifies: sort_data() is 67% of total time

Step 2: Run BenchmarkSuite to measure HOW FAST
        python benchmarksuite.py run my_script.py --save-baseline before.json
        -> Measures: sort_data() takes 1.24ms mean, P95=1.6ms

Step 3: Fix the bottleneck identified by ProfileScope

Step 4: Benchmark again, compare
        python benchmarksuite.py run my_script.py --format json --output after.json
        python benchmarksuite.py compare after.json before.json
        -> Proves: 1.24ms -> 0.08ms (-93.5% FASTER)
```

### Data Exchange
- Both tools export JSON — compatible format for batch processing
- ProfileScope: `profilescope.py compare` also uses 10% regression threshold
- Consistent ASCII-safe terminal output style

---

## 2. TestRunner Integration (#73)

**Principle:** Tests prove correctness, benchmarks prove performance.

### Workflow

```python
# In CI/CD pipeline:
# 1. Run TestRunner - prove it works
# 2. Run BenchmarkSuite - prove it's fast
# 3. Compare against baseline - detect regressions

import subprocess

def ci_pipeline():
    # Correctness gate
    test_result = subprocess.run(
        ["python", "test_runner.py", "run", "tests/"],
        capture_output=True
    )
    if test_result.returncode != 0:
        print("[FAIL] Tests failed - skip benchmarks")
        return 1

    # Performance gate
    bench_result = subprocess.run(
        ["python", "benchmarksuite.py", "run", "my_app.py",
         "--format", "json", "--output", "perf_current.json"],
        capture_output=True
    )

    compare_result = subprocess.run(
        ["python", "benchmarksuite.py", "compare",
         "perf_current.json", "perf_baseline.json"],
        capture_output=True
    )

    return compare_result.returncode
```

---

## 3. BatchRunner Integration (#42)

**Use Case:** Run BenchmarkSuite as part of automated batch workflows.

### Batch Configuration Example

```json
{
  "suite_name": "Daily Performance Suite",
  "tasks": [
    {
      "name": "Benchmark Core Algorithm",
      "cmd": "python benchmarksuite.py run core_algo.py --format json --output core_results.json",
      "timeout": 300
    },
    {
      "name": "Benchmark Database Layer",
      "cmd": "python benchmarksuite.py run db_layer.py --format json --output db_results.json",
      "timeout": 300
    },
    {
      "name": "Regression Check",
      "cmd": "python benchmarksuite.py compare core_results.json core_baseline.json",
      "timeout": 60,
      "fail_on_error": true
    }
  ]
}
```

---

## 4. ChangeLog Integration (#44)

**Use Case:** Track performance improvements over time.

```python
from benchmarksuite import BenchmarkSuite, load_baseline, compare_baselines

# After a performance improvement, log it
def log_performance_improvement(tool_name, before_json, after_json):
    before = load_baseline(before_json)
    after_suite = BenchmarkSuite(tool_name)
    # ... run benchmarks ...

    # Log to ChangeLog
    import subprocess
    subprocess.run([
        "python", "changelog.py", "add",
        "--type", "performance",
        "--description", f"Improved {tool_name} performance by XX%",
        "--tool", tool_name
    ])
```

---

## 5. SynapseLink Integration (Team Communication)

**Use Case:** Share benchmark results with Team Brain agents.

```python
import subprocess
import json
from benchmarksuite import BenchmarkSuite, TerminalReporter

suite = BenchmarkSuite("Critical Path Benchmarks")
# ... add benchmarks ...
results = suite.run()

# Format summary for Synapse
fastest = results.fastest
summary = (
    f"BenchmarkSuite Results for {results.suite_name}: "
    f"Fastest: {fastest.name} ({fastest.stats.mean_time*1000:.2f}ms mean), "
    f"{results.passed_count}/{len(results.results)} passed"
)

# Send to Synapse
with open("D:/BEACON_HQ/bch_outbox_Cursor_Atlas.txt", "w", encoding="utf-8") as f:
    f.write(f"{summary} @logan")
```

---

## 6. DevSnapshot Integration (#45)

**Use Case:** Include benchmark baselines in project snapshots.

```python
# Include baseline.json in DevSnapshot
# DevSnapshot captures project state including performance baselines
# Enables point-in-time performance comparison
```

---

## 7. TokenTracker Integration (#22)

**Use Case:** Benchmark LLM token processing speed.

```python
from benchmarksuite import BenchmarkSuite

def process_with_context_compressor(text):
    # Call ContextCompressor
    pass

suite = BenchmarkSuite("LLM Pipeline Performance")
suite.add(lambda: process_with_context_compressor(sample_text),
          name="context_compress", iterations=50)
results = suite.run()
results.print_report()
```

---

## 8. AgentHealth Integration (#7)

**Use Case:** Include performance metrics in agent health reports.

```python
from benchmarksuite import BenchmarkSuite

def check_tool_performance():
    suite = BenchmarkSuite("Health Check Benchmarks")
    suite.add(lambda: critical_tool_function(), name="critical_op", iterations=100)
    results = suite.run()

    return {
        "tool_performance": {
            "critical_op_mean_ms": results.fastest.stats.mean_time * 1000,
            "critical_op_p99_ms": results.fastest.stats.p99_time * 1000,
            "ops_per_sec": results.fastest.stats.ops_per_sec,
        }
    }
```

---

## 9. CI/CD Integration Pattern

### GitHub Actions Workflow

```yaml
name: Performance Regression Check

on: [push, pull_request]

jobs:
  benchmark:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.10'

      - name: Run Tests First
        run: python -m pytest tests/

      - name: Run Benchmarks
        run: |
          python benchmarksuite.py run src/core.py \
            --iterations 500 \
            --format json \
            --output current_perf.json

      - name: Check Regressions
        run: |
          python benchmarksuite.py compare \
            current_perf.json \
            baseline/perf_baseline.json \
            --threshold 15
        # Exit code 1 if >15% slower

      - name: Update Baseline (main branch only)
        if: github.ref == 'refs/heads/main'
        run: cp current_perf.json baseline/perf_baseline.json
```

---

## 10. Summary of Integration Points

| Tool | Integration Type | Direction | Value |
|------|-----------------|-----------|-------|
| ProfileScope (#75) | Workflow complement | Sequential | Find bottlenecks, then measure |
| TestRunner (#73) | Pre-condition | Sequential | Tests pass before benchmarks |
| BatchRunner (#42) | Orchestration | BatchRunner calls BenchmarkSuite | Automate benchmark suites |
| ChangeLog (#44) | Logging | BenchmarkSuite -> ChangeLog | Track performance history |
| SynapseLink | Notification | BenchmarkSuite -> Synapse | Share results with team |
| DevSnapshot (#45) | State capture | DevSnapshot includes baselines | Point-in-time performance |
| AgentHealth (#7) | Health metrics | BenchmarkSuite -> AgentHealth | Performance as health signal |
| TokenTracker (#22) | Subject | TokenTracker workloads benchmarked | LLM pipeline performance |

---

*INTEGRATION_PLAN.md - Created by ATLAS | February 20, 2026*  
*For the Maximum Benefit of Life. One World. One Family. One Love.*
