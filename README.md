# phase2 — ERA5-Land climate data pipeline for GRENE-net sites

Downloads hourly ERA5-Land reanalysis data for experimental field sites, aggregates it to monthly summaries, and prepares the input files for bioclimatic variable calculation (BIO1–BIO19) using the `dismo` R package.

---

## Repository structure

```
phase2/
├── retrieve_era_5_sites/
│   ├── sites_coor_phase2.csv                          # site coordinates (input)
│   ├── submit_jobs.py                                 # SLURM job orchestrator
│   ├── retrieve_and_process_data_sites_prec_1api_era5land.py   # CDS download: precipitation
│   ├── retrieve_and_process_data_sites_temp_2api_era5land.py   # CDS download: temperature
│   ├── run_dismo_bioclim_calc_sites.R                 # R script: compute BIO1–BIO19
│   ├── data_raw_nc/                                   # raw NetCDF files (one per site × year × month × variable)
│   │   └── {year}/
│   │       └── era5_site_{site}_{year}_{month}_{prec|temp}.nc
│   └── postproc_outputs/                              # tidy monthly summaries written by the notebook
│       ├── phase2_sites_monthly_prec_era5land.csv
│       ├── phase2_sites_monthly_temp_era5land.csv
│       ├── phase2_sites_monthly_climate_era5land.csv
│       └── climate_agg_files_phase2/
│           ├── climate_prec_sites_year_{year}.csv     # pivot: site × month, precipitation (mm)
│           ├── climate_max_temp_sites_year_{year}.csv # pivot: site × month, max temperature (°C)
│           ├── climate_min_temp_sites_year_{year}.csv # pivot: site × month, min temperature (°C)
│           └── bio_clim_vars_sites_new{year}.csv      # BIO1–BIO19 per site (written by R)
└── postproc_sites_phase2.ipynb                        # post-processing notebook
```

---

## Pipeline overview

```
sites_coor_phase2.csv
        │
        ▼
 [Step 1] submit_jobs.py
   Reads site coordinates, generates one SLURM sbatch script
   per site × variable, and submits them.
        │
        ├── [Step 2a] retrieve_..._prec_1api_era5land.py
        │     CDS API (ERA5-Land, 9 km grid)
        │     Downloads total_precipitation for each site, year, month
        │     → data_raw_nc/{year}/era5_site_{site}_{year}_{month}_prec.nc
        │
        └── [Step 2b] retrieve_..._temp_2api_era5land.py
              CDS API (ERA5-Land, 9 km grid)
              Downloads 2m_temperature for each site, year, month
              → data_raw_nc/{year}/era5_site_{site}_{year}_{month}_temp.nc
                                          │
                                          ▼
                          [Step 3] postproc_sites_phase2.ipynb
                            Reads raw NC files, computes monthly summaries,
                            writes pivot tables (site × month per year)
                            → postproc_outputs/climate_agg_files_phase2/
                                          │
                                          ▼
                          [Step 4] run_dismo_bioclim_calc_sites.R  (via sbatch)
                            Reads the three pivot CSVs and computes BIO1–BIO19
                            using the dismo::biovars() function
                            → bio_clim_vars_sites_new{year}.csv
```

---

## File types explained

### Raw NetCDF files — `data_raw_nc/{year}/era5_site_*.nc`

One file per site × year × month × variable. These are the raw outputs from the Copernicus CDS API (ERA5-Land reanalysis, ~9 km grid). Each file contains hourly values for a small bounding box (±0.05°) around the site coordinates for a single calendar month.

- `*_prec.nc` — total precipitation, units: metres per hour
- `*_temp.nc` — 2 m temperature, units: Kelvin

These files are not modified after download. All further processing reads from them.

### Monthly aggregate CSVs — `postproc_outputs/climate_agg_files_phase2/`

Produced by the notebook. Three pivot tables per year (rows = sites, columns = months 1–12):

| File | Variable | Units |
|---|---|---|
| `climate_prec_sites_year_{year}.csv` | monthly total precipitation | mm |
| `climate_max_temp_sites_year_{year}.csv` | monthly maximum temperature | °C |
| `climate_min_temp_sites_year_{year}.csv` | monthly minimum temperature | °C |

These are the direct inputs to the R bioclim script.

### Bioclimatic variable CSVs — `bio_clim_vars_sites_new{year}.csv`

Produced by `run_dismo_bioclim_calc_sites.R` after the R sbatch job completes. Contains BIO1–BIO19 (WorldClim-style bioclimatic variables) for each site, derived from the monthly temperature and precipitation summaries using `dismo::biovars()`.

