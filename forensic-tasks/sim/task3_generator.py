import random, math, json
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

random.seed()
W, H = 700, 700

def seg_intersect(p1, p2, p3, p4):
    # returns intersection point of segment p1-p2 and p3-p4, or None
    x1,y1=p1; x2,y2=p2; x3,y3=p3; x4,y4=p4
    d = (x1-x2)*(y3-y4) - (y1-y2)*(x3-x4)
    if abs(d) < 1e-9:
        return None
    t = ((x1-x3)*(y3-y4) - (y1-y3)*(x3-x4)) / d
    u = ((x1-x3)*(y1-y2) - (y1-y3)*(x1-x2)) / d
    if 0 <= t <= 1 and 0 <= u <= 1:
        return (x1 + t*(x2-x1), y1 + t*(y2-y1))
    return None

def boundary_point(origin, angle, W, H):
    dx, dy = math.cos(angle), math.sin(angle)
    tmax = 1e9
    for (b, d0, dd) in [(0,origin[0],dx),(W,origin[0],dx),(0,origin[1],dy),(H,origin[1],dy)]:
        pass
    # param t such that origin+t*d hits each of the 4 walls, take smallest positive
    ts = []
    if dx != 0:
        ts.append((0-origin[0])/dx)
        ts.append((W-origin[0])/dx)
    if dy != 0:
        ts.append((0-origin[1])/dy)
        ts.append((H-origin[1])/dy)
    ts = [t for t in ts if t > 0]
    t = min(ts)
    return (origin[0]+dx*t, origin[1]+dy*t)

# impact A = FIRST (uninterrupted rays), impact B = SECOND (rays truncate at A's cracks)
A = (random.uniform(150,250), random.uniform(450,550))
B = (random.uniform(430,530), random.uniform(150,280))

n_A, n_B = 7, 7
angles_A = sorted(random.uniform(0,2*math.pi) for _ in range(n_A))

# bias several of B's rays toward A so intersections actually occur
dir_to_A = math.atan2(A[1]-B[1], A[0]-B[0])
angles_B = []
for i in range(n_B):
    if i < 4:
        angles_B.append(dir_to_A + random.uniform(-0.55, 0.55))
    else:
        angles_B.append(random.uniform(0, 2*math.pi))

def jittered_line(p0, p1, n=60, amp=2.0):
    pts = []
    for i in range(n+1):
        t = i/n
        x = p0[0] + (p1[0]-p0[0])*t
        y = p0[1] + (p1[1]-p0[1])*t
        pts.append((x + random.uniform(-amp,amp), y + random.uniform(-amp,amp)))
    return pts

img = Image.new("L", (W,H), 235)
draw = ImageDraw.Draw(img)

# --- draw A's rays: full length to boundary, uninterrupted ---
A_segments = []
for ang in angles_A:
    end = boundary_point(A, ang, W, H)
    A_segments.append((A, end))
    pts = jittered_line(A, end)
    for j in range(len(pts)-1):
        draw.line([pts[j], pts[j+1]], fill=25, width=3)

# --- draw B's rays: truncate at nearest intersection with any A segment ---
B_segments = []
truncated_flags = []
for ang in angles_B:
    full_end = boundary_point(B, ang, W, H)
    best_t = None
    best_pt = None
    for (a0, a1) in A_segments:
        ip = seg_intersect(B, full_end, a0, a1)
        if ip is not None:
            t = math.hypot(ip[0]-B[0], ip[1]-B[1])
            if best_t is None or t < best_t:
                best_t = t
                best_pt = ip
    end = best_pt if best_pt is not None else full_end
    truncated_flags.append(best_pt is not None)
    B_segments.append((B, end))
    pts = jittered_line(B, end)
    for j in range(len(pts)-1):
        draw.line([pts[j], pts[j+1]], fill=25, width=3)

img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
arr = np.array(img).astype(np.int16)
arr += np.random.randint(-5,6,arr.shape)
img = Image.fromarray(np.clip(arr,0,255).astype(np.uint8)).convert("RGB")

draw2 = ImageDraw.Draw(img)
# label points in a bright, non-dark, saturated color so it's trivially distinguishable
# from crack pixels (learned from the fingerprint annotation-contamination bug)
label_color = (30, 140, 255)  # bright blue, high luminance in that channel mix
for pt, name in [(A,"A"), (B,"B")]:
    r=6
    draw2.ellipse([pt[0]-r,pt[1]-r,pt[0]+r,pt[1]+r], outline=label_color, width=3)
    draw2.text((pt[0]+10, pt[1]-8), name, fill=label_color)

img.save("glass_test.png")

gt = dict(A=A, B=B, first_impact="A",
          n_B_rays_truncated=sum(truncated_flags), n_B_rays=n_B)
with open("ground_truth_glass.json","w") as f:
    json.dump(gt, f, indent=2)
print("generated. B rays truncated:", sum(truncated_flags), "/", n_B)
