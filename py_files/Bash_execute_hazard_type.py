import os
import subprocess
import geopandas as gpd
import rasterio
from py_files.Scalgo_bbox import get_raster_bbox_wgs84
from py_files.cleaning_streets import clean_streets_gdf
import numpy as np


def hazard_choice(hazard_type):
    if hazard_type == "flood":
        scalgo_raster_path = (
            "Scalgo Data/Terrain_Buildings_Wrocław_Water_depth_Rain=7_24_m.tif"
        )
        output_vector_path = "Output files cached/wroclaw_streets.gpkg"

        if not os.path.exists(output_vector_path):
            min_lon, min_lat, max_lon, max_lat = get_raster_bbox_wgs84(
                scalgo_raster_path
            )
            subprocess.run(
                [
                    "bash",
                    "Bash Scripts/streets_bash.sh",
                    str(min_lon),
                    str(min_lat),
                    str(max_lon),
                    str(max_lat),
                    "wroclaw"
                ],
                check=True,
            )

        gdf_edges = gpd.read_file(output_vector_path, layer="streets")

        with rasterio.open(scalgo_raster_path) as src:
            edges_native = gdf_edges.to_crs(src.crs)
            coords = [
                (geom.centroid.x, geom.centroid.y) for geom in edges_native.geometry
            ]
            raw_depths = [val[0] for val in src.sample(coords)]
            nodata_val = src.nodata if src.nodata is not None else -9999.0

            gdf_edges["water_depth_m"] = [
                (
                    0.0
                    if (np.isclose(v, nodata_val, atol=100) or v < 0.0 or np.isnan(v))
                    else float(v)
                )
                for v in raw_depths
            ]

        with rasterio.open("wroclaw_slope_pct.tif") as src:
            edges_native = gdf_edges.to_crs(src.crs)
            coords = [
                (
                    geom.interpolate(0.5, normalized=True).x,
                    geom.interpolate(0.5, normalized=True).y,
                )
                for geom in edges_native.geometry
            ]
            raw_slopes = [val[0] for val in src.sample(coords)]
            nodata_val = src.nodata if src.nodata is not None else -9999.0

            gdf_edges["grade_pct_forward"] = [
                (
                    0.0
                    if (np.isclose(v, nodata_val) or v < 0.0 or np.isnan(v))
                    else float(v)
                )
                for v in raw_slopes
            ]
            gdf_edges["grade_pct_reverse"] = -gdf_edges["grade_pct_forward"]

            gdf_edges["linestring_reverse"] = gdf_edges["geometry"].apply(lambda geom: geom.reverse())

        # change to metric UTM for A* routing, not lat/lon
        edges_utm = gdf_edges.to_crs("EPSG:32633")

        return edges_utm, scalgo_raster_path

    elif hazard_type == "snow":
        scalgo_raster_path = "not applicable for snow hazards - assume snow collects uniformly on all roads"
        output_vector_path = "Output files cached/syracuse_streets.gpkg"

        if not os.path.exists(output_vector_path):
            # min_lon, min_lat, max_lon, max_lat
            syracuse_bbox = ["-76.49", "42.77", "-75.89", "43.27"]
            subprocess.run(
                ["bash", "Bash Scripts/streets_bash.sh", "syracuse", *syracuse_bbox],
                check=True,
            )

        gdf_edges = gpd.read_file(output_vector_path, layer="streets")

        # Compute grade (slope) for each edge
        with rasterio.open("syracuse_slope_pct.tif") as src:
            edges_native = gdf_edges.to_crs(src.crs)
            coords = [
                (
                    geom.interpolate(0.5, normalized=True).x,
                    geom.interpolate(0.5, normalized=True).y,
                )
                for geom in edges_native.geometry
            ]
            raw_slopes = [val[0] for val in src.sample(coords)]
            nodata_val = src.nodata if src.nodata is not None else -9999.0

            gdf_edges["grade_pct_forward"] = [
                (
                    0.0
                    if (np.isclose(v, nodata_val) or v < 0.0 or np.isnan(v))
                    else float(v)
                )
                for v in raw_slopes
            ]
            gdf_edges["grade_pct_reverse"] = -gdf_edges["grade_pct_forward"]

            gdf_edges["linestring_reverse"] = gdf_edges["geometry"].apply(lambda geom: geom.reverse())

        # change to metric UTM for A* routing, not lat/lon
        edges_utm = gdf_edges.to_crs("EPSG:32618")

        return edges_utm, scalgo_raster_path

    else:
        raise ValueError("Invalid hazard type. Choose 'flood' or 'snow'.")