---

## Step-by-step instructions

### Prerequisites

- A `~/.cdsapirc` file with your Copernicus CDS credentials:
  ```
  url: https://cds.climate.copernicus.eu/api/v2
  key: <your-uid>:<your-api-key>
  ```
- Conda environment `climate_download` with `cdsapi`, `xarray`, `pandas` installed (see `climate_grenenet.yml` in the parent directory).
- R with the `dismo` and `reshape2` packages installed for the bioclim step.

### Step 1: Prepare site coordinates

Edit `retrieve_era_5_sites/sites_coor_phase2.csv` to contain your sites. Required columns: `site`, `latitude`, `longitude`.

### Step 2: Download ERA5-Land data

**Change the target year(s)** by editing the `years` list near the top of `submit_jobs.py`:

```python
# ---- User-editable settings ----
years = [2022]   # ← change this
```

Then submit from the cluster:

```bash
cd retrieve_era_5_sites/
python submit_jobs.py
```

This creates a timestamped `runs/<run_id>/` directory, writes a `manifest.json` recording what was submitted, and submits one SLURM job per site for each variable (precipitation and temperature). Each job downloads all requested years for that site, one month at a time.

To submit only one variable, set `submit_prec = False` or `submit_temp = False` in `submit_jobs.py`.

**Manual run (single site, no SLURM):**

```bash
# site index 0, years 2022 and 2023
python retrieve_and_process_data_sites_prec_1api_era5land.py 0 0 2022 2023
python retrieve_and_process_data_sites_temp_2api_era5land.py 0 0 2022 2023
```

Downloaded files land in the current directory and should be moved to `data_raw_nc/{year}/`.

### Step 3: Post-process NetCDF files

Open `postproc_sites_phase2.ipynb` on the cluster (or any machine that can see `data_raw_nc/`).

**Change the target year** at the top of the notebook in the configuration cell:

```python
YEAR  = 2022    # ← change this; controls which year folder is scanned
YEARS = [2022]  # ← change this; controls which years get pivot tables written
```

Run all cells. The notebook will:

1. Move any `.nc` files sitting in `retrieve_era_5_sites/` into `data_raw_nc/`
2. Read all `era5_site_*.nc` files from `data_raw_nc/{YEAR}/`
3. Convert units (K → °C for temperature; m → mm for precipitation) and compute monthly max/min temperature and monthly total precipitation per site
4. Write tidy long-format CSVs to `postproc_outputs/`
5. Write the three pivot tables (site × month) to `postproc_outputs/climate_agg_files_phase2/`

### Step 4: Compute bioclimatic variables

The bioclim calculation runs as a separate SLURM job so it can use R on the cluster. The R script reads the three pivot CSVs produced in Step 3 and calls `dismo::biovars()`.

Submit one job per year:

```bash
cd postproc_outputs/climate_agg_files_phase2/
Rscript --vanilla ../../retrieve_era_5_sites/run_dismo_bioclim_calc_sites.R 2022
```

Or via sbatch (adapt the template from `retrieve_era_5_sites/`):

```bash
#!/bin/bash
#SBATCH --job-name=bioclim_2022
#SBATCH --time=01:00:00
#SBATCH --ntasks=1
#SBATCH --mem=4G
#SBATCH --output=bioclim_2022.out

cd /path/to/phase2/postproc_outputs/climate_agg_files_phase2
Rscript --vanilla /path/to/phase2/retrieve_era_5_sites/run_dismo_bioclim_calc_sites.R 2022
```

**Note:** the R script must be run from (or have access to) the directory that contains the three pivot CSVs, since it looks for files by name (`climate_prec_sites_year_{year}.csv`, etc.).

Output: `bio_clim_vars_sites_new{year}.csv` in the same directory.

---

## Changing the target year(s) — summary

| File | Where to change |
|---|---|
| `submit_jobs.py` | `years = [2022]` in the `User-editable settings` block |
| `retrieve_..._prec.py` / `retrieve_..._temp.py` | Passed automatically by `submit_jobs.py`; for manual runs, add year(s) as CLI args: `python script.py 0 0 2022` |
| `postproc_sites_phase2.ipynb` | `YEAR` and `YEARS` in the **CONFIGURATION** cell at the top |
| `run_dismo_bioclim_calc_sites.R` | Passed as a CLI argument: `Rscript ... run_dismo_bioclim_calc_sites.R 2022` |
