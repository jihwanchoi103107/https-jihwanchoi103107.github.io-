import numpy as np, math
from PIL import Image
from skimage.measure import label, regionprops

img = np.array(Image.open("bloodstain_test3_overlap.png").convert("RGB")).astype(np.int16)
H, W, _ = img.shape

# --- 1. Calibrate px/mm from ruler tick marks ---
# Ruler ticks are near-black, in a horizontal band near the bottom.
# Search a band and find columns containing dark pixels, restricted to the
# ruler's vertical extent (short vertical strokes just above the ruler baseline).
gray = img.sum(axis=2)
dark_mask = gray < 150  # near-black
# restrict to bottom quarter of image where ruler lives
band = dark_mask[int(H*0.85):int(H*0.95), :]
col_has_tick = band.any(axis=0)
tick_cols = np.where(col_has_tick)[0]

# cluster consecutive columns into single tick positions
ticks = []
if len(tick_cols):
    cur = [tick_cols[0]]
    for c in tick_cols[1:]:
        if c - cur[-1] <= 2:
            cur.append(c)
        else:
            ticks.append(np.mean(cur))
            cur = [c]
    ticks.append(np.mean(cur))

ticks = np.array(sorted(ticks))
spacings = np.diff(ticks)
# minor ticks should be the modal (most common) spacing ~ 1mm in px
median_spacing = np.median(spacings)
px_per_mm_est = median_spacing  # since minor ticks are spaced 1mm apart

print(f"[calibration] detected {len(ticks)} tick marks, median spacing = {median_spacing:.3f} px -> {px_per_mm_est:.3f} px/mm")

# --- 2. Segment the stain (reddish, not the gray/black ruler+text) ---
R, G, B = img[...,0], img[...,1], img[...,2]
reddish = (R.astype(int) - G.astype(int) > 20) & (R.astype(int) - B.astype(int) > 20) & (R < 200)
lbl = label(reddish)
regions = regionprops(lbl)
regions.sort(key=lambda r: r.area, reverse=True)

main = regions[0]
print(f"[segmentation] found {len(regions)} reddish components; main stain area={main.area}px, "
      f"{len(regions)-1} smaller (satellite) components excluded")

major_px = main.major_axis_length
minor_px = main.minor_axis_length

width_mm_est = minor_px / px_per_mm_est
length_mm_est = major_px / px_per_mm_est

ratio = width_mm_est / length_mm_est
angle_est_deg = math.degrees(math.asin(min(ratio, 1.0)))

print(f"[measurement] major_axis={major_px:.2f}px minor_axis={minor_px:.2f}px")
print(f"[measurement] width_est={width_mm_est:.2f}mm length_est={length_mm_est:.2f}mm")
print(f"[RESULT] estimated angle of impact = {angle_est_deg:.2f} deg")

import json
with open("solver_result3.json","w") as f:
    json.dump(dict(width_mm_est=width_mm_est, length_mm_est=length_mm_est,
                    angle_est_deg=angle_est_deg, px_per_mm_est=px_per_mm_est), f, indent=2)
