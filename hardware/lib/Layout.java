import java.io.*;
import java.nio.file.*;
import java.util.*;

/** Placement (simulated annealing) and two-layer routing (negotiated congestion) for any paraSynth board.
 *  java -Ddir=<gen folder> Layout.java. Reads geom.txt. "place" writes placement.txt; "route" writes routes.txt. Units are millimetres. */
public class Layout {
    static final String DIR = System.getProperty("dir", ".") + "/";
    static final double W, H; static final double[] HWID = {0.1, 0.2};   // half widths: signal, supply
    static final Set<String> PLANES = new HashSet<>(), VIAPAD = new HashSet<>(); static String HEAVY = "", LIGHT = "", WIDE = "";
    static final Map<String, double[]> SEEDS = new LinkedHashMap<>(); static final List<double[]> KEEP = new ArrayList<>();
    static {
        double w = 0, h = 0;
        try { for (String s : Files.readAllLines(Path.of(DIR + "geom.txt"))) { String[] f = s.trim().split("\\s+"); switch (f[0]) {
            case "SIZE": w = d(f[1]); h = d(f[2]); break; case "HALF": HWID[0] = d(f[1]); HWID[1] = d(f[2]); break;
            case "PLANE": PLANES.add(f[1]); break; case "VIAPAD": VIAPAD.add(f[1]); break;
            case "HEAVY": HEAVY = f[1]; break; case "LIGHT": LIGHT = f[1]; break; case "WIDE": WIDE = f[1]; break;
            case "SEED": SEEDS.put(f[1], new double[]{d(f[2]), d(f[3])}); break; case "KEEP": KEEP.add(new double[]{d(f[1]), d(f[2]), d(f[3]), d(f[4])}); break; default: } }
        } catch (IOException e) { throw new RuntimeException(e); }
        W = w; H = h;
    }
    static class Pad { String num, net; double x, y, w, h; boolean thru; }
    static class Part {
        String ref, near, block; double l, t, r, b, x, y; int rot; boolean fixed; List<Pad> pads = new ArrayList<>();
        double[] box() { // courtyard after rotation, absolute
            double[] a = turn(l, t, rot), c = turn(r, b, rot);
            return new double[]{x + Math.min(a[0], c[0]), y + Math.min(a[1], c[1]), x + Math.max(a[0], c[0]), y + Math.max(a[1], c[1])};
        }
        double[] at(Pad p) { double[] d = turn(p.x, p.y, rot); return new double[]{x + d[0], y + d[1]}; }
    }
    static double[] turn(double x, double y, int q) {
        switch (q & 3) { case 1: return new double[]{y, -x}; case 2: return new double[]{-x, -y}; case 3: return new double[]{-y, x}; }
        return new double[]{x, y};
    }
    static LinkedHashMap<String, Part> parts = new LinkedHashMap<>();

    static void load() throws IOException {
        Part p = null;
        for (String s : Files.readAllLines(Path.of(DIR + "geom.txt"))) {
            String[] f = s.trim().split("\\s+");
            if (f[0].equals("PART")) {
                p = new Part(); p.ref = f[1]; p.l = d(f[2]); p.t = d(f[3]); p.r = d(f[4]); p.b = d(f[5]); p.near = f[6]; p.block = f[7]; if (f.length > 9) { p.x = d(f[8]); p.y = d(f[9]); p.rot = Integer.parseInt(f[10]); p.fixed = true; }
                parts.put(p.ref, p);
            } else if (f[0].equals("PAD")) {
                Pad q = new Pad(); q.num = f[1]; q.x = d(f[2]); q.y = d(f[3]); q.w = d(f[4]); q.h = d(f[5]);
                q.thru = f[6].equals("1"); q.net = f[7]; p.pads.add(q);
            }
        }
    }
    static double d(String s) { return Double.parseDouble(s); }

    // ------------------------------------------------------------------ placement
    static Part[] P; static List<int[]>[] netPins; static double[] netW; static List<Integer>[] partNets; static double[] netCost;
    static int[][] nearRef;

