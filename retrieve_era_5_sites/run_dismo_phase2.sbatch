#!/bin/bash
# Usage: sbatch --export=YEAR=2022 run_dismo_phase2.sbatch
#        sbatch --export=YEAR=2021 run_dismo_phase2.sbatch
#SBATCH --job-name=dismo_phase2
#SBATCH --time=01:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --output=logs/dismo_phase2_%j.out
#SBATCH --error=logs/dismo_phase2_%j.err

set -eo pipefail

: "${YEAR:?Set YEAR when submitting, e.g. sbatch --export=YEAR=2022 $0}"

mkdir -p logs

CONDA_BASE="$(
  command -v mamba >/dev/null 2>&1 && mamba info --base || conda info --base
)"
# shellcheck source=/dev/null
source "${CONDA_BASE}/etc/profile.d/conda.sh"
conda activate r-environment
export PATH="${CONDA_PREFIX}/bin:${PATH}"

RSCRIPT="${CONDA_PREFIX}/bin/Rscript"
if [[ ! -x "${RSCRIPT}" ]]; then
  echo "ERROR: R not found at ${RSCRIPT}. Install R in this env, e.g.:"
  echo "  conda activate r-environment && conda install -c conda-forge r-base r-dismo"
  exit 1
fi

echo "YEAR=${YEAR}"
echo "Using Rscript: ${RSCRIPT}"
"${RSCRIPT}" --version

# R reads climate_prec_sites_year_${YEAR}.csv etc. from cwd (same layout as postproc_sites_phase2.ipynb)
AGG_DIR="/home/tbellagio/scratch/climate_grenet/phase2/retrieve_era_5_sites/postproc_outputs/climate_agg_files_phase2"
cd "${AGG_DIR}"

echo "Working directory: $(pwd)"
ls -la "climate_prec_sites_year_${YEAR}.csv" "climate_max_temp_sites_year_${YEAR}.csv" "climate_min_temp_sites_year_${YEAR}.csv" || {
  echo "ERROR: Expected CSVs not found in ${AGG_DIR}. Sync from local or run the notebook on cluster."
  exit 1
}

# Prefer conda binary stack (terra/GDAL); install.packages from source often fails on clusters.
"${RSCRIPT}" -e 'stopifnot(requireNamespace("dismo", quietly=TRUE))' || {
  echo "ERROR: package dismo not installed. On the login node, run once:"
  echo "  conda activate r-environment && conda install -c conda-forge r-dismo"
  exit 1
}

"${RSCRIPT}" /home/tbellagio/scratch/climate_grenet/phase2/retrieve_era_5_sites/run_dismo_bioclim_calc_sites.R "${YEAR}"
