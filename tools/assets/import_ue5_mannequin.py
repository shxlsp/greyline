# -*- coding: utf-8 -*-
"""WO-1051：零外网原路径拷贝 UE 5.9 官方免费 Manny 骨架与 Variant_Shooter FP/TP 动画资源。
铁律：严格保留原挂载路径（/Game/Characters/, /Game/Variant_Shooter/, /Game/FirstPerson/），严禁乱改文件夹导致引用断裂！
"""
import os
import shutil

UE_TEMPLATES = r"C:\Program Files\Epic Games\UE_5.9\Templates"
PROJ_CONTENT = r"C:\project\engine\greyline\Content"

COPY_PAIRS = [
    (os.path.join(UE_TEMPLATES, "TemplateResources", "High", "Characters", "Content", "Mannequins"),
     os.path.join(PROJ_CONTENT, "Characters", "Mannequins")),
    (os.path.join(UE_TEMPLATES, "TP_FirstPerson", "Content", "FirstPerson"),
     os.path.join(PROJ_CONTENT, "FirstPerson")),
    (os.path.join(UE_TEMPLATES, "TP_FirstPerson", "Content", "Variant_Shooter"),
     os.path.join(PROJ_CONTENT, "Variant_Shooter")),
]


def copy_if_needed(src, dst):
    if not os.path.isdir(src):
        print(f"[TPL_COPY] MISSING SRC: {src}")
        return 0
    copied = 0
    for root, dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        out_dir = os.path.join(dst, rel) if rel != "." else dst
        os.makedirs(out_dir, exist_ok=True)
        for fn in files:
            s_fp = os.path.join(root, fn)
            d_fp = os.path.join(out_dir, fn)
            if not os.path.exists(d_fp):
                shutil.copy2(s_fp, d_fp)
                copied += 1
    print(f"[TPL_COPY] {src} -> {dst} (copied {copied} files)")
    return copied


def main():
    total = 0
    for src, dst in COPY_PAIRS:
        total += copy_if_needed(src, dst)
    print(f"[TPL_COPY] DONE. Total copied={total}")


if __name__ == "__main__":
    main()
