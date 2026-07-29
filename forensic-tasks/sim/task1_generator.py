import random, math, json
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

random.seed()
PX_PER_MM = 18.0
W, H = 900, 650

def stain_params():
    width_mm = random.uniform(5.0, 9.0)
    angle_deg = random.uniform(20.0, 65.0)
    length_mm = width_mm / math.sin(math.radians(angle_deg))
    return width_mm, length_mm, angle_deg

w1,l1,a1 = stain_params()
w2,l2,a2 = stain_params()

img = Image.new("RGB", (W, H), (238, 233, 224))
draw = ImageDraw.Draw(img)
ruler_y = H - 60
draw.line([(40, ruler_y), (40 + 50*PX_PER_MM, ruler_y)], fill=(20,20,20), width=3)
for mm in range(0, 51):
    x = 40 + mm*PX_PER_MM
    tick_h = 14 if mm % 10 == 0 else 7
    draw.line([(x, ruler_y), (x, ruler_y - tick_h)], fill=(20,20,20), width=1)
draw.text((36, ruler_y+6), "0mm", fill=(20,20,20))

def blob_pts(cx, cy, a, b, rot_deg, n=140, jitter=0.06):
    pts = []
    rot = math.radians(rot_deg)
    for i in range(n):
        t = 2*math.pi*i/n
        rj = 1 + random.uniform(-jitter, jitter)
        x, y = a*math.cos(t)*rj, b*math.sin(t)*rj
        xr = x*math.cos(rot) - y*math.sin(rot)
        yr = x*math.sin(rot) + y*math.cos(rot)
        pts.append((cx+xr, cy+yr))
    return pts

stain_color = (96,15,15)
c1 = (380, 280)
c2 = (460, 300)  # close enough to overlap/fuse with stain 1
rot1, rot2 = random.uniform(0,360), random.uniform(0,360)

for (cx,cy,w,l,rot) in [(c1[0],c1[1],w1,l1,rot1), (c2[0],c2[1],w2,l2,rot2)]:
    a_px = (l/2)*PX_PER_MM
    b_px = (w/2)*PX_PER_MM
    draw.polygon(blob_pts(cx,cy,a_px,b_px,rot), fill=stain_color)

img = img.filter(ImageFilter.GaussianBlur(radius=1.1))
arr = np.array(img).astype(np.int16)
arr += np.random.randint(-6,7,arr.shape)
img = Image.fromarray(np.clip(arr,0,255).astype(np.uint8))
img.save("bloodstain_test3_overlap.png")

gt = dict(stain1=dict(width_mm=w1,length_mm=l1,angle_true_deg=a1),
          stain2=dict(width_mm=w2,length_mm=l2,angle_true_deg=a2),
          px_per_mm=PX_PER_MM)
with open("ground_truth_bloodstain3.json","w") as f:
    json.dump(gt, f, indent=2)
print("generated overlap case")