    static double hp(int n) {
        double a = 1e9, b = -1e9, c = 1e9, e = -1e9;
        for (int[] q : netPins[n]) {
            double[] v = P[q[0]].at(P[q[0]].pads.get(q[1]));
            a = Math.min(a, v[0]); b = Math.max(b, v[0]); c = Math.min(c, v[1]); e = Math.max(e, v[1]);
        }
        return netW[n] * (b - a + e - c);
    }
    static double local(int i, double ov) { // overlap, edge and decoupling terms for one part
        double s = 0; double[] a = P[i].box(); double m = P[i].fixed ? 0 : 0.28;
        if (!P[i].fixed) {
            double o = Math.max(0, 1.2 - a[0]) + Math.max(0, 1.2 - a[1]) + Math.max(0, a[2] - W + 1.2) + Math.max(0, a[3] - H + 1.2);
            s += 40 * o + (o > 0 ? ov * 6 : 0);
        }
        for (int j = 0; j < P.length; j++) if (j != i) {
            double[] b = P[j].box();
            double g = 0.28; // room between courtyards for vias
            double ox = Math.min(a[2], b[2]) - Math.max(a[0], b[0]) + g, oy = Math.min(a[3], b[3]) - Math.max(a[1], b[1]) + g;
            if (ox > 0 && oy > 0) s += ov * (Math.min(ox, oy) * 4 + ox * oy);
        }
        s += nearCost(i);
        for (int j = 0; j < P.length; j++) if (nearRef[j] != null && nearRef[j][0] == i && j != i) s += nearCost(j);
        if (!P[i].fixed) for (double[] k : KEEP) { double ox = Math.min(a[2], k[2]) - Math.max(a[0], k[0]), oy = Math.min(a[3], k[3]) - Math.max(a[1], k[1]); if (ox > 0 && oy > 0) s += ov * (Math.min(ox, oy) * 4 + ox * oy); }
        return s;
    }
    static double nearCost(int j) {
        if (nearRef[j] == null) return 0;
        Part ic = P[nearRef[j][0]]; double[] a = ic.at(ic.pads.get(nearRef[j][1])), b = P[j].at(P[j].pads.get(nearRef[j][2]));
        double dist = Math.hypot(a[0] - b[0], a[1] - b[1]);
        return 2.5 * dist + 12 * Math.max(0, dist - 3.2);
    }
    @SuppressWarnings("unchecked")
    static double anneal(long seed, long millis) {
        Random R = new Random(seed); int n = P.length;
        List<Integer> mov = new ArrayList<>(); for (int i = 0; i < n; i++) if (!P[i].fixed) mov.add(i);
        for (int k = 0; k < netCost.length; k++) netCost[k] = hp(k);
        long t0 = System.currentTimeMillis(); double T0 = 30, T1 = 0.05, T = T0, ov = 1, span = 40; long it = 0;
        while (true) {
            if ((it++ & 1023) == 0) {
                double u = (System.currentTimeMillis() - t0) / (double) millis; if (u >= 1) break;
                T = T0 * Math.pow(T1 / T0, u); ov = 2 + 60 * u; span = 0.4 + 40 * Math.pow(1 - u, 2);
            }
            int i = mov.get(R.nextInt(mov.size())), j = -1; Part p = P[i];
            boolean big = p.ref.charAt(0) == 'U';
            double x = p.x, y = p.y; int rot = p.rot; double qx = 0, qy = 0;
            int kind = R.nextInt(10);
            if (kind < 2 && !big) { j = mov.get(R.nextInt(mov.size())); if (j == i || P[j].ref.charAt(0) == 'U') continue; qx = P[j].x; qy = P[j].y; }
            Set<Integer> ns = new HashSet<>(partNets[i]); if (j >= 0) ns.addAll(partNets[j]);
            double before = local(i, ov) + (j >= 0 ? local(j, ov) : 0); for (int k : ns) before += netCost[k];
            if (j >= 0) { p.x = qx; p.y = qy; P[j].x = x; P[j].y = y; }
            else if (kind < 4) p.rot = R.nextInt(4);
            else {
                double s = big ? Math.min(span, 6) : span;
                p.x = Math.round((x + (R.nextDouble() * 2 - 1) * s) * 10) / 10.0; p.y = Math.round((y + (R.nextDouble() * 2 - 1) * s) * 10) / 10.0;
            }
            double after = local(i, ov) + (j >= 0 ? local(j, ov) : 0); double[] nc = new double[ns.size()]; int z = 0;
            for (int k : ns) { nc[z] = hp(k); after += nc[z++]; }
            if (after <= before || R.nextDouble() < Math.exp((before - after) / T)) { z = 0; for (int k : ns) netCost[k] = nc[z++]; }
            else { p.x = x; p.y = y; p.rot = rot; if (j >= 0) { P[j].x = qx; P[j].y = qy; } }
        }
        double s = 0; for (double c : netCost) s += c; for (int i = 0; i < n; i++) s += local(i, 60);
        return s;
    }
    static void fix(String r, double x, double y, int rot, boolean f) { Part p = parts.get(r); p.x = x; p.y = y; p.rot = rot; p.fixed = f; }

