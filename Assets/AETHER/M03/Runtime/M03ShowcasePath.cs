using System;
using System.Collections.Generic;
using UnityEngine;

namespace Aether.M03
{
    /// <summary>
    /// CP16 showcase navigation. Builds a 0.5 m walkability grid over the M025 route once, then
    /// answers A* queries between two world points. A cell is walkable when a downward ray finds
    /// a surface no steeper than ~44 degrees AND a character-sized capsule stands clear on it --
    /// that rejects tree canopies, rocks and the inside of geometry that a plain height sample
    /// would happily accept. The grid exists only for the offline showcase capture; gameplay
    /// never touches it.
    /// </summary>
    public sealed class M03ShowcasePath
    {
        private const float Cell = 0.5f;
        private const float CapsuleRadius = 0.34f;
        private const float CapsuleLow = 0.35f;
        private const float CapsuleHigh = 1.45f;
        private const float MaxRise = 0.62f;      // cardinal step: ~51 degrees, matches CC slopeLimit 50
        private const float MaxRiseDiag = 0.85f;
        private const float MaxDrop = 1.5f;

        private static readonly RaycastHit[] Hits = new RaycastHit[64];
        private static readonly Collider[] Overlaps = new Collider[16];
        private static bool meshQueryWarned;

        private float minX, minZ;
        private int width, height;
        private float[] ground;
        private bool[] open;
        private float[] gScore;
        private int[] cameFrom;
        private ushort[] stamp;
        private ushort generation;

        public bool Built => open != null;
        public int OpenCount { get; private set; }
        public int CellCount => open != null ? open.Length : 0;
        public int LastCells { get; private set; }
        public float LastLength { get; private set; }
        public Vector3 LastGoal { get; private set; }
        /// <summary>3D distance between the requested point and the standing spot actually used.</summary>
        public float LastGoalDistance { get; private set; }
        /// <summary>Why the last query failed, for the path probe log.</summary>
        public string LastNote { get; private set; } = "";

        public float CellSize => Cell;

        // ------------------------------------------------------------------ build

        public void Build(IReadOnlyList<Vector3> points, float margin = 8f)
        {
            if (points == null || points.Count == 0) throw new ArgumentException("points");
            float x0 = float.MaxValue, x1 = float.MinValue, z0 = float.MaxValue, z1 = float.MinValue;
            for (int i = 0; i < points.Count; i++)
            {
                Vector3 p = points[i];
                if (p.x < x0) x0 = p.x;
                if (p.x > x1) x1 = p.x;
                if (p.z < z0) z0 = p.z;
                if (p.z > z1) z1 = p.z;
            }
            minX = x0 - margin;
            minZ = z0 - margin;
            width = Mathf.CeilToInt((x1 + margin - minX) / Cell) + 1;
            height = Mathf.CeilToInt((z1 + margin - minZ) / Cell) + 1;
            int count = width * height;
            ground = new float[count];
            open = new bool[count];
            gScore = new float[count];
            cameFrom = new int[count];
            stamp = new ushort[count];
            generation = 0;

            OpenCount = 0;
            for (int gz = 0; gz < height; gz++)
            {
                for (int gx = 0; gx < width; gx++)
                {
                    int index = gz * width + gx;
                    if (ProbeGround(minX + gx * Cell, minZ + gz * Cell, out float y))
                    {
                        ground[index] = y;
                        open[index] = true;
                        OpenCount++;
                    }
                    else
                    {
                        ground[index] = float.NaN;
                    }
                }
            }
        }

        /// <summary>Highest surface under (x, z) that a 1.8 m capsule can stand on.</summary>
        public static bool ProbeGround(float x, float z, out float y)
        {
            y = 0f;
            int count = Physics.RaycastNonAlloc(new Vector3(x, 45f, z), Vector3.down, Hits, 110f, ~0,
                QueryTriggerInteraction.Ignore);
            if (count == 0) return false;

            // Highest first: prefer walking on a bridge or ledge over the valley floor beneath it.
            for (int i = 1; i < count; i++)
            {
                RaycastHit hit = Hits[i];
                int j = i - 1;
                while (j >= 0 && Hits[j].point.y < hit.point.y)
                {
                    Hits[j + 1] = Hits[j];
                    j--;
                }
                Hits[j + 1] = hit;
            }

            for (int i = 0; i < count; i++)
            {
                RaycastHit hit = Hits[i];
                if (hit.normal.y < 0.72f) continue;
                if (hit.point.y < -40f) continue;
                if (Blocked(hit.point.x, hit.point.y, hit.point.z)) continue;
                y = hit.point.y;
                return true;
            }
            return false;
        }

