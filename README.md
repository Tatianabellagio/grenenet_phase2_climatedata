# phase2 — ERA5-Land climate data pipeline for GRENE-net sites

Downloads hourly ERA5-Land reanalysis data for experimental field sites, aggregates it to monthly summaries, and prepares inputs for bioclimatic variables (BIO1–BIO19) with the R package `dismo`.

---

## Repository structure

```
phase2/
├── retrieve_era_5_sites/
│   ├── sites_coor_phase2.csv                          # site coordinates (10 sites)
│   ├── submit_jobs.py                                 # SLURM: batch CDS downloads (prec + temp)
│   ├── retrieve_and_process_data_sites_prec_1api_era5land.py
│   ├── retrieve_and_process_data_sites_temp_2api_era5land.py
│   ├── run_dismo_bioclim_calc_sites.R                 # R: BIO1–BIO19 (year as CLI arg)
│   ├── run_dismo_phase2.sbatch                        # SLURM template for the R step
│   ├── era5_land_phase2.ipynb                         # optional run log / notes
│   ├── data_raw_nc/
│   │   ├── {year}/
│   │   │   └── era5_site_{site}_{year}_{month}_{prec|temp}.nc
│   │   └── unpacked/                                  # inner NetCDF when CDS ships ZIP as .nc
│   └── postproc_outputs/
│       ├── phase2_sites_monthly_*_era5land.csv
│       ├── phase2_sites_monthly_climate_era5land.csv
│       └── climate_agg_files_phase2/
│           ├── climate_prec_sites_year_{year}.csv
│           ├── climate_max_temp_sites_year_{year}.csv
│           ├── climate_min_temp_sites_year_{year}.csv
│           └── bio_clim_vars_sites_new{year}.csv      # from R (dismo)
└── postproc_sites_phase2.ipynb                        # post-processing + QA checks
```

---

## Pipeline overview

```
sites_coor_phase2.csv
        │
        ▼
 [1] submit_jobs.py (cluster login node)
        │  Writes runs/<run_id>/manifest.json; submits SLURM jobs in site *batches*
        ▼
 [2] retrieve_*_era5land.py
        │  CDS API — ERA5-Land (~9 km), month-by-month requests
        │  → data_raw_nc/{year}/era5_site_*_{prec|temp}.nc
        │
        ▼
 [3] postproc_sites_phase2.ipynb
        │  Monthly summaries; ZIP-as-.nc → unpack to data_raw_nc/unpacked/
        │  → postproc_outputs/ and climate_agg_files_phase2/ (three pivot CSVs per year)
        │
        ▼
 [4] run_dismo_bioclim_calc_sites.R (often via run_dismo_phase2.sbatch)
        │  dismo::biovars() from the three pivot tables
        │  → bio_clim_vars_sites_new{year}.csv (next to the pivot CSVs)
```

---

## File types

### Raw files — `data_raw_nc/{year}/`

Hourly fields for a small bounding box (±0.05°) around each site, one file per site × year × month × variable.

Copernicus may deliver a **ZIP** whose filename ends in `.nc`. The postproc notebook treats those as archives, extracts `data_0.nc` (or the first `*.nc` inside) into `data_raw_nc/unpacked/`, then opens with `xr.open_dataset(..., engine="netcdf4")`.

### Pivot CSVs — `postproc_outputs/climate_agg_files_phase2/`

Three tables per year (rows = sites, columns = months 1–12). These are the **direct inputs** to `run_dismo_bioclim_calc_sites.R`.

| File | Content | Units |
|------|---------|--------|
| `climate_prec_sites_year_{year}.csv` | monthly total precipitation | mm |
| `climate_max_temp_sites_year_{year}.csv` | monthly max 2 m temperature | °C |
| `climate_min_temp_sites_year_{year}.csv` | monthly min 2 m temperature | °C |

### Bioclim output — `bio_clim_vars_sites_new{year}.csv`

BIO1–BIO19 per site (`site` column preserved), written by the R script in the working directory used at run time.

---

## Prerequisites

