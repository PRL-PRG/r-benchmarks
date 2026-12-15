#!/usr/bin/env -S uv run --script --quiet
"""Defines and runs the R benchmark corpus."""

import csv
import dataclasses
from functools import cached_property
import os
import re
import sys
import shutil
from collections.abc import Sequence
from dataclasses import field
from pathlib import Path
import threading
from typing import Any, Callable, Iterable

from bench import *

_HERE = Path(__file__).resolve().parent
BENCHMARKS_FOLDER = _HERE / "benchmarks"

# ------------------------------------------------------------
# DEFAULTS
# ------------------------------------------------------------

LOCALE = {
    "LC_CTYPE": "en_US.UTF-8",
    "LC_TIME": "en_US.UTF-8",
    "LC_MONETARY": "en_US.UTF-8",
    "LC_PAPER": "en_US.UTF-8",
    "LC_ADDRESS": "C",
    "LC_MEASUREMENT": "en_US.UTF-8",
    "LC_NUMERIC": "C",
    "LC_COLLATE": "en_US.UTF-8",
    "LC_MESSAGES": "en_US.UTF-8",
    "LC_NAME": "C",
    "LC_TELEPHONE": "C",
    "LC_IDENTIFICATION": "C",
}

DEFAULT_ENV = LOCALE | {
    "OPENBLAS_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1",
    "R_LIBS": "",
    "R_LIBS_USER": "",
    "R_LIBS_SITE": "",
}


def inherit_shell_env() -> Env:
    return {
        k: os.environ[k]
        for k in [
            "PATH",
            "HOME",
            "SHELL",
            "USER",
            "TMPDIR",
            "LD_LIBRARY_PATH",
            "LANG",
            "LC_ALL",
            "LC_COLLATE",
            "TZ",
            # TODO: Should this be here?
            # Shouldn't this be passed as explicit with_env?
            "R_DISABLE_BYTECODE",
        ]
    }


def default_cmd(
    Rpath: Path,
    ctx: Context[Params],
    args: Callable[[str], Sequence[str]],
) -> Command:
    """
    `Rpath` is the path to the `R` binary (NOT `Rscript`) tha shall be executed

    `args` gets as an argument the file that should be executed and is expected
    to return as a first argument the file the run and then the rest of the arguments.
    For example
    ```python
    args("foo/bench.R") == ["myHarness.R", "foo/bench.R", "42"]
    ````
    """
    benchmark = str(BENCHMARKS_FOLDER / ctx.suite / (ctx.benchmark + ".R"))
    concrete_args = args(benchmark)

    return [
        str(Rpath),
        "--no-echo",
        "--vanilla",
        "-f",
        concrete_args[0],
        "--args",
        *concrete_args[1:],
    ]


# ------------------------------------------------------------
# SUITE DEFINITION
# ------------------------------------------------------------


ARE_WE_FAST = suite(
    "areWeFast",
    bench("bounce", arg=3000),
    bench("bounce_nonames", arg=10000),
    bench("bounce_nonames_simple", arg=10000),
    bench("mandelbrot", arg=450),
    bench("storage", arg=11),
)

REAL_THING = suite(
    "RealThing",
    bench("convolution", arg=1453),
    bench("convolution_slow", arg=1500),
    bench("convolution_v", arg=2000),
    bench("volcano", arg=1),
    bench("flexclust", arg=5),
    bench("flexclust_no_s4", arg=5),
)