        /// <summary>
        /// True when a character capsule standing on (x, y, z) intersects something solid.
        /// Non-convex MeshColliders are the landscape itself: overlap queries are not reliable
        /// against them (they report by bounding box), and standing on one is exactly the point,
        /// so they are skipped. Boxes, capsules, spheres and convex meshes are real obstacles.
        /// </summary>
        private static bool Blocked(float x, float y, float z)
        {
            Vector3 low = new Vector3(x, y + CapsuleLow, z);
            Vector3 high = new Vector3(x, y + CapsuleHigh, z);
            int count = Physics.OverlapCapsuleNonAlloc(low, high, CapsuleRadius, Overlaps, ~0,
                QueryTriggerInteraction.Ignore);
            for (int i = 0; i < count; i++)
            {
                Collider collider = Overlaps[i];
                if (collider == null) continue;
                if (collider is MeshCollider mesh && !mesh.convex)
                {
                    if (!meshQueryWarned)
                    {
                        meshQueryWarned = true;
                        Debug.Log("[CP16PATH] ignoring non-convex landscape mesh overlaps");
                    }
                    continue;
                }
                return true;
            }
            return false;
        }

        // ------------------------------------------------------------------ query

        private int Index(int gx, int gz) => gz * width + gx;

        private bool InGrid(int gx, int gz) => gx >= 0 && gz >= 0 && gx < width && gz < height;

        private Vector3 World(int index, float y)
        {
            int gx = index % width;
            int gz = index / width;
            return new Vector3(minX + gx * Cell, y, minZ + gz * Cell);
        }

        private int NearestCell(Vector3 p, int maxRadiusCells, out float score)
        {
            int bx = Mathf.RoundToInt((p.x - minX) / Cell);
            int bz = Mathf.RoundToInt((p.z - minZ) / Cell);
            int best = -1;
            score = float.MaxValue;
            for (int r = 0; r <= maxRadiusCells; r++)
            {
                for (int dz = -r; dz <= r; dz++)
                {
                    for (int dx = -r; dx <= r; dx++)
                    {
                        if (Mathf.Max(Mathf.Abs(dx), Mathf.Abs(dz)) != r) continue;
                        int gx = bx + dx, gz = bz + dz;
                        if (!InGrid(gx, gz)) continue;
                        int index = Index(gx, gz);
                        if (!open[index]) continue;
                        Vector3 w = World(index, ground[index]);
                        float s = Vector2.Distance(new Vector2(w.x, w.z), new Vector2(p.x, p.z))
                                  + (float.IsNaN(p.y) ? 0f : 2.5f * Mathf.Abs(w.y - p.y));
                        if (s < score)
                        {
                            score = s;
                            best = index;
                        }
                    }
                }
                if (best >= 0) return best;
            }
            return best;
        }

        /// <summary>Nearest walkable cell to a point, within <paramref name="maxDistance"/> metres
        /// (3D). Used to find the standing spot that puts a pickup inside its trigger radius when
        /// the exact point has no collision surface (mesh seams).</summary>
        public bool TryNearestStanding(Vector3 target, float maxDistance, out Vector3 stand)
        {
            stand = target;
            if (!Built)
            {
                if (ProbeGround(target.x, target.z, out float gy))
                {
                    stand = new Vector3(target.x, gy, target.z);
                    return true;
                }
                return false;
            }
            int bx = Mathf.RoundToInt((target.x - minX) / Cell);
            int bz = Mathf.RoundToInt((target.z - minZ) / Cell);
            int radius = Mathf.CeilToInt(maxDistance / Cell);
            int bestIndex = -1;
            float best = maxDistance;
            for (int dz = -radius; dz <= radius; dz++)
            {
                for (int dx = -radius; dx <= radius; dx++)
                {
                    int gx = bx + dx, gz = bz + dz;
                    if (!InGrid(gx, gz)) continue;
                    int index = Index(gx, gz);
                    if (!open[index]) continue;
                    Vector3 w = World(index, ground[index]);
                    // Never climb a roof or canopy to reach something below it: a pickup on a
                    // ledge has no floor up there, and a trigger volume's centre is below its
                    // structure's top.
                    if (w.y - target.y > 0.6f) continue;
                    float d = Vector3.Distance(w, target);
                    if (d <= best)
                    {
                        best = d;
                        bestIndex = index;
                    }
                }
            }
            if (bestIndex < 0) return false;
            stand = World(bestIndex, ground[bestIndex]);
            return true;
        }

