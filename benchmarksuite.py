"""
BenchmarkSuite - Zero-Dependency Python Performance Benchmarking Tool
======================================================================
Precise performance measurement with statistical analysis, baseline
comparison, regression detection, and beautiful terminal reports.

Version: 1.0.0
Author:  ATLAS (Team Brain Implementation Lead)
Owner:   Logan Smith / Metaphy LLC
Built:   February 20, 2026

Philosophy: Measure once, measure well.
            ProfileScope tells you WHERE time is spent.
            BenchmarkSuite tells you HOW FAST your code runs.

Usage:
    CLI:
        benchmarksuite run script.py
        benchmarksuite run script.py --iterations 1000 --format json
        benchmarksuite compare current.json baseline.json

    Python API:
        from benchmarksuite import BenchmarkSuite, BenchmarkConfig

        suite = BenchmarkSuite("My Benchmarks")
        suite.add(my_function, name="my_func")
        results = suite.run()
        results.print_report()
"""

from __future__ import annotations

import argparse
import csv
import gc
import io
import json
import math
import os
import statistics
import subprocess
import sys
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Generator, List, Optional, Tuple

__version__ = "1.0.0"
__author__ = "ATLAS (Team Brain Implementation Lead)"
__owner__ = "Logan Smith / Metaphy LLC"


# ---------------------------------------------------------------------------
# Time Formatting
# ---------------------------------------------------------------------------

def _format_time(seconds: float) -> str:
    """Convert seconds to human-readable string with appropriate units."""
    if seconds < 0:
        return "0.0 ns"
    if seconds < 1e-6:
        return f"{seconds * 1e9:.1f} ns"
    if seconds < 1e-3:
        return f"{seconds * 1e6:.2f} us"
    if seconds < 1.0:
        return f"{seconds * 1e3:.2f} ms"
    return f"{seconds:.3f} s"


def _format_ops(ops_per_sec: float) -> str:
    """Format operations per second with commas."""
    if ops_per_sec == float("inf") or ops_per_sec > 1e15:
        return "inf"
    if ops_per_sec >= 1e9:
        return f"{ops_per_sec / 1e9:.2f} Gops"
    if ops_per_sec >= 1e6:
        return f"{ops_per_sec / 1e6:.2f} Mops"
    if ops_per_sec >= 1e3:
        return f"{ops_per_sec / 1e3:.2f} Kops"
    return f"{ops_per_sec:.1f} ops"


def _percentile(sorted_data: List[float], p: float) -> float:
    """Calculate p-th percentile from sorted data using linear interpolation."""
    if not sorted_data:
        return 0.0
    n = len(sorted_data)
    if n == 1:
        return sorted_data[0]
    index = (p / 100.0) * (n - 1)
    lower = int(index)
    upper = lower + 1
    if upper >= n:
        return sorted_data[-1]
    frac = index - lower
    return sorted_data[lower] + frac * (sorted_data[upper] - sorted_data[lower])


# ---------------------------------------------------------------------------
# Data Classes
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BenchmarkConfig:
    """Configuration for a benchmark run."""
    iterations: int = 100
    warmup: int = 3
    disable_gc: bool = True
    threshold_percent: float = 10.0
    name: str = ""

    def __post_init__(self) -> None:
        if self.iterations < 1:
            raise ValueError(f"iterations must be >= 1, got {self.iterations}")
        if self.warmup < 0:
            raise ValueError(f"warmup must be >= 0, got {self.warmup}")
        if self.threshold_percent <= 0:
            raise ValueError(f"threshold_percent must be > 0, got {self.threshold_percent}")


@dataclass(frozen=True)
class FunctionStats:
    """Statistical summary for a single benchmark."""
    iterations: int
    total_time: float
    min_time: float
    max_time: float
    mean_time: float
    median_time: float
    stddev_time: float
    variance_time: float
    p75_time: float
    p90_time: float
    p95_time: float
    p99_time: float
    cv_percent: float
    ops_per_sec: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class BenchmarkResult:
    """Complete result for a single named benchmark."""
    name: str
    config: BenchmarkConfig
    stats: FunctionStats
    raw_timings: List[float]
    error: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def passed(self) -> bool:
        return self.error is None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "config": asdict(self.config),
            "stats": self.stats.to_dict(),
            "raw_timings": self.raw_timings,
            "error": self.error,
            "timestamp": self.timestamp,
        }