- **CDS:** valid `~/.cdsapirc` with your API credentials (format per [Copernicus CDS](https://cds.climate.copernicus.eu/how-to-api)).
- **Python:** conda env (e.g. `climate_download`) with `cdsapi`, `pandas`, `xarray`, `netcdf4`.
- **Cluster jobs:** `submit_jobs.py` uses a conda env path you set inside the script (activate `climate_download` or equivalent).
- **R step:** conda env with R, `dismo`, and `reshape2` (e.g. `r-environment` as in `run_dismo_phase2.sbatch`).

---

## Step 1 — Site list

Edit `retrieve_era_5_sites/sites_coor_phase2.csv`: columns `site`, `latitude`, `longitude`.

---

## Step 2 — Download ERA5-Land (SLURM)

Edit **`submit_jobs.py`** (user block near `main()`):

- `years = [2022]` — target calendar years  
- `batch_size` — sites per job (e.g. `1` or `3`)  
- `conda_env_path` — path to the Python env that has `cdsapi` on **your** cluster  

Then on the **login node**:

```bash
cd retrieve_era_5_sites/
python submit_jobs.py
```

This creates `runs/<timestamp>/`, writes `manifest.json`, and submits jobs for precipitation and temperature (toggle `submit_prec` / `submit_temp` if needed).

**Manual run (no SLURM),** from `retrieve_era_5_sites/` with `sites.csv` present:

```bash
python retrieve_and_process_data_sites_prec_1api_era5land.py 0 2 2022
python retrieve_and_process_data_sites_temp_2api_era5land.py 0 2 2022
```

Arguments: `start_index`, `end_index`, then year(s). Move outputs into `data_raw_nc/{year}/` as needed.

---

## Step 3 — Post-process (`postproc_sites_phase2.ipynb`)

Set in the **configuration** cell:

```python
YEAR  = 2022   # folder scanned under data_raw_nc/
YEARS = [2022] # years written to climate_agg_files_phase2/
```

Run the notebook (paths at the top should point at `retrieve_era_5_sites` on the machine that sees `data_raw_nc/`). It writes monthly tables and the three pivot CSVs under `postproc_outputs/climate_agg_files_phase2/`.

Optional: the notebook includes a validation step for full site coverage and no missing months (see `sites_coor_phase2.csv`).

---

## Step 4 — Bioclim (dismo) on the cluster

The R script expects the **three pivot CSVs** in the **current working directory** and takes the year as an argument:

```bash
Rscript run_dismo_bioclim_calc_sites.R 2022
```

**Recommended:** use the provided sbatch wrapper (edit paths inside the file for your account):

1. **`AGG_DIR`** — must be the directory that contains `climate_prec_sites_year_<YEAR>.csv` (typically `.../postproc_outputs/climate_agg_files_phase2` on the cluster).
2. **`conda activate r-environment`** — change if your R env has another name.
3. Path to `run_dismo_bioclim_calc_sites.R` — must match where you cloned the repo.

Submit **one job per year**:

```bash
cd retrieve_era_5_sites
mkdir -p logs
sbatch --export=YEAR=2022 run_dismo_phase2.sbatch
sbatch --export=YEAR=2021 run_dismo_phase2.sbatch
```

Logs: `logs/dismo_phase2_<jobid>.out` / `.err`. Output CSV: `bio_clim_vars_sites_new<YEAR>.csv` in `AGG_DIR`.

---

## Where to change years

| Location | What to set |
|----------|-------------|
| `submit_jobs.py` | `years = [...]` |
| `postproc_sites_phase2.ipynb` | `YEAR`, `YEARS` |
| `run_dismo_bioclim_calc_sites.R` | CLI argument: `Rscript ... <year>` |
| `run_dismo_phase2.sbatch` | `sbatch --export=YEAR=<year> ...` |

---

## Troubleshooting (short)

- **CDS / API errors:** use a recent `cdsapi`; keep requests month-by-month if you hit size limits.
- **`NetCDF: Unknown file format` on a `.nc`:** file may be a ZIP; the notebook unpacks it. If a month is still missing, delete that month’s file and any matching file under `unpacked/`, then re-download and re-run postproc.
- **`sbatch` / R not found:** activate conda in the batch script (`source .../conda.sh`, `export PATH="$CONDA_PREFIX/bin:$PATH"`) as in `run_dismo_phase2.sbatch`.
