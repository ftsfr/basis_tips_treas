"""
Doit build file for TIPS-Treasury Basis pipeline.
"""

import os
import platform
import sys
from pathlib import Path

import chartbook
from doit.exceptions import TaskFailed
from doit.tools import run_once

sys.path.insert(1, "./src/")


# Bloomberg Terminal check - runs at module load time
def _check_bloomberg_terminal():
    """
    Pull from Bloomberg only when asked to: BLOOMBERG_TERMINAL_OPEN=1.

    Without it, `doit` uses the Bloomberg data in _data and asks nothing. SKIP_BLOOMBERG=1
    turns the pull off even when BLOOMBERG_TERMINAL_OPEN is set.
    """

    def is_set(name):
        return os.environ.get(name, "").lower() in ("true", "1", "yes")

    return is_set("BLOOMBERG_TERMINAL_OPEN") and not is_set("SKIP_BLOOMBERG")


BLOOMBERG_AVAILABLE = _check_bloomberg_terminal()

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"
OUTPUT_DIR = BASE_DIR / "_output"
DATAFRAME_DOCS = sorted(Path("docs_src/dataframes").glob("*.md"))
OS_TYPE = "nix" if platform.system() != "Windows" else "windows"

# A download that fails stops only the tasks that need it.
DOIT_CONFIG = {"continue": True}



## Helpers for handling Jupyter Notebook tasks
os.environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"


# fmt: off
def jupyter_execute_notebook(notebook_path):
    return f"jupyter nbconvert --execute --to notebook --ClearMetadataPreprocessor.enabled=True --inplace {notebook_path}"
def jupyter_to_html(notebook_path, output_dir=OUTPUT_DIR):
    return f"jupyter nbconvert --to html --output-dir={output_dir} {notebook_path}"
# fmt: on


def mv(from_path, to_path):
    from_path = Path(from_path)
    to_path = Path(to_path)
    to_path.mkdir(parents=True, exist_ok=True)
    if OS_TYPE == "nix":
        command = f"mv {from_path} {to_path}"
    else:
        command = f"move {from_path} {to_path}"
    return command


def _use_bloomberg_data_on_disk(*files):
    """The pull task of a run without a pull: nothing to do, or a clear stop if a file is missing."""
    missing = [Path(file).name for file in files if not Path(file).exists()]
    message = (
        f"Not in _data: {', '.join(missing)}. This data comes from Bloomberg. Copy the files into "
        "_data, or open the Bloomberg Terminal and pull them: "
        "BLOOMBERG_TERMINAL_OPEN=1 uv run --extra bloomberg doit"
    )
    return {
        "actions": [lambda: TaskFailed(message)] if missing else [],
        "verbosity": 2,
        "task_dep": ["config"],
    }


def task_config():
    """Create directories for data and output."""
    def create_dirs():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return {
        "actions": [create_dirs],
        "targets": [DATA_DIR, OUTPUT_DIR],
        # doit cannot fingerprint a folder, so without this the task would run every time.
        "uptodate": [run_once],
        "verbosity": 2,
    }


def task_pull_fed_yield_curve():
    """Pull zero-coupon Treasury yields from the Federal Reserve (public)."""
    return {
        "actions": ["python src/pull_fed_yield_curve.py"],
        "file_dep": ["src/pull_fed_yield_curve.py"],
        "targets": [DATA_DIR / "fed_yield_curve.parquet"],
        "verbosity": 2,
        "task_dep": ["config"],
    }


def task_pull_fed_tips_yield_curve():
    """Pull zero-coupon TIPS yields from the Federal Reserve (public)."""
    return {
        "actions": ["python src/pull_fed_tips_yield_curve.py"],
        "file_dep": ["src/pull_fed_tips_yield_curve.py"],
        "targets": [DATA_DIR / "fed_tips_yield_curve.parquet"],
        "verbosity": 2,
        "task_dep": ["config"],
    }


def task_pull_bbg_inflation_swaps():
    """Pull Treasury inflation swaps from Bloomberg (Bloomberg Terminal)."""
    if not BLOOMBERG_AVAILABLE:
        return _use_bloomberg_data_on_disk(DATA_DIR / "treasury_inflation_swaps.parquet")
    return {
        "actions": ["python src/pull_bbg_treasury_inflation_swaps.py"],
        "file_dep": ["src/pull_bbg_treasury_inflation_swaps.py"],
        "targets": [DATA_DIR / "treasury_inflation_swaps.parquet"],
        "verbosity": 2,
        "task_dep": ["config"],
    }


