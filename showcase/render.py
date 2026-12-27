"""Render the authored assembly in Blender using its installed camera."""
from pathlib import Path
import bpy

dest = Path(__file__).resolve().parent
scene = bpy.context.scene
if not scene.camera:
    raise ValueError("The installed view needs a camera")
scene.render.resolution_percentage = 100
w,h = scene.render.resolution_x,scene.render.resolution_y
scene.render.resolution_x = 1600
scene.render.resolution_y = round(h*1600/w)
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 95
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.render.filepath = str(dest/"in-use.jpg")
scene.render.use_file_extension = True
if scene.render.engine == "CYCLES":
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        if any(d.type == "OPTIX" for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == "OPTIX"
            scene.cycles.device = "GPU"
    except (ValueError, TypeError, RuntimeError):
        pass
bpy.ops.render.render(write_still=True)
