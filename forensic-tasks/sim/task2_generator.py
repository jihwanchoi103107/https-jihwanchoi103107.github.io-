import random, math, json
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

random.seed()

W, H = 500, 380
n_ridges = 22
spacing = H / (n_ridges + 1)

undulation_amp = random.uniform(8, 14)
undulation_freq = random.uniform(1.2, 1.8)
phase = random.uniform(0, 2*math.pi)

def base_y(x, ridge_idx):
    y0 = spacing * (ridge_idx + 1)
    return y0 + undulation_amp * math.sin(undulation_freq*2*math.pi*x/W + phase) \
              + 4*math.sin(3.7*2*math.pi*x/W + ridge_idx)

roi = (150, 90, 350, 260)

# --- rejection-sample 7 well-separated minutiae events that actually land inside the ROI ---
minutiae_gt = []
attempts = 0
while len(minutiae_gt) < 7 and attempts < 5000:
    attempts += 1
    ridge_idx = random.randint(2, n_ridges-3)
    x_pos = random.uniform(roi[0]+20, roi[2]-20)
    y_pos = base_y(x_pos, ridge_idx)
    if not (roi[1]+15 <= y_pos <= roi[3]-15):
        continue
    # enforce separation from existing events (in pixel space) so features don't merge
    too_close = any(math.hypot(x_pos-m['x'], y_pos-m['y']) < 35 for m in minutiae_gt)
    if too_close:
        continue
    typ = 'ending' if len(minutiae_gt) % 2 == 0 else 'bifurcation'
    minutiae_gt.append({'ridge': ridge_idx, 'x': x_pos, 'y': y_pos, 'type': typ})

n_ending = sum(1 for m in minutiae_gt if m['type']=='ending')
n_bifurc = sum(1 for m in minutiae_gt if m['type']=='bifurcation')
print(f"placed {len(minutiae_gt)} minutiae ({n_ending} ending, {n_bifurc} bifurcation) after {attempts} attempts")

events_by_ridge = {}
for m in minutiae_gt:
    events_by_ridge.setdefault(m['ridge'], []).append(m)

img = Image.new("L", (W, H), 235)
draw = ImageDraw.Draw(img)
LINE_W = 3

for ridge_idx in range(n_ridges):
    evs = sorted(events_by_ridge.get(ridge_idx, []), key=lambda m: m['x'])
    ending_xs = [e['x'] for e in evs if e['type']=='ending']
    bifurc_xs = [e['x'] for e in evs if e['type']=='bifurcation']
    cut_after = min(ending_xs) if ending_xs else None

    xs = np.linspace(0, W, 500)
    pts = [(x, base_y(x, ridge_idx)) for x in xs]
    for j in range(len(pts)-1):
        if cut_after is not None and pts[j][0] > cut_after:
            break
        draw.line([pts[j], pts[j+1]], fill=20, width=LINE_W)

    for bx in bifurc_xs:
        by = base_y(bx, ridge_idx)
        # local tangent direction of the ridge at bx, for a natural-looking branch angle
        dydx = (base_y(bx+2, ridge_idx) - base_y(bx-2, ridge_idx)) / 4
        tangent = math.atan(dydx)
        branch_len = random.uniform(28, 38)
        side = random.choice([-1, 1])
        branch_angle = tangent + side*math.radians(22)
        ex = bx + branch_len*math.cos(branch_angle)
        ey = by + branch_len*math.sin(branch_angle)
        draw.line([(bx,by), (ex,ey)], fill=20, width=LINE_W)

img = img.filter(ImageFilter.GaussianBlur(radius=0.6))
arr = np.array(img).astype(np.int16)
arr += np.random.randint(-5, 6, arr.shape)
img = Image.fromarray(np.clip(arr,0,255).astype(np.uint8))

img_rgb = img.convert("RGB")
draw2 = ImageDraw.Draw(img_rgb)
draw2.rectangle(roi, outline=(200,30,30), width=2)
img_rgb.save("fingerprint_test2.png")

gt = dict(n_ending=n_ending, n_bifurcation=n_bifurc, roi=roi, minutiae=minutiae_gt)
with open("ground_truth_fingerprint2.json","w") as f:
    json.dump(gt, f, indent=2)