    @SuppressWarnings("unchecked")
    static void place(long millis, long seed) throws IOException {
        P = parts.values().toArray(new Part[0]); Map<String, Integer> idx = new HashMap<>(); for (int i = 0; i < P.length; i++) idx.put(P[i].ref, i);
        Random R = new Random(seed); Set<String> set = new HashSet<>();
        for (Part p : P) if (p.fixed) set.add(p.ref); else if (SEEDS.containsKey(p.ref)) { double[] c = SEEDS.get(p.ref); p.x = c[0]; p.y = c[1]; set.add(p.ref); }
        Map<String, Integer> size = new HashMap<>(); for (Part p : P) for (Pad q : p.pads) size.merge(q.net, 1, Integer::sum);
        for (int round = 0; round < 12; round++) for (Part p : P) if (!set.contains(p.ref)) {   // start each part beside what it connects to
            double sx = 0, sy = 0, sw = 0;
            if (!p.near.equals("-")) { String q = p.near.split("\\.")[0]; if (set.contains(q)) { sx = parts.get(q).x; sy = parts.get(q).y; sw = 1; } }
            else for (Part o : P) if (o != p && set.contains(o.ref)) for (Pad u : p.pads) for (Pad v : o.pads) if (u.net.equals(v.net) && !u.net.equals("-") && size.get(u.net) < 9) { double[] c = o.at(v); double g = 1.0 / size.get(u.net); sx += c[0] * g; sy += c[1] * g; sw += g; }
            if (sw == 0 && round < 11) continue; if (sw == 0) { sx = W / 2; sy = H / 2; sw = 1; }
            p.x = Math.min(W - 5, Math.max(5, sx / sw + R.nextGaussian() * 5)); p.y = Math.min(H - 5, Math.max(5, sy / sw + R.nextGaussian() * 5)); p.rot = R.nextInt(4); set.add(p.ref);
        }
        Map<String, List<int[]>> nm = new LinkedHashMap<>();
        for (int i = 0; i < P.length; i++) for (int k = 0; k < P[i].pads.size(); k++) { String s = P[i].pads.get(k).net; if (!s.equals("-")) nm.computeIfAbsent(s, q -> new ArrayList<>()).add(new int[]{i, k}); }
        nm.remove("GND"); nm.keySet().removeAll(PLANES);
        netPins = new List[nm.size()]; netW = new double[nm.size()]; netCost = new double[nm.size()]; partNets = new List[P.length];
        for (int i = 0; i < P.length; i++) partNets[i] = new ArrayList<>();
        int z = 0;
        for (var e : nm.entrySet()) {
            String s = e.getKey(); netPins[z] = e.getValue(); netW[z] = 1;
            if (s.matches(LIGHT)) netW[z] = 0.25;
            // current-summing nodes pick up noise most easily, so keep them shortest
if (s.matches(HEAVY)) netW[z] = 2;
            for (int[] q : e.getValue()) if (!partNets[q[0]].contains(z)) partNets[q[0]].add(z);
            z++;
        }
        nearRef = new int[P.length][];
        for (int i = 0; i < P.length; i++) if (!P[i].near.equals("-")) {
            String[] q = P[i].near.split("\\."); int c = idx.get(q[0]);
            for (int k = 0; k < P[c].pads.size(); k++) if (P[c].pads.get(k).num.equals(q[1]))
                for (int m = 0; m < P[i].pads.size(); m++) if (P[i].pads.get(m).net.equals(P[c].pads.get(k).net)) nearRef[i] = new int[]{c, k, m};
        }
        double cost = anneal(seed, millis); int bad = 0; double worst = 0;
        for (int i = 0; i < P.length; i++) for (int j = i + 1; j < P.length; j++) {
            double[] a = P[i].box(), b = P[j].box();
            if (P[i].fixed && P[j].fixed) continue;            // chosen by hand; the board rule check compares their true outlines
            if (Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 0.001 && Math.min(a[3], b[3]) - Math.max(a[1], b[1]) > 0.001) { bad++; System.out.println("overlap " + P[i].ref + " " + P[j].ref); }
        }
        for (Part p : P) if (!p.fixed) { double[] a = p.box(); if (a[0] < 0.9 || a[1] < 0.9 || a[2] > W - 0.9 || a[3] > H - 0.9) { bad++; System.out.println("over the edge " + p.ref); } }
        for (int i = 0; i < P.length; i++) if (nearRef[i] != null) {
            Part c = P[nearRef[i][0]]; double[] a = c.at(c.pads.get(nearRef[i][1])), b = P[i].at(P[i].pads.get(nearRef[i][2]));
            worst = Math.max(worst, Math.hypot(a[0] - b[0], a[1] - b[1]));
        }
        double len = 0; for (int k = 0; k < netPins.length; k++) len += hp(k) / netW[k];
        System.out.printf("seed %d cost %.0f wire %.0f mm overlaps %d farthest decoupling %.1f mm%n", seed, cost, len, bad, worst);
        try (PrintWriter w = new PrintWriter(DIR + "placement_" + seed + ".txt")) {
            w.printf("COST %.1f %d%n", cost, bad); for (Part p : P) w.printf(Locale.ROOT, "%s %.2f %.2f %d%n", p.ref, p.x, p.y, p.rot);
        }
    }

