"""Run a real attack on the banner art and save what the detector said before and after.

    python tools/attack_hero.py day [changed.png]
    python tools/attack_hero.py night [changed.png]

A COCO-trained Faster R-CNN (torchvision, ResNet-50 FPN v2) reads tools/profile/<scene>-1600.webp. Targeted PGD with
momentum then looks for a change of at most EPS/255 per colour channel that turns each label in WANT into another. The
changed picture is rounded to 8 bits and read again, and only that second reading is saved.

Writes tools/profile/<scene>-labels.json (labels, scores and boxes) and <scene>-noise.webp (the perturbation, amplified
until it can be seen). tools/render_hero.py draws both into the banner. Needs torch, torchvision and a CUDA GPU.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torchvision.models.detection import FasterRCNN_ResNet50_FPN_V2_Weights, fasterrcnn_resnet50_fpn_v2
from torchvision.ops import box_iou

PROFILE = Path(__file__).resolve().parent / "profile"
EPS, STEPS = 2, 80
# What the model says about the untouched art -> what the attack makes it say. The petal really is read as a kite and
# the sleeping cat as a couch.
WANT = {"laptop": "pizza", "person": "cat", "cup": "cake", "kite": "airplane", "couch": "teddy bear"}


def main(scene: str) -> None:
    weights = FasterRCNN_ResNet50_FPN_V2_Weights.DEFAULT
    names = weights.meta["categories"]
    model = fasterrcnn_resnet50_fpn_v2(weights=weights).cuda().eval()
    for p in model.parameters():
        p.requires_grad_(False)

    def read(x: torch.Tensor) -> dict:
        with torch.no_grad():
            return model([x])[0]

    art = np.array(Image.open(PROFILE / f"{scene}-1600.webp").convert("RGB"))
    x = torch.from_numpy(art).permute(2, 0, 1).float().div(255).cuda()
    before: dict[str, tuple] = {}
    out = read(x)
    for box, label, score in zip(out["boxes"], out["labels"], out["scores"]):
        if names[label] in WANT:
            before.setdefault(names[label], (box, float(score)))
    boxes = torch.stack([before[k][0] for k in WANT])
    target = [{"boxes": boxes, "labels": torch.tensor([names.index(v) for v in WANT.values()]).cuda()}]

    model.train()  # training mode returns the losses; batch norm must keep its trained statistics
    for m in model.modules():
        if isinstance(m, torch.nn.BatchNorm2d):
            m.eval()
    torch.manual_seed(0)
    eps = EPS / 255
    delta, momentum = torch.zeros_like(x), torch.zeros_like(x)
    for i in range(STEPS):
        delta.requires_grad_(True)
        with torch.autocast("cuda", dtype=torch.float16):
            loss = model([(x + delta).clamp(0, 1)], target)
            total = loss["loss_classifier"] * 3 + loss["loss_box_reg"] + loss["loss_objectness"] * .3
        grad, = torch.autograd.grad(total * 256, delta)
        grad = grad.nan_to_num(0)
        momentum = .9 * momentum + grad / grad.abs().mean().clamp_min(1e-9)
        step = eps * (.5 * (1 - i / STEPS) + .1)
        delta = ((delta.detach() - step * momentum.sign()).clamp(-eps, eps) + x).clamp(0, 1) - x

    changed = ((x + delta).clamp(0, 1) * 255).round()
    diff = (changed - (x * 255).round())
    assert diff.abs().max() <= EPS
    model.eval()
    out = read(changed / 255)
    rows = []
    for (label, wanted), overlap in zip(WANT.items(), box_iou(boxes, out["boxes"])):
        j = int((overlap * (overlap > .5) * out["scores"]).argmax())  # the most confident box on the same spot
        rows.append({"before": label, "before_score": round(before[label][1], 4), "box": [round(v) for v in before[label][0].tolist()],
                     "after": names[out["labels"][j]], "after_score": round(float(out["scores"][j]), 4)})
        assert rows[-1]["after"] == wanted, rows[-1]
    (PROFILE / f"{scene}-labels.json").write_text(json.dumps(
        {"model": "torchvision fasterrcnn_resnet50_fpn_v2, COCO", "attack": f"targeted PGD, {STEPS} steps", "eps": f"{EPS}/255", "labels": rows}, indent=1) + "\n", encoding="utf-8", newline="\n")
    if len(sys.argv) > 2:  # the changed picture itself, to look at or to test
        Image.fromarray(changed.byte().permute(1, 2, 0).cpu().numpy()).save(sys.argv[2])
    visible = (128 + diff * 124 / EPS).clamp(0, 255).byte().permute(1, 2, 0).cpu().numpy()
    Image.fromarray(visible).resize((400, 225), Image.NEAREST).save(PROFILE / f"{scene}-noise.webp", quality=20, method=6)
    print(scene, *(f"{r['before']} {r['before_score']} -> {r['after']} {r['after_score']}" for r in rows), sep="\n  ")


if __name__ == "__main__":
    main(sys.argv[1])
