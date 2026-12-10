# %% 1. Import Libraries
import math
import numpy as np
import pandas as pd
import geopandas as gpd
import osmnx as ox
import networkx as nx
import rasterio
import os
from rasterio.windows import from_bounds
from rasterio.plot import plotting_extent
from shapely.geometry import Point, LineString
import matplotlib.pyplot as plt
import subprocess
from py_files.A_star_graph import run_a_star_routing
from py_files.Bash_execute_hazard_type import hazard_choice
from py_files.cleaning_streets import clean_streets_gdf

config = {
    "hazard_type": "snow",
    "water_threshold": 2,  # cm
    "snow_threshold": 10,  # percentage
    "car_type": "standard",
    "start_point": (51.110, 17.030),  # Wroc
    "end_point": (51.120, 17.040),  # Wroc
    "initial_visual": True,
    "place": "Syracuse",
}
if config ["hazard_type"] == "snow":
    edges_syr_raw, raster_path_syr = hazard_choice("snow")
    if not os.path.exists("Output files cached/syracuse_streets_metric_raw.csv"):
        edges_syr_raw.to_csv("Output files cached/syracuse_streets_metric_raw.csv", index=False)
    edges_syr_clean = clean_streets_gdf(edges_syr_raw, hazard_type="snow")
    edges_syr_clean.to_csv("Output files cached/syracuse_streets_metric_clean.csv", index=False)

elif config ["hazard_type"] == "flood":
    edges_wro_raw, raster_path_wro = hazard_choice("flood")
    if not os.path.exists("Output files cached/wroclaw_streets_metric_raw.csv"):
        edges_wro_raw.to_csv("Output files cached/wroclaw_streets_metric_raw.csv", index=False)
    edges_wro_clean = clean_streets_gdf(edges_wro_raw, hazard_type="flood")
    edges_wro_clean.to_csv("Output files cached/wroclaw_streets_metric_clean.csv", index=False)

def road_save(edges_utm, output_vector_path):
    # Flatten list-type columns so GDAL can write them to GeoPackage.
    edges_to_save = edges_utm.copy()
    for col in edges_to_save.columns:
        if edges_to_save[col].apply(lambda x: isinstance(x, list)).any():
            edges_to_save[col] = edges_to_save[col].astype(str)

    edges_to_save.to_file(output_vector_path, driver="GPKG")
    print(f"Saved metric road network to: {output_vector_path}")

road_save(edges_wro_clean, "Output files cached/wroclaw_streets_metric.gpkg")
road_save(edges_syr_clean, "Output files cached/syracuse_streets_metric.gpkg")

run_a_star_routing(config["hazard_type"], edges_wro_clean, threshold=config["water_threshold"])
run_a_star_routing(config["hazard_type"], edges_syr_clean, threshold=config["snow_threshold"])  # Example threshold for snow, adjust as needed