def task_calc():
    """Compute TIPS-Treasury basis."""
    return {
        "actions": ["python src/compute_tips_treasury.py"],
        "file_dep": [
            "src/compute_tips_treasury.py",
            DATA_DIR / "fed_yield_curve.parquet",
            DATA_DIR / "fed_tips_yield_curve.parquet",
            DATA_DIR / "treasury_inflation_swaps.parquet",
        ],
        "targets": [DATA_DIR / "tips_treasury_implied_rf.parquet"],
        "verbosity": 2,
        "task_dep": ["pull_fed_yield_curve", "pull_fed_tips_yield_curve", "pull_bbg_inflation_swaps"],
    }


def task_format():
    """Create FTSFR standardized datasets."""
    return {
        "actions": ["python src/create_ftsfr_datasets.py"],
        "file_dep": [
            "src/create_ftsfr_datasets.py",
            DATA_DIR / "tips_treasury_implied_rf.parquet",
        ],
        "targets": [DATA_DIR / "ftsfr_tips_treasury_basis.parquet"],
        "verbosity": 2,
        "task_dep": ["calc"],
    }


def task_generate_charts():
    """Generate charts for TIPS-Treasury basis."""
    return {
        "actions": ["python src/generate_figures.py"],
        "file_dep": [
            "src/generate_figures.py",
            DATA_DIR / "tips_treasury_implied_rf.parquet",
        ],
        "targets": [
            OUTPUT_DIR / "tips_treasury_spreads.html",
            OUTPUT_DIR / "tips_treasury_summary.csv",
        ],
        "verbosity": 2,
        "task_dep": ["calc"],
    }


def task_test():
    """Check the input data, the code and the finished dataset."""
    return {
        "actions": ["python -m pytest -q"],
        "file_dep": [
            *sorted(Path("src").glob("*.py")),
            *sorted(Path("tests").glob("*.py")),
            "chartbook.toml",
            "dodo.py",
            *DATAFRAME_DOCS,
            DATA_DIR / "fed_yield_curve.parquet",
            DATA_DIR / "fed_tips_yield_curve.parquet",
            DATA_DIR / "treasury_inflation_swaps.parquet",
            DATA_DIR / "ftsfr_tips_treasury_basis.parquet",
        ],
        "verbosity": 2,
        "task_dep": ["format"],
    }


notebook_tasks = {
    "summary_basis_tips_treas_ipynb": {
        "path": "./src/summary_basis_tips_treas_ipynb.py",
        "file_dep": [
            DATA_DIR / "ftsfr_tips_treasury_basis.parquet",
            OUTPUT_DIR / "tips_treasury_summary.csv",
        ],
        "targets": [],
    },
}
notebook_files = []
for notebook in notebook_tasks.keys():
    pyfile_path = Path(notebook_tasks[notebook]["path"])
    notebook_files.append(pyfile_path)


def task_run_notebooks():
    """Execute summary notebook and convert to HTML."""
    for notebook in notebook_tasks.keys():
        pyfile_path = Path(notebook_tasks[notebook]["path"])
        notebook_path = pyfile_path.with_suffix(".ipynb")
        yield {
            "name": notebook,
            "actions": [
                f"jupytext --to notebook --output {notebook_path} {pyfile_path}",
                jupyter_execute_notebook(notebook_path),
                jupyter_to_html(notebook_path),
                mv(notebook_path, OUTPUT_DIR),
            ],
            "file_dep": [
                pyfile_path,
                *notebook_tasks[notebook]["file_dep"],
            ],
            "targets": [
                OUTPUT_DIR / f"{notebook}.html",
                *notebook_tasks[notebook]["targets"],
            ],
            "clean": True,
            "task_dep": ["format"],
        }


def task_generate_pipeline_site():
    """Generate chartbook documentation site."""
    return {
        "actions": ["chartbook docs build -f"],
        "file_dep": [
            "chartbook.toml",
            "docs_src/replication_notes.md",
            *DATAFRAME_DOCS,
            *notebook_files,
            OUTPUT_DIR / "tips_treasury_spreads.html",
        ],
        "targets": [BASE_DIR / "docs" / "index.html"],
        "verbosity": 2,
        "task_dep": ["run_notebooks", "generate_charts"],
    }
