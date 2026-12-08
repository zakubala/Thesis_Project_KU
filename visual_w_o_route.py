import rasterio
import numpy as np
import matplotlib.pyplot as plt
from rasterio.windows import from_bounds
from rasterio.plot import plotting_extent

def visualize_flood_depth_or_grade_with_streets(scalgo_raster_path, edges_utm, nodata_val):
    
    if edges_utm.astype(str) == "%wro%":

        with rasterio.open(scalgo_raster_path) as src:
            streets_plot = edges_utm.to_crs(src.crs)

            buffer = 100
            minx, miny, maxx, maxy = streets_plot.total_bounds
            crop_bounds = (minx - buffer, miny - buffer, maxx + buffer, maxy + buffer)

            window = from_bounds(*crop_bounds, transform=src.transform)
            raster_crop = src.read(
                1, window=window, boundless=True, fill_value=nodata_val
            ).astype(np.float32)
            crop_transform = src.window_transform(window)
            extent = plotting_extent(raster_crop, crop_transform)

        # Mask dry and invalid cells
        masked_crop = np.ma.masked_where(
            (np.isclose(raster_crop, nodata_val, atol=1e4))
            | (raster_crop <= 0.02)
            | (raster_crop > 10.0)
            | np.isnan(raster_crop),
            raster_crop,
        )

        width_m = crop_bounds[2] - crop_bounds[0]
        height_m = crop_bounds[3] - crop_bounds[1]
        aspect_ratio = width_m / max(height_m, 1)

        fig, ax = plt.subplots(figsize=(10, max(5, 10 / aspect_ratio)))
        ax.imshow(masked_crop, extent=extent, cmap="Blues", alpha=0.6, origin="upper")

        # Overlay streets
        threshold = 0.05
        dry = streets_plot[streets_plot["water_depth_m"] < threshold]
        wet = streets_plot[streets_plot["water_depth_m"] >= threshold]

        if not dry.empty:
            dry.plot(ax=ax, color="#b0b0b0", linewidth=0.8, alpha=0.5)

        if not wet.empty:
            wet.plot(
                ax=ax,
                column="water_depth_m",
                cmap="YlOrRd",
                linewidth=1.5,
                legend=True,
                legend_kwds={"label": "Water Depth (m)", "shrink": 0.7},
            )

        ax.set_xlim(extent[0], extent[1])
        ax.set_ylim(extent[2], extent[3])
        ax.set_title("Wrocław Flood Depth & Drivable Network", fontsize=12)
        plt.tight_layout()
        plt.show()

    elif edges_utm.astype(str) == "%syr%":

        fig, ax = plt.subplots(figsize=(10, max(5, 10 / aspect_ratio)))
                ax.imshow(masked_crop, extent=extent, cmap="Blues", alpha=0.6, origin="upper")
        
                # Overlay streets
                threshold = 0.05
                dry = streets_plot[streets_plot["water_depth_m"] < threshold]
                wet = streets_plot[streets_plot["water_depth_m"] >= threshold]
        
                if not dry.empty:
                    dry.plot(ax=ax, color="#b0b0b0", linewidth=0.8, alpha=0.5)
        
                if not wet.empty:
                    wet.plot(
                        ax=ax,
                        column="water_depth_m",
                        cmap="YlOrRd",
                        linewidth=1.5,
                        legend=True,
                        legend_kwds={"label": "Water Depth (m)", "shrink": 0.7},
                    )
        
                ax.set_xlim(extent[0], extent[1])
                ax.set_ylim(extent[2], extent[3])
                ax.set_title("Wrocław Flood Depth & Drivable Network", fontsize=12)
                plt.tight_layout()
                plt.show()