# shootout: `knucleotide`, `regexdna` and `reversecomplement` read a committed
# input named after their size, `fasta/fasta<size>.txt`, so their size has to be
# one of the files that exist (10, 100, 1000..5000, 10000, 50000, 100000, 150000,
# 300000, 500000) - any other value fails to open the file rather than running
# longer.
SHOOTOUT = suite(
    "shootout",
    suite(
        "binarytrees",
        bench("binarytrees", arg=12),
        bench("binarytrees_2", arg=12),
        bench("binarytrees_naive", arg=12),
    ),
    suite(
        "fannkuch",
        bench("fannkuchredux", arg=9),
        bench("fannkuchredux_naive", arg=9),
    ),
    suite(
        "fasta",
        bench("fasta", arg=120000),
        bench("fasta_2", arg=112000),
        bench("fasta_3", arg=86000),
        bench("fasta_naive", arg=102000),
        bench("fasta_naive_2", arg=64000),
    ),
    suite(
        "fastaredux",
        bench("fastaredux", arg=150000),
        bench("fastaredux_naive", arg=110000),
    ),
    suite(
        "knucleotide",
        bench("knucleotide", arg=3000),
        bench("knucleotide_brute", arg=2000),
        bench("knucleotide_brute_2", arg=3000),
        bench("knucleotide_brute_3", arg=2000),
    ),
    suite(
        "mandelbrot",
        bench("mandelbrot_ascii", arg=1700),
        bench("mandelbrot_naive_ascii", arg=370),
        bench("mandelbrot_noout", arg=3200),
        bench("mandelbrot_noout_naive", arg=2161),
    ),
    suite(
        "nbody",
        bench("nbody", arg=25000),
        bench("nbody_2", arg=12000),
        bench("nbody_3", arg=25000),
        bench("nbody_naive", arg=25000),
        bench("nbody_naive_2", arg=25000),
    ),
    suite(
        "pidigits",
        bench("pidigits", arg=112),
    ),
    suite(
        "regexdna",
        bench("regexdna", arg=500000),
    ),
    suite(
        "reversecomplement",
        bench("reversecomplement", arg=300000),
        bench("reversecomplement_2", arg=300000),
        bench("reversecomplement_naive", arg=100000),
    ),
    suite(
        "spectralnorm",
        bench("spectralnorm", arg=220),
        bench("spectralnorm_alt", arg=4989),
        bench("spectralnorm_alt_2", arg=1200),
        bench("spectralnorm_alt_3", arg=250),
        bench("spectralnorm_alt_4", arg=318),
        bench("spectralnorm_math", arg=1200),
        bench("spectralnorm_naive", arg=303),
    ),
)

SPEED_TEST = suite(
    "SpeedTest",
    bench("prg/cholesky", arg=200),
    bench("prg/cv-basisfun", arg=31),
    bench("prg/data", arg=10),
    bench("prg/em", arg=30),
    bench("prg/gcd", arg=500),
    bench("prg/gp", arg=1),
    bench("prg/heat", arg=10),
    bench("prg/hmc/hmc1", arg=50000),
    bench("prg/hmc/hmc2", arg=25000),
    bench("prg/kernel-PCA", arg=100),
    bench("prg/lm-nn", arg=57),
    bench("prg/matexp/matexp_large", arg=20),
    bench("prg/matexp/matexp_medium", arg=30),
    bench("prg/matexp/matexp_small", arg=10),
    bench("prg/matmult/matmult_sumprd", arg=150),
    bench("prg/matmult/matmult_triplp", arg=50),
    bench("prg/mlp", arg=200),
    bench("prg/near/near_large", arg=1000),
    bench("prg/near/near_small", arg=59),
    bench("prg/primes", arg=16),
    bench("prg/Qlearn", arg=30000),
    bench("prg/sieve/sieve1", arg=1505),
    bench("prg/sieve/sieve2", arg=1000),
    bench("prg/text/text_look", arg=50000),
    bench("prg/text/text_replace", arg=1000),
)

# mathkernel: for `MMM-*` the size is the matrix dimension, but for the eight
# `*VecAdd-*` it is the **number of repetitions** of the kernel - their vector
# length is fixed at upstream's 10 million inside the .R files. One `A + B` over
# 10M doubles takes 65 ms, so a size that meant "vector length" would have to
# reach a quarter of a billion elements to be measurable, and the benchmark would
# then be reporting the memory system and its own input generation. Fixing N also
# puts each T1 and its T2 back on the same data, which is the point of the pair.
MATHKERNEL = suite(
    "mathkernel",
    bench("MMM-T1", arg=200),
    bench("MMM-T2", arg=781),
    bench("MMM-T3", arg=1600),
    bench("DoubleVecAdd-T1", arg=2),
    bench("DoubleVecAdd-T2", arg=24),
    bench("IntVecAdd-T1", arg=2),
    bench("IntVecAdd-T2", arg=16),
    bench("IntNAVecAdd-T1", arg=1),
    bench("IntNAVecAdd-T2", arg=15),
    bench("DoubleNAVecAdd-T1", arg=2),
    bench("DoubleNAVecAdd-T2", arg=24),
)

