#!/bin/bash
#SBATCH --job-name=dismo_2021
#SBATCH --time=01:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --output=logs/dismo_2021_%j.out
#SBATCH --error=logs/dismo_2021_%j.err

set -eo pipefail

mkdir -p logs

source "$(mamba info --base)/etc/profile.d/conda.sh"
conda activate r-environment   # <-- change this to the env where Rscript exists

echo "Rscript:"
which Rscript
Rscript --version

# The R script expects CSVs in the working directory:
# climate_prec_sites_year_2021.csv etc.
cd /home/tbellagio/scratch/climate_grenet/phase2/climate_agg_files_phase2

Rscript -e "if (!requireNamespace('dismo', quietly=TRUE)) install.packages('dismo', repos='https://rspatial.r-universe.dev')"

Rscript /home/tbellagio/scratch/climate_grenet/phase2/retrieve_era_5_sites/run_dismo_bioclim_calc_sites.R 2022