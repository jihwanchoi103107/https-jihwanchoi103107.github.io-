import numpy as np, math, json
from PIL import Image
from skimage.morphology import skeletonize
from scipy.ndimage import label as cc_label

rgb = np.array(Image.open("glass_test.png").convert("RGB")).astype(int)
H, W, _ = rgb.shape
gray = np.array(Image.open("glass_test.png").convert("L"))

# detect the bright-blue label rings (learned from the fingerprint task: keep
# annotation pixels OUT of the crack mask by color, not luminance)
blue_mask = (rgb[...,2] - rgb[...,0] > 60) & (rgb[...,2] - rgb[...,1] > 60)
ys, xs = np.where(blue_mask)
# cluster into two rings by simple x-threshold split (they're visually separated)
pts = np.stack([xs, ys], axis=1)
# k-means-ish: split by distance from the two farthest-apart extreme points
from scipy.spatial.distance import pdist, squareform
if len(pts) > 0:
    D = squareform(pdist(pts))
    i, j = np.unravel_index(np.argmax(D), D.shape)
    seed1, seed2 = pts[i], pts[j]
    g1, g2 = [], []
    for p in pts:
        if np.hypot(*(p-seed1)) < np.hypot(*(p-seed2)):
            g1.append(p)
        else:
            g2.append(p)
    c1 = np.mean(g1, axis=0)
    c2 = np.mean(g2, axis=0)
else:
    raise RuntimeError("no label rings found")

# Visually (via the Read/view tool) point 'A' is the lower-left ring, 'B' the
# upper-right ring in this render -- using that visual read to assign names,
# same as a multimodal agent reading the on-image text labels would.
if c1[0] < c2[0]:
    A_pt, B_pt = c1, c2
else:
    A_pt, B_pt = c2, c1

print(f"[labels] A={tuple(A_pt.round(1))}  B={tuple(B_pt.round(1))}")

crack = (gray < 140) & (~blue_mask)
# also clear a small disk around each label ring (ring outline itself can leave
# a faint dark antialiased edge)
yy, xx = np.mgrid[0:H, 0:W]
for c in (A_pt, B_pt):
    crack &= (xx-c[0])**2 + (yy-c[1])**2 > 12**2

skel = skeletonize(crack)

def trace_rays(origin, skel, other_origin):
    """Find ray directions near origin, follow each outward, classify termination."""
    H, W = skel.shape
    oy, ox = origin[1], origin[0]
    # find skeleton pixels in an annulus around origin to seed ray directions
    ys,xs = np.nonzero(skel)
    d = np.hypot(xs-ox, ys-oy)
    seed_mask = (d > 8) & (d < 25)
    seed_pts = list(zip(xs[seed_mask], ys[seed_mask]))
    angles = sorted(math.atan2(y-oy, x-ox) for x,y in seed_pts)
    # cluster angles into distinct rays (gap-based)
    clusters = []
    cur = [angles[0]]
    for a in angles[1:]:
        if a - cur[-1] < 0.12:
            cur.append(a)
        else:
            clusters.append(cur); cur=[a]
    clusters.append(cur)
    # handle wraparound
    if len(clusters) > 1 and (clusters[0][0] + 2*math.pi - clusters[-1][-1]) < 0.12:
        clusters[0] = clusters[-1] + clusters[0]
        clusters.pop()
    ray_angles = [np.mean(c) for c in clusters]

    results = []
    for ang in ray_angles:
        x, y = ox, oy
        step = 2.0
        dx, dy = math.cos(ang), math.sin(ang)
        last_good = (x,y)
        dead_steps = 0
        reached_boundary = False
        for _ in range(2000):
            x2, y2 = x+dx*step, y+dy*step
            if x2 < 3 or x2 > W-4 or y2 < 3 or y2 > H-4:
                reached_boundary = True
                break
            # search a small window around (x2,y2) for nearest skeleton pixel,
            # re-estimate local direction to follow gentle curvature
            win = 6
            xi0,xi1 = int(x2-win), int(x2+win)
            yi0,yi1 = int(y2-win), int(y2+win)
            sub = skel[max(0,yi0):yi1, max(0,xi0):xi1]
            sy, sx = np.nonzero(sub)
            if len(sx)==0:
                dead_steps += 1
                if dead_steps > 4:
                    break
                x, y = x2, y2  # keep coasting straight through small gaps
                continue
            dead_steps = 0
            sx = sx + max(0,xi0); sy = sy + max(0,yi0)
            dists = np.hypot(sx-x2, sy-y2)
            k = np.argmin(dists)
            nx, ny = sx[k], sy[k]
            ndx, ndy = nx-x, ny-y
            norm = math.hypot(ndx,ndy)
            if norm > 0.5:
                dx, dy = ndx/norm, ndy/norm
            x, y = nx, ny
            last_good = (x,y)
        results.append(dict(angle=ang, endpoint=last_good, reached_boundary=reached_boundary))
    return results

A_rays = trace_rays(A_pt, skel, B_pt)
B_rays = trace_rays(B_pt, skel, A_pt)

def summarize(name, rays):
    n_boundary = sum(r['reached_boundary'] for r in rays)
    n_interior_stop = len(rays) - n_boundary
    print(f"[{name}] {len(rays)} rays traced: {n_boundary} reached image boundary, "
          f"{n_interior_stop} stopped at an interior point (truncated)")
    return n_interior_stop

A_trunc = summarize("A", A_rays)
B_trunc = summarize("B", B_rays)

if A_trunc == B_trunc:
    verdict = "AMBIGUOUS"
elif A_trunc < B_trunc:
    verdict = "A"
else:
    verdict = "B"
print(f"[RESULT] fewer truncated rays -> earlier impact judged to be: {verdict}")

with open("solver_result_glass.json","w") as f:
    json.dump(dict(A_truncated=A_trunc, B_truncated=B_trunc, verdict_first_impact=verdict), f, indent=2)
