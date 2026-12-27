"""Prepare the banner's picture for tools/bricks/hero.js: python tools/bricks/prep_hero.py

From the day and night versions of the same drawing (tools/profile) it writes to tools/bricks/data
  depth.png    how far forward each brick stands, (value / 50 - 1.5) units
  parts.png    what each brick belongs to (10 is Yuki, 11 the laptop, 9 the sleeping cat, 15 the branches ...)
  *-back.webp  the picture with everything in front painted out, seen when the camera moves
  *-eye*.webp  both eyes half and fully closed
Only needed again if the drawing changes. Needs torch, torchvision, OpenCV and Pillow.
"""
import cv2
import numpy as np
import torch
import torchvision
from PIL import Image

OUT = "tools/bricks/data/"
day, night = (np.array(Image.open(f"tools/profile/{s}-1600.webp").convert("RGB")) for s in ("day", "night"))
art = {"day": day, "night": night}

# ---------------------------------------------------------------- closing the eyes

def smooth(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# Both eyes, in art pixels: the upper edge of the upper lashes, their lower edge, and the lower lid.
EYES = [
    ([(876, 329), (879, 317), (883, 309), (888, 305), (896, 302), (904, 300), (912, 300), (920, 301), (928, 304), (934, 308), (938, 311)],
     [(876, 331), (881, 331), (886, 328), (890, 320), (896, 312), (903, 308), (910, 306), (917, 306), (924, 307), (931, 309), (938, 312)],
     [(876, 331), (883, 332), (890, 335), (897, 338), (905, 338.5), (913, 336), (920, 333), (928, 329), (934, 326), (938, 324)]),
    ([(989, 288), (992, 281), (996, 272), (1000, 266), (1006, 263), (1012, 260), (1020, 258), (1028, 257), (1036, 258), (1043, 261), (1049, 266), (1052, 269)],
     [(989, 290), (992, 288), (997, 280), (1001, 274), (1006, 271), (1012, 269), (1020, 267), (1028, 268), (1035, 269), (1041, 271), (1047, 275), (1052, 273)],
     [(989, 290), (993, 293), (998, 296), (1004, 297.5), (1010, 297.5), (1018, 296), (1026, 294.5), (1034, 292.5), (1041, 289), (1047, 283), (1052, 275)]),
]


def blink(art: np.ndarray, eye: tuple, b: float) -> tuple[np.ndarray, tuple[int, int]]:
    """The eye `b` of the way closed (1 = shut): the lashes slide down onto the lower lid and skin follows them."""
    S = 4
    x0, x1 = int(eye[0][0][0]) - 4, int(eye[0][-1][0]) + 5
    y0, y1 = int(min(p[1] for p in eye[0])) - 10, int(max(p[1] for p in eye[2])) + 10
    src = cv2.resize(art[y0:y1, x0:x1], None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    h, w = src.shape[:2]
    cols = np.arange(w) / S + x0
    up, low, lid = ((np.interp(cols, *zip(*curve)) - y0) * S for curve in eye)
    soft = np.ones(S * 7) / (S * 7)
    up, low, lid = (np.convolve(np.pad(c, len(soft) // 2, mode="edge"), soft, "same")[len(soft) // 2:len(soft) // 2 + w] for c in (up, low, lid))
    edge = smooth(np.minimum(cols - eye[0][0][0], eye[0][-1][0] - cols) / 7)     # 0 at the corners, which stay put
    thick = np.minimum(low - up, (2.6 + 3.6 * edge) * S)
    new_low = low + b * (lid - low)
    new_up = up + b * (lid - thick - up)
    ys = np.arange(h)[:, None].repeat(w, 1).astype(np.float32)
    # lashes: the old band mapped onto the new one
    t = (ys - new_up) / np.maximum(new_low - new_up, .5)
    lash = cv2.remap(src, np.arange(w)[None].repeat(h, 0).astype(np.float32), (up + t * (low - up)).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # eyelid: from the skin above the lashes to the skin under the eye, both smoothed along the eye
    def skin(rows: np.ndarray) -> np.ndarray:
        got = np.stack([src[np.clip(rows + d * S, 0, h - 1).astype(int), np.arange(w)] for d in (-1, 0, 1)]).mean(0)
        pad = S * 12
        wide = np.pad(got, ((pad, pad), (0, 0)), mode="edge")
        med = np.stack([np.percentile(wide[i:i + 2 * pad + 1], 72, axis=0) for i in range(w)])
        return cv2.GaussianBlur(med[None], (0, 0), S * 4)[0]
    top, bottom = skin(up - 6 * S), skin(lid + 5 * S)
    v = np.clip((ys - up) / np.maximum(lid - up, 1), 0, 1)[..., None]
    fill = top * (1 - v) + bottom * v
    fill = fill * (1 - .05 * smooth((ys - new_up + 7 * S) / (7 * S)))[..., None]
    a_lash = np.clip((ys - new_up) / S + .5, 0, 1) * np.clip((new_low - ys) / S + .5, 0, 1)
    a_lid = smooth((ys - up + (1.5 + 4 * edge) * S) / (2.5 * S)) * np.clip((new_up - ys) / S + 1, 0, 1)
    out = src * (1 - a_lid[..., None]) + fill * a_lid[..., None]
    out = out * (1 - a_lash[..., None]) + lash * a_lash[..., None]
    alpha = np.clip(a_lid + a_lash, 0, 1)
    alpha = cv2.GaussianBlur(cv2.dilate(alpha.astype(np.float32), np.ones((S * 2, S * 2))), (0, 0), S * .7)
    rgba = np.dstack([out, alpha * 255])
    return cv2.resize(rgba, ((x1 - x0), (y1 - y0)), interpolation=cv2.INTER_AREA), (x0, y0)


# ---------------------------------------------------------------- objects: Mask R-CNN finds them, GrabCut traces them

weights = torchvision.models.detection.MaskRCNN_ResNet50_FPN_Weights.COCO_V1
net, M = torchvision.models.detection.maskrcnn_resnet50_fpn(weights=weights).eval(), {}
for im in (day, night):
    with torch.no_grad():
        found = net([torch.tensor(im).permute(2, 0, 1).float() / 255])[0]
    for label, score, mask in zip(found["labels"], found["scores"], found["masks"]):
        if score >= .4:
            name = weights.meta["categories"][label]
            M[name] = np.maximum(M.get(name, 0), mask[0].numpy())


def poly(*pts):
    m=np.zeros((900,1600),np.uint8); cv2.fillPoly(m,[np.array(pts,np.int32)],1); return m.astype(bool)
def cut(prob,sure=.9,grow=26,box=None,add=None,never=None,it=5):
    """GrabCut on both arts, seeded with the network's rough mask."""
    p=prob>.5
    k=np.ones((grow,grow),np.uint8)
    pf=cv2.dilate(p.astype(np.uint8),k)>0
    core=cv2.erode(p.astype(np.uint8),k)>0
    acc=np.zeros((900,1600),np.float32)
    for im in(day,night):
        g=np.full((900,1600),cv2.GC_BGD,np.uint8); g[pf]=cv2.GC_PR_BGD; g[p]=cv2.GC_PR_FGD; g[core]=cv2.GC_FGD
        if add is not None: g[add&~core]=cv2.GC_PR_FGD
        if never is not None: g[never]=cv2.GC_BGD
        cv2.grabCut(im,g,None,np.zeros((1,65)),np.zeros((1,65)),it,cv2.GC_INIT_WITH_MASK)
        acc+=((g==1)|(g==3))
    m=(cv2.medianBlur((acc>=1).astype(np.uint8),7)>0)
    n,l,s,_=cv2.connectedComponentsWithStats(m.astype(np.uint8)); 
    keep=np.isin(l,[i for i in range(1,n) if s[i,4]>.03*s[1:,4].max()]); return keep
lap=poly((297,518),(306,511),(662,507),(676,512),(757,829),(384,803),(376,796))|poly((735,768),(850,764),(955,788),(955,800),(757,831))
ears=poly((724,102),(862,122),(850,190),(800,226))|poly((966,100),(1052,20),(1078,60),(1080,150))
R={}
R['person']=cut(M['person'],add=ears|poly((760,150),(1120,110),(1225,350),(1200,410),(690,440),(700,330)),never=lap|poly((1290,400),(1600,400),(1600,900),(1290,900)))
R['laptop']=lap&~poly((742,770),(742,730),(800,690),(870,700),(868,772),(800,778))
R['cat']=cut(M['cat'],grow=18)
R['cup']=cut(np.maximum(M['cup'],0),grow=10)|poly((1211,768),(1348,768),(1346,786),(1280,794),(1215,786))
R['plant']=cut(M['potted plant'],grow=14)&poly((1345,530),(1600,530),(1600,815),(1345,815))
R['notebook']=poly((990,838),(1090,776),(1200,785),(1300,780),(1530,820),(1525,830),(1412,893),(1390,893),(992,848))
R['chair']=cut(M['chair'],grow=12)

# ---------------------------------------------------------------- depth

hh,ww=900,1600; ys,xs=np.mgrid[0:hh,0:ww].astype(np.float32)
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def puff(m,scale,height):
    """Round a flat shape: the further from its edge, the closer to us."""
    d=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); t=np.clip(d/scale,0,1); return height*np.sqrt(1-(1-t)**2)
z=np.full((hh,ww),-1.1,np.float32); part=np.zeros((hh,ww),np.uint8)
n=art['night'].astype(np.float32); d=art['day'].astype(np.float32)
def put(m,depth,pid):
    z[m]=np.broadcast_to(depth,z.shape)[m]; part[m]=pid
# sky 0, clouds, hills, city, trees
cloud=(n.max(2)>62)&(ys<300)&(xs<760); cloud=cv2.GaussianBlur(cloud.astype(np.float32),(0,0),9); z+=cloud*.35
put((ys>345)&(xs<1330),-.95,1); put((ys>392)&(xs<1330),-.8+.35*sm(392,500,ys),1)
tower=np.zeros((hh,ww),np.uint8); cv2.fillPoly(tower,[np.array([(499,205),(503,205),(507,262),(518,300),(521,428),(478,428),(483,300),(494,262)])],1); put(tower>0,-.15,2)
put((ys>455+25*np.sin(xs/60))&(xs<700)&(ys<770),-.2,3); put((ys>600)&(xs<400)&(ys<770),.05,3)
shelf=xs>1326; put(shelf,-.35+.0*xs,4); put(shelf&(xs<1448),-.1,4)
for y in(238,415): put(shelf&(xs>1440)&(abs(ys-y-6)<14),.05,4)
green=(d[...,1]>d[...,2]+22)&(d[...,1]>95)&(xs>1290)&(ys<480); green=cv2.morphologyEx(green.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((7,7)))>0; put(green,.25,5)
desk=ys>766; put(desk,.55+2.1*np.clip((ys-766)/134,0,1)**.9,6)
put(R['chair'],.15,7)
books=(xs>1296)&(ys>585)&(ys<790)&(xs<1600); put(books,.62,8)
put(R['cat'],.62+puff(R['cat'],62,.62),9)
P=R['person']; body=.75+puff(P,120,.75)
head=np.clip(1-((xs-960)/262)**2-((ys-268)/235)**2,0,1); body+=np.sqrt(head)*.55
ear=np.zeros((hh,ww),np.uint8); cv2.fillPoly(ear,[np.array(p,np.int32) for p in([(724,102),(862,122),(800,226)],[(966,100),(1052,20),(1080,150)])],1); body-=(cv2.GaussianBlur(ear.astype(np.float32),(0,0),6))*.35
arm=np.zeros((hh,ww),np.uint8); cv2.fillPoly(arm,[np.array([(865,360),(905,395),(990,410),(985,520),(950,600),(935,690),(770,740),(700,640),(700,560),(870,470)],np.int32)],1); cv2.fillPoly(arm,[np.array([(738,700),(900,690),(1230,600),(1270,640),(1215,775),(935,792),(740,775)],np.int32)],1)
body+=cv2.GaussianBlur(arm.astype(np.float32),(0,0),14)*.45; put(P,body,10)
put(R['laptop'],1.75+.35*np.clip((ys-505)/300,0,1),11); base=R['laptop']&(ys>760)&(xs>735); put(base,2.0,11)
nb=R['notebook']; put(nb,1.55+1.25*np.clip((ys-775)/120,0,1),12)
C=R['cup']; put(C,1.75+puff(C,60,.45),13); pl=R['plant']; put(pl,1.6+puff(pl,50,.4),14)
# branches in front of everything: pink or green, bright at night, above a line from the hair to the shelf
bright=(n.max(2)>105)&~P; zone=np.zeros((hh,ww),np.uint8); cv2.fillPoly(zone,[np.array([(784,0),(1600,0),(1600,100),(1455,92),(1330,185),(1318,232),(1262,247),(1200,240),(1090,190),(1088,100),(1112,20),(1000,0),(905,48),(870,30),(845,68),(786,62)],np.int32)],1)
bl=cv2.morphologyEx((bright&(zone>0)).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((11,11)))>0; bl=cv2.morphologyEx(bl.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)))>0; put(bl,1.35+puff(bl,30,.35),15)
S8=8; gh,gw=112,200
zc=np.zeros((gh,gw)); pc=np.zeros((gh,gw),np.uint8)
for r in range(gh):
    for c in range(gw):
        b=part[r*8:r*8+8,c*8:c*8+8]; v,k=np.unique(b,return_counts=True); p=v[k.argmax()]; pc[r,c]=p; zc[r,c]=np.median(z[r*8:r*8+8,c*8:c*8+8][b==p])
Image.fromarray(np.clip((zc+1.5)*50,0,255).round().astype(np.uint8)).save(OUT+'depth.png'); Image.fromarray(pc).save(OUT+'parts.png')
# what is behind the things in front, for when the camera moves
front=(part>=7)&(part!=8)
for s in art:
    k=cv2.dilate(front.astype(np.uint8),np.ones((9,9))); sm_=cv2.resize(art[s],(400,225),interpolation=cv2.INTER_AREA); km=cv2.resize(k,(400,225),interpolation=cv2.INTER_NEAREST)
    f=cv2.inpaint(sm_,km,6,cv2.INPAINT_TELEA); Image.fromarray(f).save(f'{OUT}{s}-back.webp',quality=82)
    for i,b in enumerate((.55,1.)):
        for j,e in enumerate(EYES):
            p,(x,y)=blink(art[s],e,b); Image.fromarray(np.clip(p,0,255).astype(np.uint8)).save(f'{OUT}{s}-eye{j}-{i}.webp',lossless=True)
