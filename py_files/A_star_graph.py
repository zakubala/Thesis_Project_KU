import math
import geopandas as gpd
import matplotlib.pyplot as plt
import networkx as nx
from shapely.geometry import LineString


def run_a_star_routing(hazard_type, edges_utm, threshold):

    G_route = nx.Graph()

    # if hazard_type == "snow":
    #     threshold = 0.1 # refine with car function

    if hazard_type == "flood":

        threshold = threshold/100 # convert to cm

        for _, row in edges_utm.iterrows():
            geom = row.geometry
            depth = row["water_depth_m"]

            if depth >= threshold:
                continue

            penalty = 1.0 + (depth * 7.0)
            coords = list(geom.coords)
            for i in range(len(coords) - 1):
                p1 = (round(coords[i][0], 2), round(coords[i][1], 2))
                p2 = (round(coords[i + 1][0], 2), round(coords[i + 1][1], 2))

                dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
                weight = dist * penalty

                G_route.add_node(p1, pos=p1)
                G_route.add_node(p2, pos=p2)
                G_route.add_edge(p1, p2, weight=weight, length=dist, depth=depth)
    
    if hazard_type == "snow":

        for _, row in edges_utm.iterrows():
            geom = row.geometry
            grade = row["grade_pct"]

            if grade >= threshold:
                continue

            penalty = 1.0 + (grade * 7.0)
            coords = list(geom.coords)
            for i in range(len(coords) - 1):
                p1 = (round(coords[i][0], 2), round(coords[i][1], 2))
                p2 = (round(coords[i + 1][0], 2), round(coords[i + 1][1], 2))

                dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
                weight = dist * penalty

                G_route.add_node(p1, pos=p1)
                G_route.add_node(p2, pos=p2)
                G_route.add_edge(p1, p2, weight=weight, length=dist, grade=grade)

    nodes = list(G_route.nodes())

    if len(nodes) < 2:
        raise ValueError(
            "Not enough connected traversable nodes to route. Check clearance threshold."
        )

    largest_cc = max(nx.connected_components(G_route), key=len)
    G_sub = G_route.subgraph(largest_cc).copy()
    sub_nodes = list(G_sub.nodes())

    start_node = min(sub_nodes, key=lambda p: p[0] + p[1])
    goal_node = max(sub_nodes, key=lambda p: p[0] + p[1])

    try:
        path = nx.astar_path(
            G_sub,
            source=start_node,
            target=goal_node,
            heuristic=lambda u, v: math.hypot(v[0] - u[0], v[1] - u[1]),
            weight="weight",
        )
        print(f"Optimal A* path discovered with {len(path)} waypoints.")

        path_geom = LineString(path)
        path_gdf = gpd.GeoDataFrame(geometry=[path_geom], crs=edges_utm.crs)

        fig, ax = plt.subplots(figsize=(10, 8))
        edges_utm.plot(ax=ax, color="#dddddd", linewidth=0.8)

        if hazard_type == "flood":
            wet_utm = edges_utm[edges_utm["water_depth_m"] >= threshold]
            if not wet_utm.empty:
                wet_utm.plot(
                    ax=ax,
                    color="#5688f4ff",
                    linewidth=1.2,
                    label=f"Flooded Sections (≥{threshold}m)",
                )

        if hazard_type == "snow":
            steep_utm = edges_utm[edges_utm["grade_pct"] >= threshold]
            if not steep_utm.empty:
                steep_utm.plot(
                    ax=ax,
                    color="#ff7f0eff",
                    linewidth=1.2,
                    label=f"Steep Sections (≥{threshold}%)",
                )        

        path_gdf.plot(ax=ax, color="#00FA08", linewidth=2.5, label="A* Optimal Route")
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
