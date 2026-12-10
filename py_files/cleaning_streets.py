import numpy as np
import pandas as pd
import geopandas as gpd
from py_files.kinetic_static_friction import get_friction


def clean_streets_gdf(
    gdf: gpd.GeoDataFrame, hazard_type: str | None = None
) -> gpd.GeoDataFrame:
    gdf.replace(r"^\s*$", np.nan, regex=True, inplace=True)

    # Extract numeric part even if units like "30 mph" are present
    gdf["maxspeed"] = pd.to_numeric(
        gdf["maxspeed"].astype(str).str.extract(r"(\d+(?:\.\d+)?)")[0],
        errors="coerce",
    )

    if hazard_type == "snow":
        # For snow, we need to convert mph to kmh because syracuse is in mph
        gdf["maxspeed"] = gdf["maxspeed"] * 1.60934

    for group_column in ("name", "highway"):
        missing_maxspeed = gdf["maxspeed"].isna()
        speed_by_group = gdf.groupby(group_column)["maxspeed"].transform(
            lambda speeds: speeds.mode().iloc[0] if not speeds.mode().empty else np.nan
        )
        gdf.loc[missing_maxspeed, "maxspeed"] = speed_by_group[missing_maxspeed]

    gdf["maxspeed"] = gdf["maxspeed"].fillna(20)

    # 5. Map static and kinetic friction coefficients
    gdf["surface"] = gdf.get("surface", np.nan)
    friction = gdf["surface"].apply(get_friction)
    gdf["mu_static"] = friction.apply(
        lambda x: x[0] if isinstance(x, (tuple, list)) else np.nan
    )
    gdf["mu_kinetic"] = friction.apply(
        lambda x: x[1] if isinstance(x, (tuple, list)) else np.nan
    )

    return gdf
