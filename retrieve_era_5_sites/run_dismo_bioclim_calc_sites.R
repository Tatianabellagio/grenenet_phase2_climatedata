library(dismo)
library(reshape2)

args <- commandArgs(trailingOnly = TRUE)
year <- as.integer(args[1])

# Construct file names based on the year
prec_file <- paste0("climate_prec_sites_year_", year, ".csv")
max_temp_file <- paste0("climate_max_temp_sites_year_", year, ".csv")
min_temp_file <- paste0("climate_min_temp_sites_year_", year, ".csv")

climate_prec_df <- read.csv(prec_file)
climate_max_temp_df <- read.csv(max_temp_file)
climate_min_temp_df <- read.csv(min_temp_file)

# Preserve site ids so output rows can be mapped back.
sites <- climate_prec_df[, 1]

climate_prec <- as.matrix(climate_prec_df[, -1])        # Exclude site column
climate_max_temp <- as.matrix(climate_max_temp_df[, -1])
climate_min_temp <- as.matrix(climate_min_temp_df[, -1])

bio_clim_vars <- biovars(prec=climate_prec, tmin=climate_min_temp, tmax=climate_max_temp)


output <- paste0("bio_clim_vars_sites_new", year, ".csv")

bio_clim_df <- data.frame(site = sites, bio_clim_vars, check.names = FALSE)
write.csv(bio_clim_df, output, row.names=FALSE)