MISC = suite(
    "misc",
    bench("2DRandomWalk/rw2d1", arg=597610),
    bench("2DRandomWalk/rw2d2", arg=4838710),
    bench("2DRandomWalk/rw2d3", arg=10500000),
)

# R-benchmark-25 (ATT): the sizing arg is `runs`, the kernel repeat count. It is
# registered as 1 because the harness already repeats each benchmark; the R
# files keep the original default of 3 for standalone use. Several kernels are
# heavyweight (att1_3 ~15s, att2_4 ~25s per run).
R_BENCHMARK_25 = suite(
    "R-benchmark-25",
    bench("Matrix_calculation/att1_1", arg=3),
    bench("Matrix_calculation/att1_2", arg=3),
    bench("Matrix_calculation/att1_3", arg=1),
    bench("Matrix_calculation/att1_4", arg=2),
    bench("Matrix_calculation/att1_5", arg=1, required_packages=["Matrix"]),
    bench("Matrix_functions/att2_1", arg=4),
    bench("Matrix_functions/att2_2", arg=2),
    bench("Matrix_functions/att2_3", arg=1),
    bench("Matrix_functions/att2_4", arg=1, required_packages=["Matrix"]),
    bench("Matrix_functions/att2_5", arg=1, required_packages=["Matrix"]),
    bench("Programmation/att3_1", arg=6),
    bench("Programmation/att3_2", arg=3),
    bench("Programmation/att3_3", arg=2),
    bench("Programmation/att3_4", arg=23),
    bench("Programmation/att3_5", arg=3),
)

# riposte: the data-file benchmarks (kmeans, lr, lr_test, pca, pca-blocked, and
# smv_builtin) generate their input in setup() on first run and read it back
# afterwards; the first four need clusterGeneration/MASS to build theirs, which
# their doctor() checks. qr is intentionally omitted: it relies on riposte-VM
# semantics and cannot run under GNU R.
#
# For `histogram`, `smv_builtin` and `lr_test` the size is the **number of
# repetitions** of the kernel, not a data dimension: one tabulate over 100M
# integers is 164 ms, one sparse matvec over 10M nonzeros is 250 ms, and lr_test's
# workload is fixed by the data file it shares with lr. Growing the data instead
# would have meant gigabytes of input and tens of seconds of setup per run.
RIPOSTE = suite(
    "riposte",
    bench("black_scholes", arg=10000),
    bench("cleaning", arg=20000000),
    bench("example", arg=20000000),
    bench("filter1d", arg=10000000),
    bench("histogram", arg=9),
    bench("kmeans", arg=1000000, required_packages=["MASS"]),
    bench("lr", arg=50000, required_packages=["clusterGeneration", "MASS"]),
    bench("lr_test", arg=3, required_packages=["clusterGeneration", "MASS"]),
    bench("mandelbrot", arg=100),
    bench("pca", arg=100000, required_packages=["clusterGeneration", "MASS"]),
    bench("pca-blocked", arg=100000, required_packages=["clusterGeneration", "MASS"]),
    bench("raysphere", arg=10000000),
    bench("sample", arg=10000000),
    bench("sample_builtin", arg=10000000),
    bench("smv", arg=20000000),
    bench("smv_builtin", arg=6, required_packages=["Matrix"]),
)

ALL_SUITES = (
    suite(
        "",
        ARE_WE_FAST,
        REAL_THING,
        SHOOTOUT,
        SPEED_TEST,
        MATHKERNEL,
        MISC,
        R_BENCHMARK_25,
        RIPOSTE,
    )
    .with_cwd(lambda ctx: BENCHMARKS_FOLDER / ctx.suite)
    .with_env(DEFAULT_ENV)
)


# ------------------------------------------------------------
# DEFAULT AUTOMATIC PACKAGE INSTALLATION
# ------------------------------------------------------------
def install_packages(
    packages: list[str],
    *,
    Rpath: Path,
    lib: Path,
    remote: str = "http://cran.r-project.org",
) -> InvocationResult:
    packages_list = ",".join(f'"{p}"' for p in packages)
    packages_v = f"c({packages_list})"

    ncpus = os.cpu_count() or 1

    lib.mkdir(parents=True, exist_ok=True)
    lib_r = lib.as_posix()  # in R's code: no Windows backslashes

    script = f"""
    repos <- getOption("repos")
    repos["CRAN"] <- "{remote}"

    install.packages({packages_v}, repos = repos, Ncpus = {ncpus}, lib = "{lib_r}")

    m <- setdiff({packages_v}, rownames(installed.packages(lib.loc = "{lib_r}")))
    if (length(m)) stop("Missing packages: ", paste(m, collapse=","))
    """

    cmd = [str(Rpath), "--no-echo", "--vanilla", "-e", script]

    return execute(
        command=cmd,
        cwd=Path.cwd(),
        inherit_env=True,
    )


