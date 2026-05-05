"""
Generate heterogeneous Indian-context route files for GATI SUMO networks.

Fleet composition (contract §3.3):
  motorcycle    40%  — tau=0.8, minGap=0.5
  auto_rickshaw 20%  — tau=1.0, minGap=1.0
  passenger     30%  — tau=1.0, minGap=1.5
  bus            9%  — tau=1.2, minGap=2.0
  emergency      1%  — tau=0.8, minGap=1.5

Time-varying demand (5400 s episode):
  t=0–600    warmup ramp   25% of peak
  t=600–2700 morning peak 100%
  t=2700–4500 plateau      75%
  t=4500–5400 taper        50%

Usage:
  python scripts/generate_routes.py --net nets/bangalore/bangalore.net.xml \
      --out nets/bangalore/bangalore_morning_peak.rou.xml

  python scripts/generate_routes.py --net nets/lucknow/lucknow.net.xml \
      --out nets/lucknow/lucknow_morning_peak.rou.xml
"""

import argparse
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

_SUMO_HOME = os.environ.get("SUMO_HOME", r"D:\Eclipse\Sumo")
SUMO_TOOLS = os.path.join(_SUMO_HOME, "tools")
RANDOM_TRIPS = os.path.join(SUMO_TOOLS, "randomTrips.py")

# (fraction, period_at_peak) — period = 1/rate; lower = more vehicles
# Peak rate target: ~1 vehicle/2s overall → base period 2s.
# Per-type period = base_period / fraction (so fractions add up to 1 vehicle per 2s).
BASE_PERIOD = 2.0  # seconds between vehicles at peak across all types

VTYPES = [
    {
        "id": "motorcycle",
        "fraction": 0.40,
        "length": 2.2,
        "width": 0.9,
        "tau": 0.8,
        "minGap": 0.5,
        "maxSpeed": 15.0,
        "accel": 2.5,
        "decel": 4.5,
        "vClass": "motorcycle",
        "color": "255,200,0",
    },
    {
        "id": "auto_rickshaw",
        "fraction": 0.20,
        "length": 3.5,
        "width": 1.5,
        "tau": 1.0,
        "minGap": 1.0,
        "maxSpeed": 12.0,
        "accel": 1.8,
        "decel": 3.5,
        "vClass": "passenger",
        "color": "255,140,0",
    },
    {
        "id": "passenger",
        "fraction": 0.30,
        "length": 4.5,
        "width": 1.8,
        "tau": 1.0,
        "minGap": 1.5,
        "maxSpeed": 16.7,
        "accel": 2.0,
        "decel": 4.0,
        "vClass": "passenger",
        "color": "100,100,255",
    },
    {
        "id": "bus",
        "fraction": 0.09,
        "length": 12.0,
        "width": 2.5,
        "tau": 1.2,
        "minGap": 2.0,
        "maxSpeed": 11.0,
        "accel": 1.2,
        "decel": 3.0,
        "vClass": "bus",
        "color": "200,50,50",
    },
    {
        "id": "emergency",
        "fraction": 0.01,
        "length": 5.0,
        "width": 2.0,
        "tau": 0.8,
        "minGap": 1.5,
        "maxSpeed": 20.0,
        "accel": 2.8,
        "decel": 5.0,
        "vClass": "emergency",
        "color": "255,0,0",
    },
]

# Demand zones: (begin, end, scale_factor)
DEMAND_ZONES = [
    (0, 600, 0.25),       # warmup ramp
    (600, 2700, 1.00),    # morning peak
    (2700, 4500, 0.75),   # plateau
    (4500, 5400, 0.50),   # taper
]


def vtype_xml(vt: dict) -> str:
    return (
        f'    <vType id="{vt["id"]}" '
        f'length="{vt["length"]}" '
        f'width="{vt["width"]}" '
        f'tau="{vt["tau"]}" '
        f'minGap="{vt["minGap"]}" '
        f'maxSpeed="{vt["maxSpeed"]}" '
        f'accel="{vt["accel"]}" '
        f'decel="{vt["decel"]}" '
        f'vClass="{vt["vClass"]}" '
        f'color="{vt["color"]}"/>'
    )