    // -------------------------------------------------------------------- routing
    static final double G = 0.1, CLR = 0.2, VR = 0.3; static final int NX = (int) (W / G) + 1, NY = (int) (H / G) + 1, N = NX * NY;
    static int[][] own = new int[4][N]; static int[] ownV = new int[N];  // 0 free, >0 only that net, -1 nobody
    static short[][] occ = new short[4][N]; static short[] occV = new short[N];
    static float[][] hist = new float[2][N];
    static class Net { int id, cls; String name; boolean plane; List<double[]> pads = new ArrayList<>(); List<int[]> paths = new ArrayList<>(); Set<Integer> vias = new LinkedHashSet<>(); int[][] st = new int[5][]; }
    static void block(int[] m, double x0, double y0, double x1, double y1, double r, int id) {
        for (int j = Math.max(0, (int) ((y0 - r) / G)); j <= Math.min(NY - 1, (int) ((y1 + r) / G) + 1); j++)
            for (int i = Math.max(0, (int) ((x0 - r) / G)); i <= Math.min(NX - 1, (int) ((x1 + r) / G) + 1); i++) {
                double x = i * G, y = j * G, dx = Math.max(0, Math.max(x0 - x, x - x1)), dy = Math.max(0, Math.max(y0 - y, y - y1));
                if (dx * dx + dy * dy < r * r - 1e-9) { int c = j * NX + i; m[c] = m[c] == 0 || m[c] == id ? id : -1; }
            }
    }
    static int[][] disc = new int[8][];
    static int[] discOf(double r) { // offsets with distance < r
        List<Integer> l = new ArrayList<>(); int k = (int) Math.ceil(r / G);
        for (int j = -k; j <= k; j++) for (int i = -k; i <= k; i++) if (Math.hypot(i, j) * G < r - 1e-9) { l.add(i); l.add(j); }
        return l.stream().mapToInt(v -> v).toArray();
    }
    static int[] mark = new int[N]; static int stamp = 0;
    static int[] buf = new int[4 * N];
    static int spread(int c, int[] o, int n) {
        int cx = c % NX, cy = c / NX;
        for (int k = 0; k < o.length; k += 2) { int x = cx + o[k], y = cy + o[k + 1]; if (x < 0 || y < 0 || x >= NX || y >= NY) continue; int q = y * NX + x; if (mark[q] != stamp) { mark[q] = stamp; buf[n++] = q; } }
        return n;
    }
    static int[][] TT = new int[4][], VT = new int[2][], TV = new int[2][]; static int[] VV;
    static void commit(Net t, int sign) {
        if (sign > 0) {
            for (int m = 0; m < 4; m++) { // m = class*2 + layer
                stamp++; int n = 0;
                for (int[] p : t.paths) for (int s : p) if (s / N == (m & 1)) n = spread(s % N, TT[t.cls * 2 + (m >> 1)], n);
                for (int v : t.vias) n = spread(v, VT[m >> 1], n);
                t.st[m] = Arrays.copyOf(buf, n);
            }
            stamp++; int n = 0;
            for (int[] p : t.paths) for (int s : p) n = spread(s % N, TV[t.cls], n);
            for (int v : t.vias) n = spread(v, VV, n);
            t.st[4] = Arrays.copyOf(buf, n);
        }
        for (int m = 0; m < 4; m++) if (t.st[m] != null) for (int c : t.st[m]) occ[m][c] += sign;
        if (t.st[4] != null) for (int c : t.st[4]) occV[c] += sign;
    }
    static float[] gc = new float[2 * N]; static int[] from = new int[2 * N], seen = new int[2 * N]; static int run = 0;
    static long[] heap = new long[1 << 22]; static int hn;
    static void push(float f, int s) { if (hn + 1 >= heap.length) heap = Arrays.copyOf(heap, heap.length * 2); long v = ((long) Float.floatToIntBits(f) << 32) | s; int i = ++hn; while (i > 1 && heap[i >> 1] > v) { heap[i] = heap[i >> 1]; i >>= 1; } heap[i] = v; }
    static long pop() { long r = heap[1], v = heap[hn--]; int i = 1; while (2 * i <= hn) { int c = 2 * i; if (c < hn && heap[c + 1] < heap[c]) c++; if (heap[c] >= v) break; heap[i] = heap[c]; i = c; } heap[i] = v; return r; }

