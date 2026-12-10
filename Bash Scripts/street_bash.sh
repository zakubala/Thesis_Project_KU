#!/usr/bin/env bash
set -euo pipefail

MIN_LON="$1"
MIN_LAT="$2"
MAX_LON="$3"
MAX_LAT="$4"
PLACE="$5"

if PLACE == "syracuse" || PLACE == "Syracuse" || PLACE == "SYRACUSE"; 
then
    SLICE_API="https://slice.openstreetmap.us/api"
    OUTPUT_GPKG="Output files cached/syracuse_streets.gpkg"
    TMP_DIR="$(mktemp -d)"
    OSMCONF_FILE="${TMP_DIR}/osmconf.ini"
    RAW_PBF="${TMP_DIR}/slice.osm.pbf"

elif PLACE == "wroclaw" || PLACE == "Wroclaw" || PLACE == "WROCLAW" || PLACE == "WROCŁAW"; 
then
    SLICE_API="https://slice.openstreetmap.pl/api"
    OUTPUT_GPKG="Output files cached/wroclaw_streets.gpkg"
    TMP_DIR="$(mktemp -d)"
    OSMCONF_FILE="${TMP_DIR}/osmconf.ini"
    RAW_PBF="${TMP_DIR}/slice.osm.pbf"

else
    echo "Error: Unsupported place '${PLACE}'. Supported places are 'syracuse' and 'wroclaw'." >&2
    exit 1
fi

cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

mkdir -p "$(dirname "$OUTPUT_GPKG")"
rm -f "$OUTPUT_GPKG"

# Promote maxspeed to its own column on the 'lines' layer
cat > "$OSMCONF_FILE" <<'EOF'
[lines]
osm_id=yes
osm_version=no
osm_timestamp=no
osm_uid=no
osm_user=no
osm_changeset=no
attributes=name,highway,maxspeed,waterway,aerialway,barrier,man_made
EOF

echo "1. Requesting SliceOSM extract for bbox (${MIN_LON}, ${MIN_LAT}, ${MAX_LON}, ${MAX_LAT})..."
# SliceOSM bbox expects [min_lat, min_lon, max_lat, max_lon]
JOB_ID="$(curl -sf -X POST "${SLICE_API}/" \
  -H "Content-Type: application/json" \
  -d "{\"Name\":\"syracuse_slice\",\"RegionType\":\"bbox\",\"RegionData\":[${MIN_LAT},${MIN_LON},${MAX_LAT},${MAX_LON}]}" \
  | tr -d '" \r\n')"

if [ -z "$JOB_ID" ]; then
  echo "Failed to create SliceOSM job." >&2
  exit 1
fi

echo "   Job ID: ${JOB_ID}"
echo "2. Waiting for SliceOSM slice to finish..."
while true; do
  STATUS_JSON="$(curl -sf "${SLICE_API}/${JOB_ID}")"
  IS_COMPLETE="$(printf '%s' "$STATUS_JSON" | python3 -c "import sys, json; d=json.load(sys.stdin); print('true' if d.get('Complete') else 'false')")"
  if [ "$IS_COMPLETE" = "true" ]; then
    break
  fi
  sleep 2
done

echo "3. Downloading clipped .osm.pbf..."
curl -sfL --progress-bar "${SLICE_API}/${JOB_ID}.osm.pbf" -o "$RAW_PBF"

echo "4. Extracting drivable street network lines with maxspeed column into GeoPackage..."
ogr2ogr -f GPKG "$OUTPUT_GPKG" \
  --config OSM_CONFIG_FILE "$OSMCONF_FILE" \
  "$RAW_PBF" \
  lines \
  -where "highway is not null and highway not in ('construction', 'path', 'cycleway', 'footway', 'pedestrian', 'service', 'track', 'unclassified') and maxspeed is not null" \
  -nln streets

echo "Done! Final dataset saved to ${OUTPUT_GPKG}"