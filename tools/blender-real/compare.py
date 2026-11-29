"""Place a guardian's reference and Blender concept camera side by side."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from specs import ROOT, STORY


def compare(asset, reference=None):
    directory = ROOT / "art-work" / "real" / asset
    reference = reference or ROOT / "art-work" / "concepts" / f"{asset}.png"
    with Image.open(reference) as source:
        concept = source.convert("RGB")
    with Image.open(directory / f"{asset}-blender-concept.png") as source:
        render = source.convert("RGB")

    width, height = 700, 680
    result = Image.new("RGB", (2*width+36, height+58), "#202326")
    draw = ImageDraw.Draw(result)
    font = ImageFont.load_default(size=18)
    for i, (label, photo) in enumerate((("CONCEPT", concept), ("BLENDER", render))):
        left = 12+i*(width+12)
        draw.text((left,12), f"{asset.upper()}   {label}", font=font, fill="#e4e3dd")
        fitted = ImageOps.contain(photo, (width,height), Image.Resampling.LANCZOS)
        result.paste(fitted, (left+(width-fitted.width)//2, 40+(height-fitted.height)//2))
    path = directory / "comparison.png"
    result.save(path, optimize=True)
    print(path)


def compare_faces(reference, render_dir, output):
    with Image.open(reference) as source:
        concept = source.crop((320, 0, 666, 359)).convert("RGB")
    width, height = 455, 466
    for view, label in (("front", "Front"), ("three-quarter", "Three-quarter")):
        with Image.open(render_dir / f"hero-blender-head-{view}.png") as source:
            render = source.convert("RGB")
        canvas = Image.new("RGB", (2*width+36, height+54), "#28282b")
        draw = ImageDraw.Draw(canvas)
        font = ImageFont.load_default(size=18)
        for i, (caption, photo) in enumerate((("Concept", concept), (label, render))):
            x = 12+i*(width+12)
            draw.text((x, 10), caption, font=font, fill="#eeeae5")
            fitted = ImageOps.contain(photo, (width,height), Image.Resampling.LANCZOS)
            canvas.paste(fitted, (x+(width-fitted.width)//2, 38+(height-fitted.height)//2))
        canvas.save(output/f"hero-face-{view}-comparison.png", optimize=True)


def compare_hero(round_number, references, render_dir, prefix):
    directory = ROOT / "art-work" / "real"
    directory.mkdir(parents=True, exist_ok=True)
    compare_faces(references/"A-hero.png", render_dir, directory)
    with Image.open(references/"A-hero.png") as raw:
        width,height=raw.size
        concept=raw.crop((round(.02*width),0,round(.98*width),height))
    with Image.open(render_dir/"hero-blender-concept.png") as raw:
        render=Image.new("RGB",raw.size,"#a9a6ab")
        render.paste(raw,mask=raw.getchannel("A") if raw.mode=="RGBA" else None)
    width,height=520,780
    canvas=Image.new("RGB",(width*2+36,height+60),"#202326")
    draw=ImageDraw.Draw(canvas)
    font=ImageFont.load_default(size=17)
    for i,(label, photo) in enumerate((("CONCEPT",concept),("BLENDER",render))):
        x=12+i*(width+12)
        draw.text((x,12),f"HERO  /  {label}  /  PASS {round_number}",font=font,fill="#e4e3dd")
        image=ImageOps.contain(photo.convert("RGB"),(width,height),Image.Resampling.LANCZOS)
        canvas.paste(image,(x+(width-image.width)//2,42+(height-image.height)//2))
    canvas.save(directory/f"compare-hero-{prefix}r{round_number:02d}.png",optimize=True)


if __name__ == "__main__":
    import sys

    if len(sys.argv)>1 and sys.argv[1].isdigit():
        # Keep the established hero comparison command.
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("round",type=int)
        parser.add_argument("references",type=Path)
        parser.add_argument("renders",type=Path)
        parser.add_argument("--asset",choices=("hero",))
        parser.add_argument("--prefix",default="")
        args=parser.parse_args()
        compare_hero(args.round,args.references,args.renders,args.prefix)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("id", choices=STORY)
        parser.add_argument("--reference", type=Path)
        args = parser.parse_args()
        compare(args.id, args.reference)