def get_installed_packages(
    Rpath: Path,
    lib: Path,
) -> list[str]:
    res = execute(
        command=[
            str(Rpath),
            "--no-echo",
            "--vanilla",
            "-e",
            f"""cat(rownames(installed.packages(lib.loc = "{lib.as_posix()}")), sep="\\n")""",
        ],
        cwd=Path.cwd(),
        inherit_env=True,
    )

    if res.returncode != 0:
        raise BenchError(
            "Problem while trying to get the installed packages:\n" + res.stderr
        )

    return list(
        filter(
            lambda p: p != "",
            map(
                lambda p: p.strip(),
                res.stdout.splitlines(),
            ),
        )
    )


class InstallPackagesHook(Hook):
    # Appart from the script not installing things twice,
    # the hook also keeps a set of already installed packages
    # which is faster than waiting for R to assert they have been installed
    installed: set[str]
    lock: threading.Lock

    Rpath: Path
    library_path: Path
    remote: str

    def __init__(
        self,
        Rpath: Path,
        library_path: Path,
        remote: str = "http://cran.r-project.org",
    ) -> None:
        self.installed = set(get_installed_packages(Rpath, library_path))
        self.lock = threading.Lock()

        self.Rpath = Rpath
        self.library_path = library_path
        self.remote = remote

    def setup(self, benchmark: Benchmark) -> None:
        packages: list[str] | None = benchmark.data.get("required_packages")
        if packages is None:
            return

        if self.installed.issuperset(packages):
            return

        with self.lock:
            if self.installed.issuperset(packages):
                return

            print("Downloading packages: " + ",".join(packages))

            res = install_packages(
                packages,
                Rpath=self.Rpath,
                lib=self.library_path,
                remote=self.remote,
            )

            if res.returncode != 0:
                raise BenchError(
                    f"Failed to install packages {','.join(packages)}.\n" + res.stderr
                )

            self.installed = self.installed.union(packages)


# ------------------------------------------------------------
# DEFAULT HARNESS INSTRUMENTATION
# ------------------------------------------------------------


class RbenchHarnessSuccess:
    COMPLETED = re.compile(r"iteration \d+ completed in ")

    def __call__(self, result: InvocationResult) -> str | None:
        verdict = default_success(result)
        if verdict is None and not self.COMPLETED.search(result.stdout or ""):
            return "no iterations parsed from harness output"
        return verdict


class RbenchHarnessMetric(Metric):
    REGEX = re.compile(
        r"^====== .+?, iteration (?P<iteration>\d+) completed in (?P<runtime>-?\d+\.\d{3}) ms "
        r"\(gc (?P<gc>-?\d+\.\d{3}) ms, forced-gc (?P<forced_gc>-?\d+\.\d{3}) ms, cpu (?P<cpu>-?\d+\.\d{3}) ms"
        r"(?:, instructions (?P<instructions>-?\d+), cycles (?P<cycles>-?\d+))?\) ======$",
        re.MULTILINE,
    )

    def __init__(self):
        super().__init__(
            "",
            unit="ms",
            direction="lower better",
        )

    def process(self, data: InvocationResult) -> Iterable[Sample]:
        if data.stdout is None:
            return

        for m in self.REGEX.finditer(data.stdout):
            iteration = int(m["iteration"])

            for group in ["runtime", "gc", "forced_gc", "cpu"]:
                yield self.get_sample(
                    float(m[group]),
                    metric=group,
                    iteration=iteration,
                )
            # with RBENCH_COUNTERS (harness.R)
            for group in ["instructions", "cycles"]:
                if m[group] is not None:
                    yield self.get_sample(
                        float(m[group]),
                        metric=group,
                        unit="count",
                        iteration=iteration,
                    )