@dataclass
class SuiteResult:
    """Aggregated results from running a BenchmarkSuite."""
    suite_name: str
    results: List[BenchmarkResult]
    total_wall_time: float
    run_date: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def passed_count(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed_count(self) -> int:
        return sum(1 for r in self.results if not r.passed)

    @property
    def fastest(self) -> Optional[BenchmarkResult]:
        passed = [r for r in self.results if r.passed]
        if not passed:
            return None
        return min(passed, key=lambda r: r.stats.mean_time)

    @property
    def slowest(self) -> Optional[BenchmarkResult]:
        passed = [r for r in self.results if r.passed]
        if not passed:
            return None
        return max(passed, key=lambda r: r.stats.mean_time)

    def get_by_name(self, name: str) -> Optional[BenchmarkResult]:
        for r in self.results:
            if r.name == name:
                return r
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "suite_name": self.suite_name,
            "run_date": self.run_date,
            "total_wall_time": self.total_wall_time,
            "metadata": self.metadata,
            "results": [r.to_dict() for r in self.results],
        }

    def print_report(self, fmt: str = "terminal") -> None:
        """Print results to stdout using the specified format."""
        if fmt == "terminal":
            print(TerminalReporter.format_suite(self))
        elif fmt == "json":
            print(JSONReporter.format_suite(self))
        elif fmt == "markdown":
            print(MarkdownReporter.format_suite(self))
        elif fmt == "csv":
            print(CSVReporter.format_suite(self))
        else:
            raise ValueError(f"Unknown format: {fmt}. Use: terminal, json, markdown, csv")


@dataclass
class ComparisonEntry:
    """Single entry in a baseline comparison."""
    name: str
    current_mean: float
    baseline_mean: float
    delta_percent: float
    status: str

    @property
    def is_regression(self) -> bool:
        return self.status == "REGRESSION"

    @property
    def is_improvement(self) -> bool:
        return self.status == "FASTER"


@dataclass
class ComparisonResult:
    """Result of comparing two SuiteResults."""
    current_suite: str
    baseline_suite: str
    threshold_percent: float
    entries: List[ComparisonEntry]
    run_date: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def regressions(self) -> List[ComparisonEntry]:
        return [e for e in self.entries if e.is_regression]

    @property
    def improvements(self) -> List[ComparisonEntry]:
        return [e for e in self.entries if e.is_improvement]

    @property
    def has_regressions(self) -> bool:
        return len(self.regressions) > 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "current_suite": self.current_suite,
            "baseline_suite": self.baseline_suite,
            "threshold_percent": self.threshold_percent,
            "run_date": self.run_date,
            "has_regressions": self.has_regressions,
            "regression_count": len(self.regressions),
            "improvement_count": len(self.improvements),
            "entries": [asdict(e) for e in self.entries],
        }


# ---------------------------------------------------------------------------
# Core Engine
# ---------------------------------------------------------------------------

@contextmanager
def _no_gc() -> Generator[None, None, None]:
    """Context manager: disable GC during measurement, re-enable after."""
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if gc_was_enabled:
            gc.enable()
        gc.collect()


def _run_timed(func: Callable, iterations: int, warmup: int,
               use_gc_disable: bool) -> Tuple[List[float], Optional[str]]:
    """
    Execute func N times and return raw timing list (in seconds).
    Returns (timings, error_message). On error, timings is empty.
    """
    try:
        # Warm-up phase (not measured)
        for _ in range(warmup):
            func()

        raw_timings: List[float] = []

        if use_gc_disable:
            with _no_gc():
                for _ in range(iterations):
                    t_start = time.perf_counter()
                    func()
                    t_end = time.perf_counter()
                    raw_timings.append(t_end - t_start)
        else:
            for _ in range(iterations):
                t_start = time.perf_counter()
                func()
                t_end = time.perf_counter()
                raw_timings.append(t_end - t_start)

        return raw_timings, None

    except KeyboardInterrupt:
        raise
    except Exception as exc:
        return [], str(exc)


def _calculate_stats(raw_timings: List[float], iterations: int) -> FunctionStats:
    """Calculate full statistical summary from raw timing list."""
    if not raw_timings:
        return FunctionStats(
            iterations=iterations,
            total_time=0.0, min_time=0.0, max_time=0.0,
            mean_time=0.0, median_time=0.0, stddev_time=0.0,
            variance_time=0.0, p75_time=0.0, p90_time=0.0,
            p95_time=0.0, p99_time=0.0, cv_percent=0.0, ops_per_sec=0.0,
        )

    sorted_timings = sorted(raw_timings)
    n = len(sorted_timings)

    total = sum(sorted_timings)
    mn = sorted_timings[0]
    mx = sorted_timings[-1]
    mean = total / n
    med = statistics.median(sorted_timings)

    if n > 1:
        stddev = statistics.stdev(sorted_timings)
        variance = statistics.variance(sorted_timings)
    else:
        stddev = 0.0
        variance = 0.0

    cv = (stddev / mean * 100.0) if mean > 0 else 0.0
    ops = (1.0 / mean) if mean > 0 else float("inf")

    return FunctionStats(
        iterations=n,
        total_time=total,
        min_time=mn,
        max_time=mx,
        mean_time=mean,
        median_time=med,
        stddev_time=stddev,
        variance_time=variance,
        p75_time=_percentile(sorted_timings, 75),
        p90_time=_percentile(sorted_timings, 90),
        p95_time=_percentile(sorted_timings, 95),
        p99_time=_percentile(sorted_timings, 99),
        cv_percent=cv,
        ops_per_sec=ops,
    )


