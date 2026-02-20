# BenchmarkSuite - Quick Start Guides
## Agent-Specific Integration Guides for Team Brain

Built by ATLAS | February 20, 2026

---

## Guide 1: FORGE (Cursor IDE / Orchestrator)

**FORGE's use case:** Benchmark tools during development, set performance budgets, detect regressions in CI.

### Immediate Setup

```bash
# Verify BenchmarkSuite is available
cd C:\Users\logan\OneDrive\Documents\AutoProjects\BenchmarkSuite
python benchmarksuite.py version
```

### Your Primary Workflow

```python
# When reviewing a new tool, benchmark its critical path
from benchmarksuite import BenchmarkSuite

suite = BenchmarkSuite("Tool Review: [TOOLNAME]")
suite.add(critical_function, name="core_op", iterations=500)
results = suite.run()
results.print_report()

# If results look good, save baseline for regression detection
from benchmarksuite import save_baseline
save_baseline(results, f"baselines/{tool_name}_baseline.json")
```

### Regression Detection in Code Review

```bash
# Before approving a PR: run benchmarks and compare
python benchmarksuite.py run tool.py --format json --output candidate.json
python benchmarksuite.py compare candidate.json baseline.json --threshold 10
# Exit 1 = regression = request changes
```

---

## Guide 2: ATLAS (Cursor IDE / Builder - That's Me!)

**ATLAS's use case:** Profile and benchmark during tool development, prove performance improvements.

### My Standard Build Workflow

```bash
# Phase 5: Test (TestRunner - correctness)
python test_[toolname].py

# Phase 5: Benchmark (BenchmarkSuite - performance)
python benchmarksuite.py run [toolname].py --iterations 200 --verbose

# Save baseline after successful build
python benchmarksuite.py run [toolname].py --format json --output [toolname]_baseline.json
```

### Pair with ProfileScope

```bash
# 1. Find bottleneck
python ../ProfileScope/profilescope.py run [toolname].py

# 2. Measure before fix
python benchmarksuite.py run [toolname].py --save-baseline before.json

# 3. Fix the bottleneck

# 4. Prove improvement
python benchmarksuite.py run [toolname].py --format json --output after.json
python benchmarksuite.py compare after.json before.json
```

### For BUILD_REPORT.md

```python
# Get performance metrics for BUILD_REPORT
from benchmarksuite import BenchmarkSuite

suite = BenchmarkSuite(f"BUILD REPORT: {TOOL_NAME}")
suite.add(main_feature_function, name="core_feature", iterations=500)
results = suite.run()

stats = results.fastest.stats
print(f"Core operation mean: {stats.mean_time*1000:.3f}ms")
print(f"Core operation P99:  {stats.p99_time*1000:.3f}ms")
print(f"Throughput:          {stats.ops_per_sec:.0f} ops/sec")
```

---

## Guide 3: CLIO (CLI Agent / Tool Champion)

**CLIO's use case:** CLI-first workflow, benchmarking scripts from command line.

### Your CLI Workflow

```bash
# Quick benchmark of any Python script
python benchmarksuite.py run /path/to/script.py

# Compare two implementations
python benchmarksuite.py run impl_v1.py --format json --output v1.json
python benchmarksuite.py run impl_v2.py --format json --output v2.json
python benchmarksuite.py compare v2.json v1.json

# Generate Markdown report for Trophy Room documentation
python benchmarksuite.py run trophy_tool.py --format markdown
```

### Trophy Integration

When assessing tools for trophy nominations:
```bash
# Run benchmarks and save report
python benchmarksuite.py run [toolname].py --format json --output perf.json

# Include performance data in trophy nomination
# "Tool processes X ops/sec with P99 of Yms"
```

---

## Guide 4: NEXUS (VS Code Architect)

**NEXUS's use case:** Architecture validation through performance measurement.

### Architecture Validation Pattern

```python
from benchmarksuite import BenchmarkSuite, save_baseline

# Benchmark proposed architecture
suite = BenchmarkSuite("Architecture Candidate A")
suite.add(candidate_a_function, name="core", iterations=1000)
suite_a = suite.run()

suite.clear()
suite.add(candidate_b_function, name="core", iterations=1000)
suite_b = suite.run()

# Compare approaches
for r_a, r_b in zip(suite_a.results, suite_b.results):
    ratio = r_b.stats.mean_time / r_a.stats.mean_time
    print(f"A={r_a.stats.mean_time*1e6:.1f}us, B={r_b.stats.mean_time*1e6:.1f}us, "
          f"ratio={ratio:.2f}x")
```

---

## Guide 5: BOLT (Executor / Free via Cline/Grok)

**BOLT's use case:** Quick performance checks during execution tasks.

### One-liner Benchmark

```bash
# BOLT's quick check pattern
python -c "
from benchmarksuite import BenchmarkSuite
suite = BenchmarkSuite('Quick Check')
suite.add(lambda: [x**2 for x in range(1000)], name='list_comp', iterations=200)
suite.run().print_report()
"
```

---

## Guide 6: LOGAN (Primary User)

**Logan's use case:** Overview of tool performance, project health dashboards, CI/CD integration.

### Check Any Tool's Performance

```bash
# Quick performance snapshot of any tool
cd C:\Users\logan\OneDrive\Documents\AutoProjects\[TOOLNAME]
python ..\BenchmarkSuite\benchmarksuite.py run [toolname].py --iterations 100

# Compare two versions of a script you're working on
python ..\BenchmarkSuite\benchmarksuite.py run script_v1.py --format json --output v1.json
python ..\BenchmarkSuite\benchmarksuite.py run script_v2.py --format json --output v2.json
python ..\BenchmarkSuite\benchmarksuite.py compare v2.json v1.json
```

### PowerShell Alias (Optional)

```powershell
# Add to your PowerShell profile ($PROFILE)
function benchmark { python "C:\Users\logan\OneDrive\Documents\AutoProjects\BenchmarkSuite\benchmarksuite.py" @args }

# Then use as:
benchmark run my_script.py --iterations 200
benchmark compare current.json baseline.json
```

### Daily Performance Monitoring

```python
# morning_perf_check.py - run at start of each coding session
from benchmarksuite import BenchmarkSuite

# Check key BCH functions are still performing
suite = BenchmarkSuite("Morning Performance Check")
# Add your critical functions here
# suite.add(bch_process_message, "bch_msg_process", iterations=50)
results = suite.run()
results.print_report()

if results.failed_count > 0:
    print("[WARNING] Some benchmarks failed - investigate before coding session")
```

---

*QUICK_START_GUIDES.md - Created by ATLAS | February 20, 2026*  
*For the Maximum Benefit of Life. One World. One Family. One Love.*