def harness_default_cmd(
    Rpath: Path,
    profile: Path | None,
    ctx: Context[Params],
) -> Command:
    return default_cmd(
        Rpath,
        ctx,
        lambda file: [
            str(BENCHMARKS_FOLDER / "harness.R"),
            file,
            str(ctx.params.iterations),
            str(ctx.data.arg),
            *((str(profile),) if profile is not None else ()),
        ],
    )


# ------------------------------------------------------------
# DEFAULT MAIN
# ------------------------------------------------------------

# Fixed so the shuffled order is reproducible across sessions and drivers.
SHUFFLE_SEED = 20260810


def default_R():
    help_string = (
        "A path to the R binary. If R is in path, it is used as default. "
        "Otherwise it needs to be specified"
    )
    R = shutil.which("R")
    if R is None:
        return field(
            metadata={
                "required": True,
                "help": help_string,
            },
        )
    else:
        return field(
            default=Path(R),
            metadata={"help": help_string},
        )


PACKAGES_GROUP = ParamsGroup("packages control")


class RbenchSingleRParams(Params):
    R: Path = default_R()
    remote: str = field(
        default="http://cran.r-project.org",
        metadata={
            "help": "What remote should be used for downloading packages",
            "group": PACKAGES_GROUP,
        },
    )
    library_path: Path | None = field(
        default=None,
        metadata={
            "help": "The path to the library. If not specified, uses $(R RHOME)/library",
            "group": PACKAGES_GROUP,
        },
    )

    @cached_property  # makes it a singleton
    def get_install_packages_hook(self) -> InstallPackagesHook:
        return InstallPackagesHook(
            Rpath=self.R,
            library_path=self.get_library_path,
            remote=self.remote,
        )

    @cached_property
    def get_library_path(self) -> Path:
        if self.library_path is not None:
            return self.library_path.resolve()

        res = execute(
            [str(self.R), "RHOME"],
            cwd=Path.cwd(),
            inherit_env=True,
        )

        r_home = res.stdout.strip()
        if res.returncode != 0 or r_home == "":
            raise BenchError("Could not determine RHOME")

        return Path(r_home).resolve() / "library"


class RbenchHarnessParams(SharedBenchParams, RbenchSingleRParams):
    runs: int = field(
        default=3,
        metadata={
            "metavar": "N",
            "help": "Measure each benchmark in N separate R processes.",
        },
    )
    iterations: int = field(
        default=5,
        metadata={
            "metavar": "N",
            "help": "Iterations inside each run.",
        },
    )
    warmups: int = field(
        default=2,
        metadata={
            "metavar": "N",
            "help": "Number of iterations discarded at the start of each run.",
        },
    )
    profile: Path | None = field(
        default=None,
        metadata={
            "help": "A file sourced before running the harness.",
        },
    )


# TODO: Upon stats landing in upstream `bench`, change this
class InProcessWarmup(Controller):
    "Flag the first `warmups` iterations of every execution as warm-up."

    def __init__(self, warmups: int) -> None:
        super().__init__()
        self.warmups = warmups

    def extract_execution(
        self, b: Benchmark, result: InvocationResult, run: int
    ) -> Execution:
        e = super().extract_execution(b, result, run)
        its = [
            dataclasses.replace(it, warmup=True) if i < self.warmups else it
            for i, it in enumerate(e.iterations)
        ]
        return dataclasses.replace(e, iterations=its)


DEFAULT_APP = (
    bench_app(params=RbenchHarnessParams)
    .add(
        ALL_SUITES.with_shuffle(SHUFFLE_SEED).with_env(
            lambda ctx: {"R_LIBS": str(ctx.params.get_library_path)}
        )
    )
    # Cmd
    .with_command(
        lambda ctx: harness_default_cmd(
            ctx.params.R,
            ctx.params.profile,
            ctx,
        )
    )
    # Download dependencies
    .with_hook(lambda ctx: ctx.params.get_install_packages_hook)
    # Control
    .with_runs(lambda ctx: FixedRuns(ctx.params.runs))
    .with_controller(lambda ctx: InProcessWarmup(ctx.params.warmups))
    # Result
    .with_success(RbenchHarnessSuccess())
    .with_metric(RbenchHarnessMetric(), Time(), max_rss())
    .with_probe(SystemProbe())
    .with_summary((ByBenchmarkMetricSummary() & ComparisonSummary()))
)

if __name__ == "__main__":
    r = DEFAULT_APP.main()
    if len(r.failures) != 0:
        sys.exit(1)