# ---------------------------------------------------------------------------
# BenchmarkSuite Class
# ---------------------------------------------------------------------------

class BenchmarkSuite:
    """
    Main orchestrator for running collections of benchmarks.

    Example:
        suite = BenchmarkSuite("Sorting Algorithms")
        suite.add(bubble_sort, name="bubble", iterations=500)
        suite.add(quick_sort,  name="quick",  iterations=500)
        results = suite.run()
        results.print_report()
    """

    def __init__(self, name: str = "BenchmarkSuite",
                 config: Optional[BenchmarkConfig] = None) -> None:
        self.name = name
        self.default_config = config or BenchmarkConfig()
        self._entries: List[Tuple[str, Callable, BenchmarkConfig]] = []

    def add(self, func: Callable, name: Optional[str] = None,
            iterations: Optional[int] = None, warmup: Optional[int] = None,
            disable_gc: Optional[bool] = None) -> "BenchmarkSuite":
        """
        Add a callable to the suite.

        Args:
            func:       Any callable to benchmark
            name:       Display name (defaults to func.__name__)
            iterations: Override default iterations
            warmup:     Override default warmup count
            disable_gc: Override default GC-disable behavior

        Returns:
            self (for chaining)
        """
        bench_name = name or getattr(func, "__name__", f"bench_{len(self._entries)}")

        cfg = BenchmarkConfig(
            iterations=iterations if iterations is not None else self.default_config.iterations,
            warmup=warmup if warmup is not None else self.default_config.warmup,
            disable_gc=disable_gc if disable_gc is not None else self.default_config.disable_gc,
            threshold_percent=self.default_config.threshold_percent,
            name=bench_name,
        )
        self._entries.append((bench_name, func, cfg))
        return self

    def add_script(self, script_path: str, args: Optional[List[str]] = None,
                   name: Optional[str] = None,
                   iterations: Optional[int] = None,
                   warmup: Optional[int] = None) -> "BenchmarkSuite":
        """
        Add a Python script as a benchmark entry.
        The script is executed as a subprocess each iteration.
        """
        path = Path(script_path)
        bench_name = name or path.name

        script_args = args or []
        cmd = [sys.executable, str(path)] + script_args

        def _run_script() -> None:
            result = subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if result.returncode != 0:
                raise RuntimeError(f"Script exited with code {result.returncode}")

        _run_script.__name__ = bench_name
        return self.add(_run_script, name=bench_name, iterations=iterations, warmup=warmup)

    def run(self, verbose: bool = False) -> SuiteResult:
        """
        Execute all registered benchmarks and return a SuiteResult.

        Args:
            verbose: If True, print progress to stderr during run

        Returns:
            SuiteResult with all benchmark results
        """
        if not self._entries:
            raise ValueError("No benchmarks added to suite. Use suite.add() first.")

        suite_start = time.perf_counter()
        results: List[BenchmarkResult] = []

        for bench_name, func, cfg in self._entries:
            if verbose:
                print(f"  Running: {bench_name} ({cfg.iterations} iters, "
                      f"{cfg.warmup} warmup)...", file=sys.stderr, end="", flush=True)

            raw_timings, error = _run_timed(
                func,
                iterations=cfg.iterations,
                warmup=cfg.warmup,
                use_gc_disable=cfg.disable_gc,
            )

            if error:
                stats = _calculate_stats([], cfg.iterations)
                result = BenchmarkResult(
                    name=bench_name,
                    config=cfg,
                    stats=stats,
                    raw_timings=[],
                    error=error,
                )
                if verbose:
                    print(f" ERROR: {error}", file=sys.stderr)
            else:
                stats = _calculate_stats(raw_timings, cfg.iterations)
                result = BenchmarkResult(
                    name=bench_name,
                    config=cfg,
                    stats=stats,
                    raw_timings=raw_timings,
                )
                if verbose:
                    print(f" done ({_format_time(stats.mean_time)} mean)", file=sys.stderr)

            results.append(result)

        total_wall = time.perf_counter() - suite_start

        return SuiteResult(
            suite_name=self.name,
            results=results,
            total_wall_time=total_wall,
            metadata={
                "python_version": sys.version,
                "platform": sys.platform,
                "benchmarksuite_version": __version__,
            },
        )

    def clear(self) -> "BenchmarkSuite":
        """Remove all registered benchmarks."""
        self._entries.clear()
        return self

    def __len__(self) -> int:
        return len(self._entries)

    def __repr__(self) -> str:
        return f"BenchmarkSuite(name={self.name!r}, benchmarks={len(self._entries)})"


