# CP05-01 baseline renders from the unmodified source copy (no save).
import bpy, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import cp05_common as C

out = sys.argv[sys.argv.index("--") + 1]
C.setup_render(640, 16)
files = C.render_views(out, "Baseline")
print("BASELINE_RENDERS", len(files))
for f in files:
    print(" ", f)
