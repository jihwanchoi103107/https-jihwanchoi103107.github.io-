import numpy as np, json
from PIL import Image
from skimage.morphology import skeletonize
from skimage.measure import label, regionprops
from scipy.ndimage import binary_dilation

img = np.array(Image.open("fingerprint_test2.png").convert("L"))
H, W = img.shape

# ROI is drawn in red on the RGB version; detect it independently rather than
# hardcoding the known box, to keep this a fair "given the marked region" read.
rgb = np.array(Image.open("fingerprint_test2.png").convert("RGB"))
red_mask = (rgb[...,0] > 150) & (rgb[...,1] < 100) & (rgb[...,2] < 100)
ys, xs = np.where(red_mask)
roi = (xs.min(), ys.min(), xs.max(), ys.max())
print(f"[roi] detected marked region: {roi}")

# binarize ridge lines (dark strokes on light background)
binary = img < 140

skel = skeletonize(binary)

# crossing-number classification: for each skeleton pixel, count 8-neighborhood
# skeleton neighbors. 1 neighbor -> ridge ending, 3(+) neighbors -> bifurcation.
padded = np.pad(skel, 1)
neighbor_count = np.zeros_like(skel, dtype=np.uint8)
offsets = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
for dy,dx in offsets:
    neighbor_count += padded[1+dy:1+dy+H, 1+dx:1+dx+W].astype(np.uint8) * skel

endings_mask = skel & (neighbor_count == 1)
bifurc_mask = skel & (neighbor_count >= 3)

def cluster_points(mask, merge_dist=8):
    dil = binary_dilation(mask, iterations=merge_dist//2)
    lbl = label(dil)
    pts = []
    for r in regionprops(lbl):
        cy, cx = r.centroid
        # keep only if an actual mask pixel exists near centroid region (avoid empty dilation artifacts)
        pts.append((cx, cy))
    return pts

end_pts = cluster_points(endings_mask)
bif_pts = cluster_points(bifurc_mask)

def in_roi(pt, roi, margin=0):
    x,y = pt
    return roi[0]-margin <= x <= roi[2]+margin and roi[1]-margin <= y <= roi[3]+margin

# exclude the border of the image itself, which trivially produces 'endings'
# at the frame edge (all ridge lines terminate at x=0 and x=W)
def near_border(pt, m=6):
    x,y = pt
    return x < m or x > W-m or y < m or y > H-m

end_in_roi = [p for p in end_pts if in_roi(p, roi) and not near_border(p)]
bif_in_roi = [p for p in bif_pts if in_roi(p, roi) and not near_border(p)]

print(f"[raw detections] endings total={len(end_pts)} (incl. image-border artifacts), "
      f"bifurcations total={len(bif_pts)}")
print(f"[RESULT within marked ROI] ridge_endings={len(end_in_roi)}  bifurcations={len(bif_in_roi)}")
print("ending points:", [(round(x,1), round(y,1)) for x,y in end_in_roi])
print("bifurcation points:", [(round(x,1), round(y,1)) for x,y in bif_in_roi])

with open("solver_result_fingerprint.json","w") as f:
    json.dump(dict(n_ending=len(end_in_roi), n_bifurcation=len(bif_in_roi)), f, indent=2)