# ---------------------------------------------------------------------------
# Decorators
# ---------------------------------------------------------------------------

def benchmark(iterations: int = 100, warmup: int = 3,
              disable_gc: bool = True, name: Optional[str] = None):
    """
    Decorator that runs a function as a benchmark immediately and prints results.

    Example:
        @benchmark(iterations=1000)
        def my_function():
            return sorted(range(1000))
    """
    def decorator(func: Callable) -> Callable:
        bench_name = name or func.__name__
        suite = BenchmarkSuite(bench_name)
        suite.add(func, name=bench_name, iterations=iterations,
                  warmup=warmup, disable_gc=disable_gc)
        result = suite.run()
        result.print_report()
        return func
    return decorator


# ---------------------------------------------------------------------------
# Terminal Reporter
# ---------------------------------------------------------------------------

class TerminalReporter:
    """Renders benchmark results as ASCII tables for terminal display."""

    COL_NAME_W = 22
    COL_TIME_W = 10
    COL_CV_W = 7
    COL_OPS_W = 12

    @staticmethod
    def _divider(widths: List[int], char: str = "-") -> str:
        parts = ["+" + char * (w + 2) for w in widths]
        return "".join(parts) + "+"

    @staticmethod
    def _row(cells: List[str], widths: List[int]) -> str:
        parts = []
        for cell, width in zip(cells, widths):
            parts.append("| " + str(cell).rjust(width) + " ")
        return "".join(parts) + "|"

    @classmethod
    def format_suite(cls, suite: SuiteResult) -> str:
        lines: List[str] = []
        lines.append("")
        lines.append(f"BenchmarkSuite: {suite.suite_name}")
        lines.append(f"Run Date: {suite.run_date[:19].replace('T', ' ')}")

        if suite.results:
            cfg = suite.results[0].config
            lines.append(
                f"Iterations: {cfg.iterations} | "
                f"Warmup: {cfg.warmup} | "
                f"GC Disabled: {cfg.disable_gc}"
            )

        lines.append("")

        # Separate passed from failed
        passed = [r for r in suite.results if r.passed]
        failed = [r for r in suite.results if not r.passed]

        if passed:
            headers = ["Benchmark", "Mean", "Median", "Std Dev", "P95", "P99", "CV%", "Ops/sec"]
            widths = [cls.COL_NAME_W, cls.COL_TIME_W, cls.COL_TIME_W,
                      cls.COL_TIME_W, cls.COL_TIME_W, cls.COL_TIME_W,
                      cls.COL_CV_W, cls.COL_OPS_W]

            divider = cls._divider(widths)
            lines.append(divider)
            lines.append(cls._row(headers, widths))
            lines.append(divider)

            sorted_results = sorted(passed, key=lambda r: r.stats.mean_time)
            for r in sorted_results:
                s = r.stats
                row = [
                    r.name[:cls.COL_NAME_W],
                    _format_time(s.mean_time),
                    _format_time(s.median_time),
                    _format_time(s.stddev_time),
                    _format_time(s.p95_time),
                    _format_time(s.p99_time),
                    f"{s.cv_percent:.1f}%",
                    _format_ops(s.ops_per_sec),
                ]
                lines.append(cls._row(row, widths))

            lines.append(divider)
            lines.append("")

        # Summary line
        fastest = suite.fastest
        slowest = suite.slowest
        summary_parts = [
            f"{len(suite.results)} benchmark(s)",
            f"Wall time: {_format_time(suite.total_wall_time)}",
        ]
        if fastest:
            summary_parts.append(f"Fastest: {fastest.name} ({_format_time(fastest.stats.mean_time)})")
        if slowest and slowest != fastest:
            summary_parts.append(f"Slowest: {slowest.name} ({_format_time(slowest.stats.mean_time)})")

        lines.append("Summary: " + " | ".join(summary_parts))

        if failed:
            lines.append("")
            lines.append(f"ERRORS ({len(failed)}):")
            for r in failed:
                lines.append(f"  [FAIL] {r.name}: {r.error}")

        lines.append("")
        return "\n".join(lines)

    @classmethod
    def format_comparison(cls, comp: ComparisonResult) -> str:
        lines: List[str] = []
        lines.append("")
        lines.append("BenchmarkSuite: Comparison Report")
        lines.append(f"Current:  {comp.current_suite}")
        lines.append(f"Baseline: {comp.baseline_suite}")
        lines.append(f"Threshold: {comp.threshold_percent:.1f}% slower = REGRESSION")
        lines.append("")

        headers = ["Benchmark", "Current", "Baseline", "Delta%", "Status"]
        widths = [cls.COL_NAME_W, cls.COL_TIME_W, cls.COL_TIME_W, 10, 12]
        divider = cls._divider(widths)

        lines.append(divider)
        lines.append(cls._row(headers, widths))
        lines.append(divider)

        for e in comp.entries:
            delta_str = f"{e.delta_percent:+.1f}%"
            row = [
                e.name[:cls.COL_NAME_W],
                _format_time(e.current_mean),
                _format_time(e.baseline_mean),
                delta_str,
                e.status,
            ]
            lines.append(cls._row(row, widths))

        lines.append(divider)
        lines.append("")

        improvements = len(comp.improvements)
        regressions = len(comp.regressions)
        unchanged = len(comp.entries) - improvements - regressions

        lines.append(
            f"Improvements: {improvements} | "
            f"Regressions: {regressions} | "
            f"Unchanged: {unchanged}"
        )

        if comp.has_regressions:
            lines.append("")
            lines.append(f"[FAIL] {regressions} regression(s) found "
                         f"(threshold: {comp.threshold_percent:.1f}%)")
            for e in comp.regressions:
                lines.append(f"  -> {e.name}: {e.delta_percent:+.1f}% slower "
                             f"({_format_time(e.baseline_mean)} -> {_format_time(e.current_mean)})")
        else:
            lines.append("[PASS] No regressions found")

        lines.append("")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# JSON Reporter
