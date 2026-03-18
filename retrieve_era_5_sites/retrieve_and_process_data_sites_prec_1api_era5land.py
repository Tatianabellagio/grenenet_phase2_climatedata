# file: retrieve_and_process_data_sites.py
import cdsapi
import pandas as pd
import sys

def retrieve_and_process_data(years, months, days, times, locations):
    cds = cdsapi.Client()
    results = {}  # List to store results
    for index, row in locations.iterrows():
        for year in years: ## one year at the time the max retrieving is 12000 item and one year has 8928
            lat, lon, site = row['latitude'], row['longitude'], row['site']
            # ERA5(-Land) expects a *non-zero* bbox: [N, W, S, E]
            # A zero-area bbox ([lat, lon, lat, lon]) can fail in MARS/MIR.
            d = 0.05  # degrees (~5.5 km in latitude)
            area = [lat + d, lon - d, lat - d, lon + d]
            # Submit month-by-month to avoid CDS cost/size limits.
            for month in months:
                filename = f'era5_site_{site}_{year}_{month}_prec.nc'
                cds.retrieve(
                    'reanalysis-era5-land', ## land so its 9 km grid
                    {
                        'product_type': 'reanalysis',
                        'variable': ['total_precipitation'],
                        'year': year,
                        'month': [month],
                        'day': days,
                        'time': times,
                        'area': area,
                        'data_format': 'netcdf'
                    },
                    filename)
# Usage
# Command line arguments for year

def main(start_index, end_index, years, months, days, times):
    sites = pd.read_csv('sites.csv')
    sites_batch = sites.iloc[start_index:end_index+1]
    retrieve_and_process_data(years, months, days, times, sites_batch)

if __name__ == '__main__':
    start_index = int(sys.argv[1])
    end_index = int(sys.argv[2])
    # Years are passed as additional positional args by submit_jobs.py.
    # To run manually: python retrieve_and_process_data_sites_prec_1api_era5land.py 0 0 2022 2023
    years = [int(y) for y in sys.argv[3:]] if len(sys.argv) > 3 else [2022]
    months = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12']
    days = [str(i).zfill(2) for i in range(1, 32)]
    times = [f'{str(i).zfill(2)}:00' for i in range(24)]
    main(start_index, end_index, years, months, days, times)
