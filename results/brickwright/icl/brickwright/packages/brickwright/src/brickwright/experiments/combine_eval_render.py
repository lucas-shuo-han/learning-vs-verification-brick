"""Actual high-resolution white-background renders of frozen exported meshes."""

import argparse
import json
import shutil
from pathlib import Path

from .combine_eval_core import EVAL


def render_build(build):
    import numpy as np
    import pygfx as gfx
    from PIL import Image, ImageDraw, ImageFont
    from rendercanvas.offscreen import RenderCanvas

    from brickwright.tools.software_rendering import angle_to_view_dir, angle_up

    from .combine_archive import digest, dump
    from .combine_runtime import render_lock

    folder = EVAL / "renders" / build["pair_id"] / build["condition"]
    receipt = folder / "render.json"
    if receipt.exists() and json.loads(receipt.read_text()).get("version") == 2:
        return
    folder.mkdir(parents=True, exist_ok=True)
    source = Path(build["record"]) / "out/build.glb"
    assert digest(source.read_bytes()) == build["mesh_sha256"]
    shutil.copyfile(source, folder / "source.glb")
    model = gfx.load_gltf(str(folder / "source.glb")).scene

    def view(filename, azimuth, elevation, size, orthographic=False):
        canvas = RenderCanvas(size=(size, size), pixel_ratio=1)
        renderer = gfx.renderers.WgpuRenderer(canvas, ppaa="fxaa")
        scene = gfx.Scene()
        scene.add(gfx.Background(None, gfx.BackgroundMaterial("white")))
        scene.add(model)
        scene.add(gfx.AmbientLight(intensity=0.8))
        camera = gfx.OrthographicCamera() if orthographic else gfx.PerspectiveCamera(40)
        camera.add(gfx.DirectionalLight(intensity=2.1))
        scene.add(camera)
        camera.show_object(
            model,
            view_dir=angle_to_view_dir(azimuth, elevation),
            up=angle_up(elevation),
            scale=1.12,
        )
        canvas.request_draw(lambda: renderer.render(scene, camera))
        array = np.asarray(canvas.draw())
        rgba = Image.fromarray(array).convert("RGBA")
        white = Image.new("RGBA", rgba.size, "white")
        white.alpha_composite(rgba)
        result = white.convert("RGB")
        result.save(folder / filename, dpi=(300, 300))
        canvas.close()
        return result

    angles = [0, 90, 180, 270, 45, 135, 225, 315]
    with render_lock():
        for i, angle in enumerate(angles):
            view(f"eval_{i:02d}.png", angle, 25, 1024)
        mosaic = Image.new("RGB", (4096, 1024), "white")
        for i in range(4):
            with Image.open(folder / f"eval_{i:02d}.png") as im:
                mosaic.paste(im, (i * 1024, 0))
        mosaic.save(folder / "judge_four_views.png")
    from .combine_evaluate import call, image_block

    def parse_camera(text):
        index = json.loads(text)["front_index"]
        assert isinstance(index, int) and 0 <= index <= 3
        return {"front_index": index}

    camera_choice = call(
        f"{build['pair_id']}-{build['condition']}-presentation-camera",
        [image_block(folder / f"eval_{i:02d}.png") for i in range(4)]
        + [
            {
                "type": "text",
                "text": "These are four cardinal views of the SAME LEGO model, numbered 0,1,2,3 in order. Choose the view that best represents the object's semantic FRONT (face for a character, front opening/facade for a building, forward end for a vehicle). Prefer seeing the main face/action/scene rather than its back. Do not rate quality or compare builds. Description: "
                + build["target_prompt"]
                + '\nReturn JSON only: {"front_index":0|1|2|3}.',
            }
        ],
        parse_camera,
        json_mode=True,
    )
    front = angles[camera_choice["front_index"]]
    dump(folder / "presentation_camera.json", {**camera_choice, "front_azimuth": front})
    with render_lock():
        # Orthographic front/right/top: true three-view projection.
        orthos = [
            view(name + ".png", a, e, 2048, True)
            for name, a, e in [
                ("front", front, 0),
                ("side", (front + 90) % 360, 0),
                ("top", 0, 90),
            ]
        ]
        sheet = Image.new("RGB", (6144, 2112), "white")
        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 34)
        draw = ImageDraw.Draw(sheet)
        for i, (im, label) in enumerate(zip(orthos, ["FRONT", "SIDE", "TOP"])):
            sheet.paste(im, (i * 2048, 64))
            draw.text((i * 2048 + 36, 12), label, font=font, fill="#293c35")
        sheet.save(folder / "three_views.png", dpi=(300, 300))
        view("hero.png", (front - 30) % 360, 20, 3072)
    image_files = sorted(folder.glob("*.png"))
    checks = []
    for path in image_files:
        with Image.open(path) as im:
            for xy in [
                (0, 0),
                (im.width - 1, 0),
                (0, im.height - 1),
                (im.width - 1, im.height - 1),
            ]:
                pixel = im.convert("RGB").getpixel(xy)
                assert isinstance(pixel, tuple) and min(pixel) >= 250, path
            checks.append(
                {
                    "file": path.name,
                    "size": list(im.size),
                    "sha256": digest(path.read_bytes()),
                }
            )
    dump(
        receipt,
        {
            "ok": True,
            "version": 2,
            "source_sha256": build["source_sha256"],
            "mesh_sha256": build["mesh_sha256"],
            "background": "white",
            "rendered_not_upscaled": True,
            "hero_camera": {"azimuth": (front - 30) % 360, "elevation": 20},
            "eval_azimuths": angles,
            "eval_elevation": 25,
            "images": checks,
        },
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("index", type=int)
    args = parser.parse_args()
    manifest = json.loads((EVAL / "manifest.json").read_text(encoding="utf-8"))
    render_build(manifest["builds"][args.index])


if __name__ == "__main__":
    main()