# ---------------------------------------------------------------------------

class JSONReporter:
    """Renders benchmark results as JSON."""

    @staticmethod
    def format_suite(suite: SuiteResult, indent: int = 2) -> str:
        return json.dumps(suite.to_dict(), indent=indent, default=str)

    @staticmethod
    def format_comparison(comp: ComparisonResult, indent: int = 2) -> str:
        return json.dumps(comp.to_dict(), indent=indent, default=str)


# ---------------------------------------------------------------------------
# Markdown Reporter
# ---------------------------------------------------------------------------

class MarkdownReporter:
    """Renders benchmark results as Markdown tables."""

    @staticmethod
    def format_suite(suite: SuiteResult) -> str:
        lines: List[str] = []
        lines.append(f"# BenchmarkSuite: {suite.suite_name}")
        lines.append("")
        lines.append(f"**Run Date:** {suite.run_date[:19].replace('T', ' ')}  ")
        lines.append(f"**Wall Time:** {_format_time(suite.total_wall_time)}  ")

        passed = [r for r in suite.results if r.passed]
        failed = [r for r in suite.results if not r.passed]

        if passed:
            lines.append("")
            lines.append("## Results")
            lines.append("")
            lines.append("| Benchmark | Mean | Median | Std Dev | P95 | P99 | CV% | Ops/sec |")
            lines.append("|-----------|------|--------|---------|-----|-----|-----|---------|")

            for r in sorted(passed, key=lambda x: x.stats.mean_time):
                s = r.stats
                lines.append(
                    f"| {r.name} "
                    f"| {_format_time(s.mean_time)} "
                    f"| {_format_time(s.median_time)} "
                    f"| {_format_time(s.stddev_time)} "
                    f"| {_format_time(s.p95_time)} "
                    f"| {_format_time(s.p99_time)} "
                    f"| {s.cv_percent:.1f}% "
                    f"| {_format_ops(s.ops_per_sec)} |"
                )

        if failed:
            lines.append("")
            lines.append("## Errors")
            lines.append("")
            for r in failed:
                lines.append(f"- **{r.name}**: `{r.error}`")

        fastest = suite.fastest
        slowest = suite.slowest
        lines.append("")
        lines.append("## Summary")
        lines.append("")
        if fastest:
            lines.append(f"- **Fastest:** {fastest.name} ({_format_time(fastest.stats.mean_time)})")
        if slowest and slowest != fastest:
            lines.append(f"- **Slowest:** {slowest.name} ({_format_time(slowest.stats.mean_time)})")
        lines.append(f"- **Total benchmarks:** {len(suite.results)}")

        return "\n".join(lines)

    @staticmethod
    def format_comparison(comp: ComparisonResult) -> str:
        lines: List[str] = []
        lines.append("# BenchmarkSuite: Comparison Report")
        lines.append("")
        lines.append(f"**Current:** {comp.current_suite}  ")
        lines.append(f"**Baseline:** {comp.baseline_suite}  ")
        lines.append(f"**Threshold:** {comp.threshold_percent:.1f}%  ")
        lines.append("")
        lines.append("| Benchmark | Current | Baseline | Delta% | Status |")
        lines.append("|-----------|---------|----------|--------|--------|")

        for e in comp.entries:
            lines.append(
                f"| {e.name} "
                f"| {_format_time(e.current_mean)} "
                f"| {_format_time(e.baseline_mean)} "
                f"| {e.delta_percent:+.1f}% "
                f"| {e.status} |"
            )

        status = "[FAIL]" if comp.has_regressions else "[PASS]"
        lines.append("")
        lines.append(f"**Result:** {status} - {len(comp.regressions)} regression(s), "
                     f"{len(comp.improvements)} improvement(s)")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# CSV Reporter
