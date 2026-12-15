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

CITY_HAZARD = {
    "wroclaw": "flood",
    "syracuse": "snow",
}

city = "syracuse"  # or "wroclaw"
hazard_type = CITY_HAZARD[city]

def road_save(edges_utm, output_vector_path):
    # Flatten list-type columns so GDAL can write them to GeoPackage.
    edges_to_save = edges_utm.copy()
    for col in edges_to_save.columns:
        if edges_to_save[col].apply(lambda x: isinstance(x, list)).any():
            edges_to_save[col] = edges_to_save[col].astype(str)

    edges_to_save.to_file(output_vector_path, driver="GPKG")
    print(f"Saved metric road network to: {output_vector_path}")

if hazard_type == "snow":
  edges_raw, _ = hazard_choice("snow")
  edges_clean = clean_streets_gdf(edges_raw, hazard_type="snow")
  road_save(edges_clean, "Output files cached/syracuse_streets_metric.gpkg")
  run_a_star_routing("snow", edges_clean, threshold=config["snow_threshold"])

elif hazard_type == "flood":
  edges_raw, _ = hazard_choice("flood")
  edges_clean = clean_streets_gdf(edges_raw, hazard_type="flood")
  road_save(edges_clean, "Output files cached/wroclaw_streets_metric.gpkg")
  run_a_star_routing(
      "flood", edges_clean, threshold=config["water_threshold"] / 100.0
  )