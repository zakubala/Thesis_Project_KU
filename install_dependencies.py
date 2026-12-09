import subprocess
import sys


DEPENDENCIES = (
    "geopandas",
    "matplotlib",
    "networkx",
    "numpy",
    "osmnx",
    "pandas",
    "rasterio",
    "shapely",
)


def main() -> None:
    subprocess.run(
        [sys.executable, "-m", "pip", "install", *DEPENDENCIES],
        check=True,
    )


if __name__ == "__main__":
    main()
