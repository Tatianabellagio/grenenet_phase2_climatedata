# grenenet_phase2_climatedata

Climate data pipeline for [GrENE-Net](http://grene-net.org/) phase 2 experimental sites. Downloads hourly ERA5-Land reanalysis data via the Copernicus CDS API, aggregates to monthly summaries, and computes bioclimatic variables (BIO1–BIO19) using the R package `dismo`. Designed to run on an HPC cluster with SLURM.

---

## Pipeline overview

```
sites_coor_phase2.csv
        │
        ▼
 [1] submit_jobs.py          — batch CDS downloads via SLURM (precipitation + temperature)
        │
        ▼
 [2] retrieve_*_era5land.py  — ERA5-Land hourly data (~9 km), month by month
        │                       → data_raw_nc/{year}/era5_site_*_{prec|temp}.nc
        ▼
 [3] postproc_sites_phase2.ipynb  — monthly summaries + three pivot CSVs per year
        │
        ▼
 [4] run_dismo_bioclim_calc_sites.R  — BIO1–BIO19 per site via dismo::biovars()
                                        → bio_clim_vars_sites_new{year}.csv
```

---

## Repository structure

```
retrieve_era_5_sites/
├── sites_coor_phase2.csv                          # Site coordinates (10 sites)
├── submit_jobs.py                                 # SLURM batch submission
├── retrieve_and_process_data_sites_prec_*         # CDS API download — precipitation
├── retrieve_and_process_data_sites_temp_*         # CDS API download — temperature
├── run_dismo_bioclim_calc_sites.R                 # Bioclim variable calculation
├── run_dismo_phase2.sbatch                        # SLURM template for the R step
└── postproc_outputs/                              # Monthly CSVs and bioclim outputs
postproc_sites_phase2.ipynb                        # Post-processing and QA
```

---

## Usage

### Step 1 — Configure site list

Edit `retrieve_era_5_sites/sites_coor_phase2.csv` with columns: `site`, `latitude`, `longitude`.

### Step 2 — Download ERA5-Land (SLURM)

Edit the user block in `submit_jobs.py` (target years, batch size, conda env path), then:

```bash
cd retrieve_era_5_sites/
python submit_jobs.py
```

Manual run (no SLURM):
```bash
python retrieve_and_process_data_sites_prec_1api_era5land.py 0 2 2022
python retrieve_and_process_data_sites_temp_2api_era5land.py 0 2 2022
```

### Step 3 — Post-process

Set `YEAR` and `YEARS` in the configuration cell of `postproc_sites_phase2.ipynb`, then run the notebook.

### Step 4 — Bioclim variables

```bash
# Direct
Rscript run_dismo_bioclim_calc_sites.R 2022

# Via SLURM (recommended)
sbatch --export=YEAR=2022 run_dismo_phase2.sbatch
```

---

## Prerequisites

- **CDS API:** valid `~/.cdsapirc` credentials ([Copernicus CDS setup](https://cds.climate.copernicus.eu/how-to-api))
- **Python:** `cdsapi`, `pandas`, `xarray`, `netcdf4`
- **R:** `dismo`, `reshape2`

---

## Outputs

| File | Content |
|------|---------|
| `climate_prec_sites_year_{year}.csv` | Monthly total precipitation (mm) |
| `climate_max_temp_sites_year_{year}.csv` | Monthly max 2 m temperature (°C) |
| `climate_min_temp_sites_year_{year}.csv` | Monthly min 2 m temperature (°C) |
| `bio_clim_vars_sites_new{year}.csv` | BIO1–BIO19 per site |