        /// <summary>Ground height at exactly (x, z), or NaN when nothing walkable is there.</summary>
        public float GroundAt(float x, float z)
        {
            if (!Built) return ProbeGround(x, z, out float y) ? y : float.NaN;
            int gx = Mathf.RoundToInt((x - minX) / Cell);
            int gz = Mathf.RoundToInt((z - minZ) / Cell);
            if (!InGrid(gx, gz)) return ProbeGround(x, z, out float y2) ? y2 : float.NaN;
            int index = Index(gx, gz);
            return open[index] ? ground[index] : float.NaN;
        }

        private float CellY(int gx, int gz)
        {
            if (!InGrid(gx, gz)) return float.NaN;
            int index = Index(gx, gz);
            return open[index] ? ground[index] : float.NaN;
        }

        /// <summary>A* over the grid, simplified with Ramer-Douglas-Peucker. Returns false when the
        /// goal is not reachable on foot.</summary>
        public bool TryFindPath(Vector3 from, Vector3 to, List<Vector3> outPath)
        {
            if (!Built) return false;
            outPath.Clear();
            LastLength = 0f;
            LastGoal = to;
            LastGoalDistance = float.MaxValue;
            LastNote = "";
            int start = NearestCell(from, 8, out float startScore);
            if (start < 0)
            {
                LastNote = "no start cell near " + from;
                return false;
            }

            // A pickup only needs a standing spot inside its radius: the exact point may land in a
            // seam of the landscape mesh, where there is simply no collider to stand on.
            Vector3 goalPoint = to;
            if (TryNearestStanding(to, 1.45f, out Vector3 near))
            {
                goalPoint = near;
            }
            else if (TryNearestStanding(to, 2.2f, out Vector3 farther))
            {
                goalPoint = farther;
            }
            LastGoalDistance = Vector3.Distance(goalPoint, to);

            int goal = NearestCell(goalPoint, 3, out float goalScore);            LastCells = 0;
            if (goal < 0)
            {
                LastNote = $"no goal cell near {goalPoint} (startCell={start})";
                return false;
            }

            generation++;
            var heap = new MinHeap(1024);
            gScore[start] = 0f;
            cameFrom[start] = -1;
            stamp[start] = generation;
            heap.Push(start, Estimate(start, goal));

            int guard = 400000;
            int visitedCount = 0;
            while (heap.Count > 0 && guard-- > 0)
            {
                int current = heap.Pop();
                visitedCount++;
                if (current == goal) break;
                int cx = current % width;
                int cz = current / width;
                float cg = gScore[current];
                float cy = ground[current];

                for (int dz = -1; dz <= 1; dz++)
                {
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        if (dx == 0 && dz == 0) continue;
                        int nx = cx + dx, nz = cz + dz;
                        float ny = CellY(nx, nz);
                        if (float.IsNaN(ny)) continue;
                        bool diagonal = dx != 0 && dz != 0;
                        float rise = ny - cy;
                        if (rise > (diagonal ? MaxRiseDiag : MaxRise)) continue;
                        if (rise < -MaxDrop) continue;                  // no cliff drops
                        if (diagonal && (float.IsNaN(CellY(cx + dx, cz)) || float.IsNaN(CellY(cx, cz + dz))))
                            continue;                                   // no corner cutting
                        int next = Index(nx, nz);
                        float step = diagonal ? 1.41421356f : 1f;
                        float candidate = cg + step * Cell + 1.6f * Mathf.Abs(rise);
                        if (stamp[next] == generation && candidate >= gScore[next]) continue;
                        stamp[next] = generation;
                        gScore[next] = candidate;
                        cameFrom[next] = current;
                        heap.Push(next, candidate + Estimate(next, goal));
                    }
                }
            }

            if (stamp[goal] != generation)
            {
                LastNote = $"unreachable: start={World(start, ground[start])} " +
                           $"({ground[start]:F2}) goal={World(goal, ground[goal])} ({ground[goal]:F2}) " +
                           $"visited={visitedCount} open={OpenCount}";
                return false;
            }