def generate_trips_for_type(net_file: str, vtype: dict, tmp_dir: str) -> list[str]:
    """Run randomTrips.py for one vehicle type across all demand zones.
    Returns list of tmp trip file paths."""
    trip_files = []
    base_period = BASE_PERIOD / vtype["fraction"]

    for i, (begin, end, scale) in enumerate(DEMAND_ZONES):
        period = base_period / scale
        out = os.path.join(tmp_dir, f"{vtype['id']}_zone{i}.xml")
        cmd = [
            sys.executable,
            RANDOM_TRIPS,
            "-n", net_file,
            "-o", out,
            "--begin", str(begin),
            "--end", str(end),
            "--period", f"{period:.2f}",
            "--vehicle-class", vtype["vClass"],
            "--prefix", f"{vtype['id']}_z{i}_",
            "--random",
            "--validate",
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            print(f"  Warning: randomTrips failed for {vtype['id']} zone {i}:", result.stderr[:200])
        else:
            trip_files.append(out)
    return trip_files


def merge_trips(trip_files: list[str]) -> list[ET.Element]:
    """Collect all <trip> elements from multiple trip XML files."""
    trips = []
    for path in trip_files:
        if not os.path.exists(path):
            continue
        try:
            tree = ET.parse(path)
            for elem in tree.getroot():
                if elem.tag == "trip":
                    trips.append(elem)
        except ET.ParseError:
            pass
    return trips


def write_rou_xml(out_path: str, all_trips: list[ET.Element]) -> None:
    """Write final .rou.xml with vType definitions and all trips sorted by depart."""
    all_trips.sort(key=lambda e: float(e.get("depart", 0)))

    with open(out_path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write('<routes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"'
                ' xsi:noNamespaceSchemaLocation='
                '"http://sumo.dlr.de/xsd/routes_file.xsd">\n\n')
        f.write("    <!-- Indian-context vehicle types (GATI contract §3.3) -->\n")
        for vt in VTYPES:
            f.write(vtype_xml(vt) + "\n")
        f.write("\n")
        for trip in all_trips:
            # Stamp the vType onto the trip so SUMO knows which type to use
            vtype_id = trip.get("type", "passenger")
            f.write(f"    {ET.tostring(trip, encoding='unicode').strip()}\n")
        f.write("</routes>\n")


def main():
    parser = argparse.ArgumentParser(description="Generate GATI Indian-context route files")
    parser.add_argument("--net", required=True, help="Path to .net.xml file")
    parser.add_argument("--out", required=True, help="Output .rou.xml path")
    args = parser.parse_args()

    print(f"Network : {args.net}")
    print(f"Output  : {args.out}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp_dir:
        all_trips = []
        for vt in VTYPES:
            print(f"  Generating trips for {vt['id']} ({int(vt['fraction']*100)}%)...")
            trip_files = generate_trips_for_type(args.net, vt, tmp_dir)
            trips = merge_trips(trip_files)
            # Tag each trip with its vType id
            for t in trips:
                t.set("type", vt["id"])
            all_trips.extend(trips)
            print(f"    -> {len(trips)} trips")

        print(f"\nTotal trips: {len(all_trips)}")
        write_rou_xml(args.out, all_trips)

    print(f"Written: {args.out}")

    # Fleet distribution check
    from collections import Counter
    c = Counter()
    tree = ET.parse(args.out)
    for trip in tree.findall(".//trip"):
        c[trip.get("type", "unknown")] += 1
    total = sum(c.values())
    print("\nFleet distribution:")
    for vt in VTYPES:
        count = c.get(vt["id"], 0)
        pct = 100 * count / total if total else 0
        target = int(vt["fraction"] * 100)
        print(f"  {vt['id']:15s}: {count:5d} trips  ({pct:.1f}%  target {target}%)")


if __name__ == "__main__":
    main()
