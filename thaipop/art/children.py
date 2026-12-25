"""Cuts the two children out of the photo as separate paper figures with a white border.

Their pixels are copied through unchanged; nothing about the faces, bodies or clothes is edited.
Usage: children.py WORKDIR ASSETDIR      (WORKDIR: photo.png mask.png)
"""
import sys
import cv2
import numpy as np
from PIL import Image

W, OUT = sys.argv[1].rstrip("/") + "/", sys.argv[2].rstrip("/") + "/"
# Where the two touch, traced on the photo.
BOY = [(0, 0), (560, 0), (560, 440), (566, 500), (586, 526), (599, 560), (610, 577), (607, 602), (600, 621), (583, 627), (560, 632), (530, 646),
       (500, 654), (507, 682), (508, 697), (513, 720), (520, 750), (523, 779), (532, 800), (524, 826), (534, 853), (547, 875), (567, 905),
       (569, 921), (560, 934), (548, 962), (537, 985), (534, 1006), (536, 1045), (534, 1100), (545, 1200), (548, 1535), (0, 1535)]
GIRL = [(1158, 0), (606, 0), (606, 577), (607, 605), (598, 627), (580, 627), (560, 635), (545, 650), (534, 668), (521, 690), (512, 706), (511, 726), (517, 760),
        (521, 779), (533, 796), (548, 805), (570, 810), (577, 815), (580, 832), (594, 844), (600, 848), (588, 853), (570, 870), (560, 890),
        (569, 905), (568, 924), (553, 955), (541, 984), (537, 996), (543, 1018), (550, 1045), (550, 1535), (1158, 1535)]
FEET = {"boy": (395, 1508), "girl": (706, 1470)}
BORDER = 11


def main():
    im = cv2.imread(W + "photo.png")
    mask = cv2.imread(W + "mask.png", 0).astype("f4") / 255
    lines = []
    for name, poly in (("boy", BOY), ("girl", GIRL)):
        area = np.zeros(mask.shape, "u1")
        cv2.fillPoly(area, [np.array(poly)], 255, cv2.LINE_AA)
        a = mask * cv2.GaussianBlur(area, (0, 0), .8).astype("f4") / 255
        n, lab, st, _ = cv2.connectedComponentsWithStats((a > .5).astype("u1"))
        body = lab == 1 + st[1:, 4].argmax()
        a *= cv2.dilate(body.astype("u1"), np.ones((3, 3)))
        a = np.clip((cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3))), (0, 0), .8) - .2) / .7, 0, 1)
        d = cv2.distanceTransform((a < .5).astype("u1"), cv2.DIST_L2, 5)
        card = cv2.GaussianBlur((d < BORDER).astype("f4"), (0, 0), 2.2)
        card = np.clip((card - .35) / .3, 0, 1)
        rgb = im[..., ::-1] * a[..., None] + np.array([255, 253, 248]) * (1 - a[..., None])
        ys, xs = np.where(card > .02)
        x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, max(0, ys.min() - 2), min(im.shape[0], ys.max() + 3)
        out = np.dstack([rgb, card * 255])[y0:y1, x0:x1].round().astype("u1")
        Image.fromarray(out).save(OUT + name + ".webp", quality=95, method=6, exact=True)
        fx, fy = FEET[name]
        lines.append(f"{name} {x1 - x0} {y1 - y0} {(fx - x0) / (x1 - x0):.4f} {(fy - y0) / (y1 - y0):.4f}")
    open(OUT + "children.txt", "w").write("\n".join(lines) + "\n")
    print(lines)


if __name__ == "__main__":
    main()