    static boolean inPad(double[] p, int s) {
        if (p[4] == 0 && s / N == 1) return false; int c = s % N; double x = (c % NX) * G, y = (c / NX) * G;
        // square-ish pads are often round, so only their inscribed circle counts as copper
        if (Math.abs(p[2] - p[3]) < 0.1) return Math.hypot(x - p[0], y - p[1]) <= p[2] / 2 - 0.1;
        return Math.abs(x - p[0]) <= p[2] / 2 - 0.04 && Math.abs(y - p[1]) <= p[3] / 2 - 0.04;
    }
    static void padCells(double[] p, List<Integer> out) {
        for (int j = (int) ((p[1] - p[3] / 2) / G); j <= (p[1] + p[3] / 2) / G + 1; j++) for (int i = (int) ((p[0] - p[2] / 2) / G); i <= (p[0] + p[2] / 2) / G + 1; i++)
            if (i >= 0 && j >= 0 && i < NX && j < NY) for (int l = 0; l < 2; l++) { int s = l * N + j * NX + i; if (inPad(p, s)) out.add(s); }
    }
    /** Path from any source to the target pad, or to any legal via spot when target is null. */
    static int[] search(Net t, List<Integer> src, double[] tgt, float pf) {
        run++; hn = 0; int id = t.id, k = t.cls * 2;
        for (int s : src) { gc[s] = 0; seen[s] = run; from[s] = -1; push(h(tgt, s), s); }
        int[] DX = {1, -1, 0, 0, 1, 1, -1, -1}, DY = {0, 0, 1, -1, 1, -1, 1, -1};
        while (hn > 0) {
            long v = pop(); int s = (int) v; float f = Float.intBitsToFloat((int) (v >>> 32)); if (f > gc[s] + h(tgt, s) + 1e-3) continue;
            int l = s / N, c = s % N;
            if (tgt != null ? inPad(tgt, s) : (ownV[c] == 0 || ownV[c] == id) && (t.vias.contains(c) || occV[c] == 0 && room(t, c) || gc[s] > 400)) {
                List<Integer> r = new ArrayList<>(); for (int q = s; q >= 0; q = from[q]) r.add(q); Collections.reverse(r); return r.stream().mapToInt(q -> q).toArray();
            }
            int x = c % NX, y = c / NX;
            for (int e = 0; e < 8; e++) {
                int a = x + DX[e], b = y + DY[e]; if (a < 5 || b < 5 || a > NX - 6 || b > NY - 6) continue; int q = b * NX + a, o = own[k + l][q]; if (o != 0 && o != id) continue;
                float g = gc[s] + (e < 4 ? 1f : 1.414f) * (1 + hist[l][q]) * (1 + pf * occ[k + l][q]); int u = l * N + q;
                if (seen[u] != run || g < gc[u] - 1e-4) { gc[u] = g; seen[u] = run; from[u] = s; push(g + h(tgt, u), u); }
            }
            if (tgt != null) {
                int u = (1 - l) * N + c, o = own[k + 1 - l][c];
                if ((ownV[c] == 0 || ownV[c] == id) && (o == 0 || o == id) && room(t, c)) {
                    float g = gc[s] + 14 * (1 + pf * occV[c]);
                    if (seen[u] != run || g < gc[u] - 1e-4) { gc[u] = g; seen[u] = run; from[u] = s; push(g + h(tgt, u), u); }
                }
            }
        }
        return null;
    }
    /** Same-net vias must share a hole or keep their drills well apart. */
    static boolean room(Net t, int c) {
        for (int v : t.vias) if (v != c && Math.hypot(v % NX - c % NX, v / NX - c / NX) * G < 0.75) return false;
        return true;
    }
    static float h(double[] t, int s) { if (t == null) return 0; int c = s % N; double dx = Math.max(0, Math.abs((c % NX) - t[0] / G) - t[2] / 2 / G), dy = Math.max(0, Math.abs((c / NX) - t[1] / G) - t[3] / 2 / G); return (float) (Math.max(dx, dy) + 0.414 * Math.min(dx, dy)) * 0.999f; }

