"""Convert existing export data to JsonUtility-compatible input. Does not open source art."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "Tools/M02"
OUT = ROOT / "Assets/AETHER/M02/Import"

def main():
    manifest = json.loads((TOOLS / "asset-manifest.json").read_text())
    terrain = json.loads((TOOLS / "terrain-heightmap.json").read_text())
    assets = []
    for name, entry in manifest.items():
        if entry.get("error") or not entry.get("exported"):
            raise ValueError(f"Asset export incomplete: {name}")
        materials = []
        for material_name, data in entry["materials"].items():
            if data is None:
                raise ValueError(f"Empty material: {name} / {material_name}")
            r, g, b = data["base_color"] or (0.7, 0.7, 0.7)
            emission = data.get("emission")
            er, eg, eb = emission["color"] if emission else (0.0, 0.0, 0.0)
            materials.append(dict(name=material_name, r=r, g=g, b=b, er=er, eg=eg,
                                  eb=eb, es=emission["strength"] if emission else 0.0))
        assets.append(dict(name=name, kind=entry["kind"], size=entry["size"],
                           trunkRadius=entry.get("trunk_radius") or 0.0,
                           tris=entry["tris"], materials=materials))
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"assets": assets})
    (TOOLS / "unity-manifest.json").write_text(text, encoding="utf-8")
    (OUT / "unity-manifest.json").write_text(text, encoding="utf-8")
    heightmap = dict(cols=terrain["cols"], rows=terrain["rows"], step=terrain["step"],
                     originX=terrain["origin"][0], originY=terrain["origin"][1],
                     h=[-999.0 if v is None else v for row in terrain["heights"] for v in row],
                     w=[v for row in terrain["walkable"] for v in row])
    (OUT / "terrain-heightmap.json").write_text(json.dumps(heightmap), encoding="utf-8")
    print(f"Converted {len(assets)} assets and {heightmap['cols']}x{heightmap['rows']} heightmap.")

if __name__ == "__main__":
    main()
