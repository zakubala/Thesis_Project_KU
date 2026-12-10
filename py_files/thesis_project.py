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
from py_files.Bash_execute_hazard_type import hazard_choice
from py_files.cleaning_streets import clean_streets_gdf

config = {
    "hazard_type": "snow",
    "water_threshold": 2,  # cm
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

# %% State max clearance in cm
threshold = 2  # cm
cm_min_depth = threshold
max_clearance_m = cm_min_depth / 100
m_min_depth = max_clearance_m


# %% 5. A* Application (Physics-Informed Edge Penalties)
def build_routing_graph(gdf_edges, max_clearance_m=max_clearance_m):
    """
    Builds a NetworkX graph with metric coordinates as node positions.
    Edges deeper than max_clearance_m are excluded entirely.
    """
    G = nx.Graph()

    for _, row in gdf_edges.iterrows():
        geom = row.geometry
        depth = row["water_depth_m"]

        if depth >= max_clearance_m:
            continue  # Impassable for standard vehicles

        # Water impedance scaling (penalty multiplier)
        penalty = 1.0 + (depth * 7.0)

        coords = list(geom.coords)
        for i in range(len(coords) - 1):
            p1 = (round(coords[i][0], 2), round(coords[i][1], 2))
            p2 = (round(coords[i + 1][0], 2), round(coords[i + 1][1], 2))

            dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            weight = dist * penalty

            G.add_node(p1, pos=p1)
            G.add_node(p2, pos=p2)
            G.add_edge(p1, p2, weight=weight, length=dist, depth=depth)

    return G


def euclidean_dist(u, v):
    return math.hypot(v[0] - u[0], v[1] - u[1])


# Build graph from metric UTM edges
G_route = build_routing_graph(edges_utm, max_clearance_m=max_clearance_m)
nodes = list(G_route.nodes())

if len(nodes) < 2:
    raise ValueError(
        "Not enough connected traversable nodes to route. Check clearance threshold."
    )

# Test route across largest connected component
largest_cc = max(nx.connected_components(G_route), key=len)
G_sub = G_route.subgraph(largest_cc).copy()
sub_nodes = list(G_sub.nodes())

# Pick two spatially distant nodes
start_node = min(sub_nodes, key=lambda p: p[0] + p[1])
goal_node = max(sub_nodes, key=lambda p: p[0] + p[1])

# Run A*
try:
    path = nx.astar_path(
        G_sub,
        source=start_node,
        target=goal_node,
        heuristic=euclidean_dist,
        weight="weight",
    )
    print(f"Optimal A* path discovered with {len(path)} waypoints.")

    path_geom = LineString(path)
    path_gdf = gpd.GeoDataFrame(geometry=[path_geom], crs=edges_utm.crs)

    # Plot A* Route
    fig, ax = plt.subplots(figsize=(10, 8))
    edges_utm.plot(ax=ax, color="#dddddd", linewidth=0.8)

    wet_utm = edges_utm[edges_utm["water_depth_m"] >= m_min_depth]
    if not wet_utm.empty:
        wet_utm.plot(
            ax=ax,
            color="#ff7f0e",
            linewidth=1.2,
            label=f"Flooded Sections (≥{m_min_depth}m)",
        )

    path_gdf.plot(ax=ax, color="#d62728", linewidth=2.5, label="A* Optimal Route")
    ax.scatter(
        [start_node[0]], [start_node[1]], color="green", s=70, zorder=5, label="Start"
    )
    ax.scatter(
        [goal_node[0]], [goal_node[1]], color="blue", s=70, zorder=5, label="Goal"
    )

    ax.set_title("A* Flood-Penalized Shortest Route (EPSG:32632)", fontsize=12)
    ax.set_xlabel("Easting (m)")
    ax.set_ylabel("Northing (m)")
    ax.legend(loc="upper left")
    plt.tight_layout()
    plt.show()

except nx.NetworkXNoPath:
    print(
        "No viable route found between selected points under current water threshold."
    )

# %%