    static boolean routeNet(Net t, float pf) {
        t.paths.clear(); t.vias.clear();
        if (t.plane) {
            for (double[] p : t.pads) if (p[4] == 0) {
                List<Integer> src = new ArrayList<>(); padCells(p, src); int[] r = search(t, src, null, pf);
                if (r == null) { System.out.printf("stuck at %.2f %.2f size %.2f x %.2f, %d start cells%n", p[0], p[1], p[2], p[3], src.size()); return false; } t.paths.add(r); t.vias.add(r[r.length - 1] % N);
            }
            return true;
        }
        List<double[]> left = new ArrayList<>(t.pads); List<double[]> done = new ArrayList<>(); done.add(left.remove(0)); List<Integer> tree = new ArrayList<>(); padCells(done.get(0), tree);
        while (!left.isEmpty()) {
            double best = 1e9; double[] b = null;
            for (double[] p : left) for (double[] q : done) { double e = Math.hypot(p[0] - q[0], p[1] - q[1]); if (e < best) { best = e; b = p; } }
            int[] r = search(t, tree, b, pf); if (r == null) return false; t.paths.add(r);
            for (int i = 1; i < r.length; i++) if (r[i] / N != r[i - 1] / N) t.vias.add(r[i] % N);
            for (int s : r) tree.add(s); padCells(b, tree); left.remove(b); done.add(b);
        }
        return true;
    }
    static void route(long millis) throws IOException {
        for (String s : Files.readAllLines(Path.of(DIR + "placement.txt"))) { String[] f = s.split(" "); if (f[0].equals("COST")) continue; fix(f[0], d(f[1]), d(f[2]), Integer.parseInt(f[3]), true); }
        Map<String, Net> nets = new LinkedHashMap<>();
        for (Part p : parts.values()) for (Pad q : p.pads) if (!q.net.equals("-")) {
            Net t = nets.computeIfAbsent(q.net, k -> new Net()); t.name = q.net; double[] c = p.at(q); boolean sw = (p.rot & 1) == 1;
            t.pads.add(new double[]{c[0], c[1], sw ? q.h : q.w, sw ? q.w : q.h, q.thru ? 1 : 0});
        }
        int id = 0; for (Net t : nets.values()) { t.id = ++id; t.plane = PLANES.contains(t.name); t.cls = t.plane || t.name.matches(WIDE) ? 1 : 0; }
        if (PLANES.contains("GND")) nets.get("GND").cls = 0;
        for (int a = 0; a < 2; a++) { for (int b = 0; b < 2; b++) TT[a * 2 + b] = discOf(HWID[a] + HWID[b] + CLR); VT[a] = discOf(VR + HWID[a] + CLR); TV[a] = discOf(HWID[a] + VR + CLR); } VV = discOf(2 * VR + CLR);
        for (Part p : parts.values()) for (Pad q : p.pads) {
            double[] c = p.at(q); boolean sw = (p.rot & 1) == 1; double w = (sw ? q.h : q.w) / 2, hh = (sw ? q.w : q.h) / 2; int n = q.net.equals("-") ? -1 : nets.get(q.net).id;
            boolean hole = p.ref.charAt(0) == 'H'; if (hole) n = -1;
            for (int k = 0; k < 2; k++) for (int l = 0; l < 2; l++) if (l == 0 || q.thru || hole) block(own[k * 2 + l], c[0] - w, c[1] - hh, c[0] + w, c[1] + hh, HWID[k] + CLR + (hole ? 0.2 : 0), n);
            block(ownV, c[0] - w, c[1] - hh, c[0] + w, c[1] + hh, VR + CLR + (hole ? 0.2 : 0), n);
            // no vias inside solder pads, except the DAC's ground pad which needs one
            if (!VIAPAD.contains(p.ref + "." + q.num)) block(ownV, c[0] - w, c[1] - hh, c[0] + w, c[1] + hh, q.thru ? VR + 0.25 : VR * 0.75, -1);
        }
        for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) if (i < 8 || j < 8 || i > NX - 9 || j > NY - 9) ownV[j * NX + i] = -1;
        List<Net> order = new ArrayList<>(nets.values());
        order.sort(Comparator.comparingDouble(t -> { double a = 1e9, b = -1e9, c = 1e9, e = -1e9; for (double[] p : t.pads) { a = Math.min(a, p[0]); b = Math.max(b, p[0]); c = Math.min(c, p[1]); e = Math.max(e, p[1]); } return t.plane ? -1 : b - a + e - c; }));
        long t0 = System.currentTimeMillis(); float pf = 0.6f; List<Net> todo = order; int it = 0;
        while (!todo.isEmpty()) {
            it++;
            for (Net t : todo) { if (it > 1) commit(t, -1); if (!routeNet(t, pf)) { System.out.println("NO PATH " + t.name); System.exit(2); } commit(t, 1); }
            List<Net> bad = new ArrayList<>(); int cells = 0;
            for (Net t : order) {
                int n = 0; for (int[] p : t.paths) for (int s : p) if (occ[t.cls * 2 + s / N][s % N] > 1) { n++; hist[s / N][s % N] += 0.4f; }
                for (int v : t.vias) if (occV[v] > 1) { n++; hist[0][v] += 0.4f; hist[1][v] += 0.4f; } if (n > 0) { bad.add(t); cells += n; }
            }
            if (it % 5 == 1 || bad.isEmpty()) { StringBuilder sb = new StringBuilder(); for (Net t : bad) if (bad.size() < 9) sb.append(' ').append(t.name); System.out.printf("pass %d: %d nets in conflict, %d cells, %.0f s%s%n", it, bad.size(), cells, (System.currentTimeMillis() - t0) / 1e3, sb); }
            pf = Math.min(pf * 1.35f, 60); todo = bad; if (System.currentTimeMillis() - t0 > millis) break;
        }
        int seg = 0, via = 0; double len = 0;
        try (PrintWriter w = new PrintWriter(DIR + "routes.txt")) {
            for (Net t : order) {
                for (int[] p : t.paths) {
                    int a = 0;
                    for (int i = 1; i < p.length; i++) {
                        boolean end = i == p.length - 1 || p[i + 1] - p[i] != p[i] - p[i - 1] || p[i] / N != p[i - 1] / N || p[i + 1] / N != p[i] / N;
                        if (p[i] / N != p[a] / N) { a = i; continue; }
                        if (end) { int u = p[a] % N, v = p[i] % N; w.printf(Locale.ROOT, "SEG %s %d %.1f %.1f %.1f %.1f %.2f%n", t.name, p[a] / N, u % NX * G, u / NX * G, v % NX * G, v / NX * G, 2 * HWID[t.cls]); seg++; len += Math.hypot(u % NX - v % NX, u / NX - v / NX) * G; a = i; }
                    }
                }
                for (int v : t.vias) { w.printf(Locale.ROOT, "VIA %s %.1f %.1f%n", t.name, v % NX * G, v / NX * G); via++; }
            }
        }
        System.out.printf("%s: %d segments, %d vias, %.0f mm of track, %.0f s%n", todo.isEmpty() ? "ROUTED" : "INCOMPLETE", seg, via, len, (System.currentTimeMillis() - t0) / 1e3);
    }
    public static void main(String[] a) throws IOException { load(); if (a[0].equals("place")) place(Long.parseLong(a[1]) * 1000, Long.parseLong(a[2])); else route(Long.parseLong(a[1]) * 1000); }
}
