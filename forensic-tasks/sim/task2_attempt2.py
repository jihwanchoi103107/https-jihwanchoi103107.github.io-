import numpy as np, json
from PIL import Image
from skimage.morphology import skeletonize
from skimage.measure import label, regionprops
from scipy.ndimage import binary_dilation

rgb = np.array(Image.open("fingerprint_test2.png").convert("RGB"))
img = np.array(Image.open("fingerprint_test2.png").convert("L"))
H, W = img.shape

red_mask = (rgb[...,0].astype(int) - rgb[...,1].astype(int) > 40) & \
           (rgb[...,0].astype(int) - rgb[...,2].astype(int) > 40)
red_mask_dilated = binary_dilation(red_mask, iterations=3)  # cover antialiased edge too

ys, xs = np.where(red_mask)
roi = (xs.min(), ys.min(), xs.max(), ys.max())

binary = (img < 140) & (~red_mask_dilated)   # FIX: exclude the annotation box itself
skel = skeletonize(binary)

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
    return [r.centroid[::-1] for r in regionprops(lbl)]

def in_roi(pt, roi, margin=0):
    x,y = pt
    return roi[0]-margin <= x <= roi[2]+margin and roi[1]-margin <= y <= roi[3]+margin
def near_border(pt, m=6):
    x,y = pt
    return x < m or x > W-m or y < m or y > H-m

end_pts = [p for p in cluster_points(endings_mask) if in_roi(p, roi) and not near_border(p)]
bif_pts = [p for p in cluster_points(bifurc_mask) if in_roi(p, roi) and not near_border(p)]

print(f"[RESULT v2, after excluding annotation box] ridge_endings={len(end_pts)}  bifurcations={len(bif_pts)}")
print("bifurcation points:", [(round(x,1), round(y,1)) for x,y in bif_pts])

with open("solver_result_fingerprint_v2.json","w") as f:
    json.dump(dict(n_ending=len(end_pts), n_bifurcation=len(bif_pts)), f, indent=2)
