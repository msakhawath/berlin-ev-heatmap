import os
from pathlib import Path

import pandas as pd
from core import methods as m1
from core import HelperTools as ht
from config import pdict

# -----------------------------------------------------------------------------
# Set working directory to the project root (folder where main.py lives)
project_root = Path(__file__).resolve().parent
os.chdir(project_root)
print("Current working directory\n" + os.getcwd())

# Folder that contains the CSV files
DATA_DIR = project_root / "datasets"


# -----------------------------------------------------------------------------
@ht.timer
def main():
    """
    Main: Generation of Streamlit App for visualizing electric charging
    stations & residents in Berlin
    """

    # 1) Load PLZ geodata (PLZ polygons)
    df_geodat_plz = pd.read_csv(
        DATA_DIR / pdict["file_geodat_plz"],
        sep=";"          # geodata_berlin_plz.csv is ';'-separated
    )

    # 2) Load charging station data (Ladesaeulenregister)
    df_lstat = pd.read_csv(
        DATA_DIR / pdict["file_lstations"],
        sep=";",         # Bundesnetzagentur CSV is ';'-separated
        encoding="latin1"
    )

    # 3) Load population per PLZ
    #    Here plz_einwohner.csv is actually your Population_Berlin.csv,
    #    renamed to plz_einwohner.csv.
    df_residents_raw = pd.read_csv(
        DATA_DIR / pdict["file_residents"],
        encoding="latin1"        # needed for German special characters
    )

    # ---------- Adapt plz_einwohner.csv structure --------------------------
    # Population_Berlin has columns like:
    # 'Postleitzah', 'Bezirk', 'Ins-\ngesamt', ...
    # We want: plz, einwohner, lat, lon

    # Clean column names (remove line breaks)
    df_residents_raw.columns = [c.replace("\n", " ") for c in df_residents_raw.columns]

    # Keep only PLZ and total population
    df_residents = (
        df_residents_raw
        .rename(columns={
            "Postleitzah": "plz",
            "Ins- gesamt": "einwohner"
        })[["plz", "einwohner"]]
    )

    # Some PLZ show up multiple times (different Bezirke) -> sum over PLZ
    df_residents = (
        df_residents
        .groupby("plz", as_index=False)["einwohner"]
        .sum()
    )

    # Make sure PLZ is integer, as expected by preprop_resid
    df_residents["plz"] = df_residents["plz"].astype(int)

    # preprop_resid expects columns: plz, einwohner, lat, lon
    # lat/lon are not used later (geometry comes from geodata_berlin_plz),
    # so we fill them with dummy values.
    df_residents["lat"] = 0.0
    df_residents["lon"] = 0.0

    # 4) Preprocess charging station data and aggregate per PLZ
    df_lstat2 = m1.preprop_lstat(df_lstat, df_geodat_plz, pdict)
    gdf_lstat3 = m1.count_plz_occurrences(df_lstat2)

    # 5) Preprocess residents per PLZ (now using adapted Berlin population data)
    gdf_residents2 = m1.preprop_resid(df_residents, df_geodat_plz, pdict)

    # 6) Build Streamlit app with both heatmap layers
    m1.make_streamlit_electric_Charging_resid(gdf_lstat3, gdf_residents2)


# -----------------------------------------------------------------------------
if __name__ == "__main__":
    main()
