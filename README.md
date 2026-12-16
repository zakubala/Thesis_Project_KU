# Thesis_Project_KU
Repo containing scripts and files for conducting Z Kubala thesis project

Basically the idea is during a flooding or snowing situation, to find and predict optimal route avoiding dangerous areas or roads.  This is done by extracting Scalgo raster (for flooding) and DEM elevation file to serve as an overlay to a given bounding box.  The streets are extracted from openstreetmaps - efficiently sliced from the larger region before being cleaned as tabular data to pull out the fields of street type, surface, speed limit, linestring coordinates of that street, and anything else deemed necessary.  Then the Scalgo raster will fuse with the coordinates and the center of that street to give the water depth - implying that if a car goes down a street it cannot turn around in the middle of that street linestring until it reaches the next intersection.  Heuristic will eventually take into account the distance to end point as well as the speed limit.  The ideal process which is in progress is to develop and feature engineer this tabular data to train on standard ML, MLP, and maybe k-nodes in the regard of a specific difference between the current point node and the closest linestrings corresponding to closest streets.

The core solution is to have inputs of vehicle characteristics and water depth/snow depth - to instantly predict the best route across the bounding box.  For now the snow method can be modular, but the flooding is not as Scalgo does not have a reliable API to input a bounding box and get water depth TIF file.

## Repository and function schematic

```mermaid
flowchart TD
    subgraph Entry["Python entry point"]
        TP["thesis_project.py"]
        TP_H["hazard_choice() calls"]
        TP_SAVE["road_save()"]
        TP_GRAPH["build_routing_graph()"]
        TP_HEUR["euclidean_dist()"]
        TP --> TP_H
        TP --> TP_SAVE
        TP --> TP_GRAPH
        TP --> TP_HEUR
    end

    subgraph Hazard["Hazard processing"]
        BH["Bash_execute_hazard_type.py"]
        HC["hazard_choice(hazard_type)"]
        BH --> HC
        SC["Scalgo_bbox.py"]
        SC_BBOX["get_raster_bbox_wgs84()"]
        SC --> SC_BBOX
        CS["cleaning_streets.py"]
        CS_CLEAN["clean_streets_gdf()"]
        CS --> CS_CLEAN
        KF["config/kinetic_static_friction.py"]
        KF_F["get_friction()"]
        KF --> KF_F
    end

    subgraph Data["Data and scripts"]
        BS["Bash Scripts/"]
        WRO_B["wroclaw_streets_bash.sh"]
        SYR_B["syracuse_streets_bash.sh"]
        DEM_B["dem_wroclaw_elevation.sh"]
        BS --> WRO_B
        BS --> SYR_B
        BS --> DEM_B

        SD["Scalgo Data/"]
        SD_R["Wrocław water-depth TIFFs"]
        SD --> SD_R

        OUT["Output files cached/"]
        OUT_W["Wrocław GPKG / GeoJSON"]
        OUT_S["Syracuse GPKG / GeoJSON"]
        OUT_C["Cleaned street data"]
        OUT --> OUT_W
        OUT --> OUT_S
        OUT --> OUT_C
    end

    subgraph Visual["Visualization"]
        VW["visual_w_o_route.py"]
        VW_F["visualize_flood_depth_or_grade_with_streets()"]
        VW --> VW_F
    end

    TP_H -->|"imports and calls"| HC
    HC -->|"flood bbox"| SC_BBOX
    HC -->|"flood or snow"| WRO_B
    HC -->|"snow"| SYR_B
    HC -->|"clean OSM edges"| CS_CLEAN
    CS_CLEAN -->|"surface lookup"| KF_F
    HC -->|"returns edges_utm and raster path"| TP_SAVE
    SD_R -->|"samplable flood depth"| HC
    DEM_B -->|"produces place-specific slope raster"| HC
    WRO_B --> OUT_W
    SYR_B --> OUT_S
    HC -->|"reads street GPKG"| OUT_W
    HC -->|"reads street GPKG"| OUT_S
    TP_SAVE -->|"writes metric networks"| OUT
    TP_GRAPH -->|"A* routing and plot"| TP
    VW_F -.->|"standalone flood or grade visualization"| SD_R
    VW_F -.->|"plots metric street edges"| OUT
```

### Call-flow summary

- `thesis_project.py` calls `hazard_choice("snow")` and `hazard_choice("flood")`.
- `Bash_execute_hazard_type.py::hazard_choice()` obtains the Wrocław raster bounds through `Scalgo_bbox.py::get_raster_bbox_wgs84()`, runs the relevant Bash extraction script when cached street data is absent, cleans the GeoPackage, and samples flood depth or road grade.
- `thesis_project.py` saves city-specific metric street GeoPackages with per-road `grade_pct` and `grade` fields.
- `cleaning_streets.py::clean_streets_gdf()` calls `config/kinetic_static_friction.py::get_friction()` to map OSM surface tags to static and kinetic friction coefficients.
- `thesis_project.py::road_save()` caches metric street networks; `build_routing_graph()` creates the water-penalized NetworkX graph, and `euclidean_dist()` is used as the A* heuristic.
- `visual_w_o_route.py::visualize_flood_depth_or_grade_with_streets()` is a separate visualization module for flood depth or road grade overlays.

## Files contained

### Bash Scripts folder
- `dem_elevation_bash.sh` downloads a DEM for the supplied bounds and place (`SYRACUSE` or `WROCLAW`), keeps only the place-specific percent-slope GeoTIFF, and removes the temporary DEM files. It uses EPSG:32618 (WGS 84 / UTM zone 18N) for Syracuse and EPSG:32633 (WGS 84 / UTM zone 33N) for Wrocław.
- wroclaw_streets_bash.sh: file that retrieves street network for Wroclaw Poland
- syracuse_streets_bash.sh: retrieves street network for Syracuse New York

### Scalgo Data
- Scalgo exports of Wroclaw rain based on depth or rainfall.
- It's more important that we have the profile of where rainwater collects, because the script will then set a threshold based on parameters of depth.

### Output files cached
- This is helpful when the files were previously generated by scripts to go right to the training step.  I.e. rasters, street networks

## Main scripts
- thesis_project.py references two scripts below to put it all together
- cleaning_streets.py goes through and extracts important fields and aspects of the bash output needed for training.  Excludes walking paths or places cars can't drive
- Scalgo-bbox.py is important because it takes the bounding box of scalgo raster to have an exact overlay for streets and elevation

## Python dependencies
Install the third-party Python packages used by the repository with:

```bash
python install_dependencies.py
```