# ---------------------------------------------------------------------------

class CSVReporter:
    """Renders benchmark results as CSV."""

    @staticmethod
    def format_suite(suite: SuiteResult) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "name", "mean_s", "median_s", "min_s", "max_s",
            "stddev_s", "p75_s", "p90_s", "p95_s", "p99_s",
            "cv_percent", "ops_per_sec", "iterations", "error"
        ])
        for r in suite.results:
            s = r.stats
            writer.writerow([
                r.name,
                f"{s.mean_time:.9f}",
                f"{s.median_time:.9f}",
                f"{s.min_time:.9f}",
                f"{s.max_time:.9f}",
                f"{s.stddev_time:.9f}",
                f"{s.p75_time:.9f}",
                f"{s.p90_time:.9f}",
                f"{s.p95_time:.9f}",
                f"{s.p99_time:.9f}",
                f"{s.cv_percent:.4f}",
                f"{s.ops_per_sec:.2f}",
                s.iterations,
                r.error or "",
            ])
        return buf.getvalue()


# ---------------------------------------------------------------------------
# Baseline Management
# ---------------------------------------------------------------------------

def save_baseline(suite_result: SuiteResult, path: str) -> None:
    """
    Save a SuiteResult to a JSON file for future comparison.

    Args:
        suite_result: The result to save
        path:         File path to write (will overwrite if exists)
    """
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(suite_result.to_dict(), f, indent=2, default=str)


