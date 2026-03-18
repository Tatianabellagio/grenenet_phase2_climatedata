#!/bin/bash
#SBATCH --job-name=era5land_prec_4
#SBATCH --time=72:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --output=/carnegie/nobackup/scratch/tbellagio/climate_grenet/phase2/retrieve_era_5_sites/runs/20260317_212911/era5land_prec_4.out

set -euo pipefail
export PYTHONPATH="${PYTHONPATH:-}"
export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"

# Activate conda without relying on environment modules
CONDA_BASE="$(command -v mamba >/dev/null 2>&1 && mamba info --base || conda info --base)"
source "${CONDA_BASE}/etc/profile.d/conda.sh"
conda activate /home/tbellagio/miniforge3/envs/climate_download

# Log versions for reproducibility
conda list cdsapi || true
python -c "import cdsapi, sys; print('python', sys.version); print('cdsapi', getattr(cdsapi, '__version__', 'unknown'))"

cd /carnegie/nobackup/scratch/tbellagio/climate_grenet/phase2/retrieve_era_5_sites
python /carnegie/nobackup/scratch/tbellagio/climate_grenet/phase2/retrieve_era_5_sites/retrieve_and_process_data_sites_prec_1api_era5land.py 4 4