            var cells = new List<int>(256);
            for (int node = goal; node >= 0; node = cameFrom[node])
            {
                cells.Add(node);
                if (cells.Count > 20000) break;
            }
            cells.Reverse();
            LastCells = cells.Count;

            var raw = new List<Vector3>(cells.Count);
            for (int i = 0; i < cells.Count; i++) raw.Add(World(cells[i], ground[cells[i]]));

            // Keep the goal exact so the pickup radius matches the real shard position.
            raw[raw.Count - 1] = goalPoint;
            Simplify(raw, 0.35f, outPath);
            if (Vector3.Distance(outPath[outPath.Count - 1], goalPoint) > 0.31f) outPath.Add(goalPoint);
            for (int i = 1; i < outPath.Count; i++)
            {
                Vector3 a = outPath[i - 1], b = outPath[i];
                LastLength += Vector2.Distance(new Vector2(a.x, a.z), new Vector2(b.x, b.z));
            }
            return true;
        }

        private float Estimate(int index, int goal)
        {
            int ax = index % width, az = index / width;
            int bx = goal % width, bz = goal / width;
            int dx = Mathf.Abs(ax - bx), dz = Mathf.Abs(az - bz);
            float octile = (dx + dz) + (1.41421356f - 2f) * Mathf.Min(dx, dz);
            return octile * Cell;
        }

        /// <summary>Ramer-Douglas-Peucker: collapse the grid staircase into straight legs.</summary>
        private static void Simplify(List<Vector3> points, float epsilon, List<Vector3> output)
        {
            output.Clear();
            bool[] keep = new bool[points.Count];
            keep[0] = true;
            keep[points.Count - 1] = true;
            var stack = new Stack<(int, int)>();
            stack.Push((0, points.Count - 1));
            while (stack.Count > 0)
            {
                var (a, b) = stack.Pop();
                float worst = -1f;
                int split = -1;
                Vector2 pa = new Vector2(points[a].x, points[a].z);
                Vector2 pb = new Vector2(points[b].x, points[b].z);
                for (int i = a + 1; i < b; i++)
                {
                    Vector2 p = new Vector2(points[i].x, points[i].z);
                    float d = PerpendicularDistance(p, pa, pb);
                    if (d > worst)
                    {
                        worst = d;
                        split = i;
                    }
                }
                if (worst > epsilon && split > 0)
                {
                    keep[split] = true;
                    stack.Push((a, split));
                    stack.Push((split, b));
                }
            }
            for (int i = 0; i < points.Count; i++)
                if (keep[i]) output.Add(points[i]);
            if (output.Count < 2) output.Add(points[points.Count - 1]);
        }

        private static float PerpendicularDistance(Vector2 p, Vector2 a, Vector2 b)
        {
            Vector2 ab = b - a;
            float length = ab.magnitude;
            if (length < 1e-4f) return Vector2.Distance(p, a);
            return Mathf.Abs(ab.x * (p.y - a.y) - ab.y * (p.x - a.x)) / length;
        }

        /// <summary>Minimal binary heap keyed by f-score.</summary>
        private sealed class MinHeap
        {
            private readonly List<int> items;
            private readonly List<float> keys;

            public MinHeap(int capacity)
            {
                items = new List<int>(capacity);
                keys = new List<float>(capacity);
            }

            public int Count => items.Count;

            public void Push(int item, float key)
            {
                items.Add(item);
                keys.Add(key);
                int i = items.Count - 1;
                while (i > 0)
                {
                    int parent = (i - 1) / 2;
                    if (keys[parent] <= keys[i]) break;
                    Swap(i, parent);
                    i = parent;
                }
            }

            public int Pop()
            {
                int top = items[0];
                int last = items.Count - 1;
                items[0] = items[last];
                keys[0] = keys[last];
                items.RemoveAt(last);
                keys.RemoveAt(last);
                int i = 0;
                int n = items.Count;
                while (true)
                {
                    int l = i * 2 + 1, r = l + 1, best = i;
                    if (l < n && keys[l] < keys[best]) best = l;
                    if (r < n && keys[r] < keys[best]) best = r;
                    if (best == i) break;
                    Swap(i, best);
                    i = best;
                }
                return top;
            }

            private void Swap(int a, int b)
            {
                (items[a], items[b]) = (items[b], items[a]);
                (keys[a], keys[b]) = (keys[b], keys[a]);
            }
        }
    }
}
