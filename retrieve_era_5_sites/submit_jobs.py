from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

import pandas as pd


HERE = Path(__file__).resolve().parent

SITES_IN = HERE / "sites_coor_phase2.csv"
SITES_FOR_SCRIPTS = HERE / "sites.csv"

PREC_SCRIPT = HERE / "retrieve_and_process_data_sites_prec_1api_era5land.py"
TEMP_SCRIPT = HERE / "retrieve_and_process_data_sites_temp_2api_era5land.py"

RUNS_DIR = HERE / "runs"


@dataclass
class SubmitConfig:
    run_id: str
    created_at: str
    batch_size: int
    years: list[int]
    scripts: dict[str, str]
    sites_csv_in: str
    sites_csv_for_scripts: str
    n_sites: int
    slurm: dict[str, str]


def _run_id() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _load_sites() -> pd.DataFrame:
    sites = pd.read_csv(SITES_IN)
    required = {"site", "latitude", "longitude"}
    missing = required - set(sites.columns)
    if missing:
        raise ValueError(f"{SITES_IN.name} missing columns: {sorted(missing)}")

    sites = sites.copy()
    sites["site"] = sites["site"].astype(int)
    sites["latitude"] = sites["latitude"].astype(float)
    sites["longitude"] = sites["longitude"].astype(float)
    sites = sites.sort_values("site").reset_index(drop=True)
    return sites


def _write_manifest(cfg: SubmitConfig, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifest.json").write_text(json.dumps(asdict(cfg), indent=2) + "\n")


def _sbatch_header(job_name: str, out_file: Path) -> str:
    # Keep these aligned with your typical CDS download jobs.
    return "\n".join(
        [
            "#!/bin/bash",
            f"#SBATCH --job-name={job_name}",
            "#SBATCH --time=72:00:00",
            "#SBATCH --nodes=1",
            "#SBATCH --ntasks=1",
            "#SBATCH --cpus-per-task=2",
            "#SBATCH --mem=8G",
            f"#SBATCH --output={out_file}",
            "",
            "set -euo pipefail",
            "",
        ]
    )


def _sbatch_body(script: Path, start: int, end: int, years: list[int], conda_env_path: str) -> str:
    # NOTE: cdsapi must be available *inside* this conda env.
    years_str = " ".join(str(y) for y in years)
    return "\n".join(
        [
            'export PYTHONPATH="${PYTHONPATH:-}"',
            'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"',
            "",
            '# Activate conda without relying on environment modules',
            'CONDA_BASE="$('
            'command -v mamba >/dev/null 2>&1 && mamba info --base'
            ' || conda info --base'
            ')"',
            'source "${CONDA_BASE}/etc/profile.d/conda.sh"',
            f"conda activate {conda_env_path}",
            "",
            "# Log versions for reproducibility",
            "conda list cdsapi || true",
            "python -c \"import cdsapi, sys; print('python', sys.version); print('cdsapi', getattr(cdsapi, '__version__', 'unknown'))\"",
            "",
            f"cd {HERE}",
            f"python {script} {start} {end} {years_str}",
            "",
        ]
    )


def submit_batches(
    *,
    run_dir: Path,
    script: Path,
    dataset_tag: Literal["prec", "temp"],
    total_sites: int,
    batch_size: int,
    years: list[int],
    conda_env_path: str,
) -> None:
    for start in range(0, total_sites, batch_size):
        end = min(start + batch_size - 1, total_sites - 1)
        job_name = f"era5land_{dataset_tag}_{start}"
        out_file = run_dir / f"{job_name}.out"
        sbatch_file = run_dir / f"sbatch_{job_name}.sh"

        sbatch_contents = _sbatch_header(job_name, out_file) + _sbatch_body(
            script=script, start=start, end=end, years=years, conda_env_path=conda_env_path
        )
        sbatch_file.write_text(sbatch_contents)

        print(f"Submitting {job_name}: {start}..{end}")
        subprocess.run(["sbatch", str(sbatch_file)], check=True)


def main() -> None:
    # ---- User-editable settings ----
    batch_size = 1
    years = [2022]          # years to download; passed to the retrieve scripts
    conda_env_path = "/home/tbellagio/miniforge3/envs/climate_download"

    submit_prec = True
    submit_temp = True
    # --------------------------------

    if not PREC_SCRIPT.exists():
        raise FileNotFoundError(PREC_SCRIPT)
    if not TEMP_SCRIPT.exists():
        raise FileNotFoundError(TEMP_SCRIPT)

    RUNS_DIR.mkdir(exist_ok=True)

    sites = _load_sites()
    sites.to_csv(SITES_FOR_SCRIPTS, index=False)

    run_id = _run_id()
    run_dir = RUNS_DIR / run_id

    cfg = SubmitConfig(
        run_id=run_id,
        created_at=datetime.now().isoformat(timespec="seconds"),
        batch_size=batch_size,
        years=years,
        scripts={"prec": str(PREC_SCRIPT), "temp": str(TEMP_SCRIPT)},
        sites_csv_in=str(SITES_IN),
        sites_csv_for_scripts=str(SITES_FOR_SCRIPTS),
        n_sites=len(sites),
        slurm={
            "conda_env_path": conda_env_path,
            "time": "72:00:00",
            "cpus_per_task": "2",
            "mem": "8G",
        },
    )
    _write_manifest(cfg, run_dir)

    print("Run directory:", run_dir)
    print("Wrote:", run_dir / "manifest.json")
    print("n_sites:", len(sites))

    if submit_prec:
        submit_batches(
            run_dir=run_dir,
            script=PREC_SCRIPT,
            dataset_tag="prec",
            total_sites=len(sites),
            batch_size=batch_size,
            years=years,
            conda_env_path=conda_env_path,
        )

    if submit_temp:
        submit_batches(
            run_dir=run_dir,
            script=TEMP_SCRIPT,
            dataset_tag="temp",
            total_sites=len(sites),
            batch_size=batch_size,
            years=years,
            conda_env_path=conda_env_path,
        )

    print("Done submitting.")


if __name__ == "__main__":
    main()