def load_baseline(path: str) -> SuiteResult:
    """
    Load a SuiteResult from a JSON baseline file.

    Args:
        path: File path to read

    Returns:
        Reconstructed SuiteResult

    Raises:
        FileNotFoundError: If file does not exist
        ValueError: If file is not a valid baseline
    """
    baseline_path = Path(path)
    if not baseline_path.exists():
        raise FileNotFoundError(f"Baseline file not found: {path}")

    with open(baseline_path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in baseline file: {exc}") from exc

    if "suite_name" not in data or "results" not in data:
        raise ValueError(f"Not a valid BenchmarkSuite baseline file: {path}")

    results: List[BenchmarkResult] = []
    for r_data in data.get("results", []):
        cfg_data = r_data.get("config", {})
        cfg = BenchmarkConfig(
            iterations=cfg_data.get("iterations", 100),
            warmup=cfg_data.get("warmup", 3),
            disable_gc=cfg_data.get("disable_gc", True),
            threshold_percent=cfg_data.get("threshold_percent", 10.0),
            name=cfg_data.get("name", ""),
        )
        stats_data = r_data.get("stats", {})
        stats = FunctionStats(
            iterations=stats_data.get("iterations", 0),
            total_time=stats_data.get("total_time", 0.0),
            min_time=stats_data.get("min_time", 0.0),
            max_time=stats_data.get("max_time", 0.0),
            mean_time=stats_data.get("mean_time", 0.0),
            median_time=stats_data.get("median_time", 0.0),
            stddev_time=stats_data.get("stddev_time", 0.0),
            variance_time=stats_data.get("variance_time", 0.0),
            p75_time=stats_data.get("p75_time", 0.0),
            p90_time=stats_data.get("p90_time", 0.0),
            p95_time=stats_data.get("p95_time", 0.0),
            p99_time=stats_data.get("p99_time", 0.0),
            cv_percent=stats_data.get("cv_percent", 0.0),
            ops_per_sec=stats_data.get("ops_per_sec", 0.0),
        )
        result = BenchmarkResult(
            name=r_data.get("name", "unknown"),
            config=cfg,
            stats=stats,
            raw_timings=r_data.get("raw_timings", []),
            error=r_data.get("error"),
            timestamp=r_data.get("timestamp", ""),
        )
        results.append(result)

    return SuiteResult(
        suite_name=data.get("suite_name", "Unknown"),
        results=results,
        total_wall_time=data.get("total_wall_time", 0.0),
        run_date=data.get("run_date", ""),
        metadata=data.get("metadata", {}),
    )


def compare_baselines(current: SuiteResult, baseline: SuiteResult,
                      threshold_percent: float = 10.0) -> ComparisonResult:
    """
    Compare two SuiteResults and identify regressions and improvements.

    A regression is defined as: current mean is more than threshold_percent slower.
    An improvement is defined as: current mean is faster than baseline.

    Args:
        current:           The current (new) SuiteResult
        baseline:          The baseline (reference) SuiteResult
        threshold_percent: Percent slower that constitutes a regression (default: 10.0)

    Returns:
        ComparisonResult with per-benchmark comparison entries
    """
    entries: List[ComparisonEntry] = []

    baseline_map = {r.name: r for r in baseline.results}
    current_map = {r.name: r for r in current.results}

    all_names = list(dict.fromkeys(
        [r.name for r in current.results] +
        [r.name for r in baseline.results]
    ))

    for name in all_names:
        curr_result = current_map.get(name)
        base_result = baseline_map.get(name)

        if curr_result is None:
            entry = ComparisonEntry(
                name=name,
                current_mean=0.0,
                baseline_mean=base_result.stats.mean_time if base_result else 0.0,
                delta_percent=float("nan"),
                status="REMOVED",
            )
        elif base_result is None:
            entry = ComparisonEntry(
                name=name,
                current_mean=curr_result.stats.mean_time,
                baseline_mean=0.0,
                delta_percent=float("nan"),
                status="NEW",
            )
        elif not curr_result.passed:
            entry = ComparisonEntry(
                name=name,
                current_mean=0.0,
                baseline_mean=base_result.stats.mean_time,
                delta_percent=float("nan"),
                status="ERROR",
            )
        elif not base_result.passed:
            entry = ComparisonEntry(
                name=name,
                current_mean=curr_result.stats.mean_time,
                baseline_mean=0.0,
                delta_percent=float("nan"),
                status="NEW",
            )
        else:
            base_mean = base_result.stats.mean_time
            curr_mean = curr_result.stats.mean_time

            if base_mean > 0:
                delta = (curr_mean - base_mean) / base_mean * 100.0
            else:
                delta = 0.0

            if delta > threshold_percent:
                status = "REGRESSION"
            elif delta < -1.0:
                status = "FASTER"
            else:
                status = "OK"

            entry = ComparisonEntry(
                name=name,
                current_mean=curr_mean,
                baseline_mean=base_mean,
                delta_percent=delta,
                status=status,
            )

        entries.append(entry)

    return ComparisonResult(
        current_suite=current.suite_name,
        baseline_suite=baseline.suite_name,
        threshold_percent=threshold_percent,
        entries=entries,
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="benchmarksuite",
        description=(
            "BenchmarkSuite - Zero-Dependency Python Performance Benchmarking\n"
            "Precise measurement with statistical analysis and baseline comparison.\n\n"
            "Built by ATLAS (Team Brain) | Logan Smith / Metaphy LLC"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version", action="version",
        version=f"BenchmarkSuite {__version__} by ATLAS (Team Brain)"
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    subparsers.required = True

    # --- run subcommand ---
    run_parser = subparsers.add_parser(
        "run",
        help="Benchmark a Python script file",
        description=(
            "Benchmark a Python script by executing it N times and measuring execution time.\n"
            "For function-level benchmarking, use the Python API instead."
        ),
    )
    run_parser.add_argument("script", help="Python script to benchmark")
    run_parser.add_argument(
        "--iterations", "-n", type=int, default=100, metavar="N",
        help="Number of measurement iterations (default: 100)"
    )
    run_parser.add_argument(
        "--warmup", "-w", type=int, default=3, metavar="N",
        help="Number of warmup iterations (default: 3)"
    )
    run_parser.add_argument(
        "--format", "-f", choices=["terminal", "json", "markdown", "csv"],
        default="terminal", dest="fmt",
        help="Output format (default: terminal)"
    )
    run_parser.add_argument(
        "--output", "-o", metavar="FILE",
        help="Save output to file (default: stdout)"
    )
    run_parser.add_argument(
        "--save-baseline", metavar="FILE",
        help="Save results as a baseline JSON file for future comparison"
    )
    run_parser.add_argument(
        "--no-gc-disable", action="store_true",
        help="Do not disable garbage collection during measurement"
    )
    run_parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Show progress during benchmark run"
    )
    run_parser.add_argument(
        "--name", metavar="NAME",
        help="Override benchmark name (default: script filename)"
    )

    # --- compare subcommand ---
    cmp_parser = subparsers.add_parser(
        "compare",
        help="Compare two benchmark result JSON files",
        description=(
            "Load two JSON baseline files and compare performance.\n"
            "Exits with code 1 if regressions are found (use --no-fail to suppress)."
        ),
    )
    cmp_parser.add_argument("current", help="Current benchmark results (JSON file)")
    cmp_parser.add_argument("baseline", help="Baseline benchmark results (JSON file)")
    cmp_parser.add_argument(
        "--threshold", "-t", type=float, default=10.0, metavar="PCT",
        help="Percent slower that counts as a regression (default: 10.0)"
    )
    cmp_parser.add_argument(
        "--format", "-f", choices=["terminal", "json", "markdown"],
        default="terminal", dest="fmt",
        help="Output format (default: terminal)"
    )
    cmp_parser.add_argument(
        "--no-fail", action="store_true",
        help="Do not exit with code 1 when regressions are found"
    )
    cmp_parser.add_argument(
        "--output", "-o", metavar="FILE",
        help="Save output to file (default: stdout)"
    )

    # --- version subcommand ---
    subparsers.add_parser("version", help="Show version and credits")

    return parser


def _write_output(content: str, output_file: Optional[str]) -> None:
    """Write content to stdout or a file."""
    if output_file:
        out_path = Path(output_file)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Output saved to: {output_file}", file=sys.stderr)
    else:
        print(content)


def _cmd_run(args: argparse.Namespace) -> int:
    """Handle 'benchmarksuite run' command."""
    script_path = Path(args.script)
    if not script_path.exists():
        print(f"[ERROR] Script not found: {args.script}", file=sys.stderr)
        return 2
    if not script_path.suffix == ".py":
        print(f"[WARNING] File does not have .py extension: {args.script}", file=sys.stderr)

    bench_name = args.name or script_path.name

    try:
        config = BenchmarkConfig(
            iterations=args.iterations,
            warmup=args.warmup,
            disable_gc=not args.no_gc_disable,
        )
    except ValueError as exc:
        print(f"[ERROR] Invalid configuration: {exc}", file=sys.stderr)
        return 2

    suite = BenchmarkSuite(f"CLI: {bench_name}", config=config)
    suite.add_script(
        str(script_path),
        name=bench_name,
        iterations=args.iterations,
        warmup=args.warmup,
    )

    if args.verbose:
        print(f"Benchmarking: {args.script}", file=sys.stderr)
        print(f"Iterations: {args.iterations} | Warmup: {args.warmup}", file=sys.stderr)

    result = suite.run(verbose=args.verbose)

    # Format output
    if args.fmt == "terminal":
        content = TerminalReporter.format_suite(result)
    elif args.fmt == "json":
        content = JSONReporter.format_suite(result)
    elif args.fmt == "markdown":
        content = MarkdownReporter.format_suite(result)
    elif args.fmt == "csv":
        content = CSVReporter.format_suite(result)
    else:
        content = TerminalReporter.format_suite(result)

    _write_output(content, getattr(args, "output", None))

    # Save baseline if requested
    if args.save_baseline:
        save_baseline(result, args.save_baseline)
        print(f"Baseline saved to: {args.save_baseline}", file=sys.stderr)

    return 0 if result.failed_count == 0 else 1


def _cmd_compare(args: argparse.Namespace) -> int:
    """Handle 'benchmarksuite compare' command."""
    try:
        current = load_baseline(args.current)
    except (FileNotFoundError, ValueError) as exc:
        print(f"[ERROR] Cannot load current: {exc}", file=sys.stderr)
        return 2

    try:
        baseline = load_baseline(args.baseline)
    except (FileNotFoundError, ValueError) as exc:
        print(f"[ERROR] Cannot load baseline: {exc}", file=sys.stderr)
        return 2

    comp = compare_baselines(current, baseline, threshold_percent=args.threshold)

    if args.fmt == "terminal":
        content = TerminalReporter.format_comparison(comp)
    elif args.fmt == "json":
        content = JSONReporter.format_comparison(comp)
    elif args.fmt == "markdown":
        content = MarkdownReporter.format_comparison(comp)
    else:
        content = TerminalReporter.format_comparison(comp)

    _write_output(content, getattr(args, "output", None))

    if comp.has_regressions and not args.no_fail:
        return 1
    return 0


def _cmd_version() -> int:
    """Handle 'benchmarksuite version' command."""
    print(f"BenchmarkSuite {__version__}")
    print(f"Built by: {__author__}")
    print(f"Owner: {__owner__}")
    print(f"Python: {sys.version}")
    print("Dependencies: None (stdlib only)")
    print("")
    print("Part of Team Brain ToolForge - 76 tools and counting!")
    return 0


def main() -> int:
    """Main CLI entry point."""
    parser = _build_cli()
    args = parser.parse_args()

    try:
        if args.command == "run":
            return _cmd_run(args)
        elif args.command == "compare":
            return _cmd_compare(args)
        elif args.command == "version":
            return _cmd_version()
        else:
            parser.print_help()
            return 1
    except KeyboardInterrupt:
        print("\n[INTERRUPTED] Benchmark cancelled by user.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"[ERROR] Unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
