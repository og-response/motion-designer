"""Cycles on whatever ray tracer this computer has."""
import bpy


def setup(scene, samples):
    scene.render.engine = "CYCLES"; c = scene.cycles; c.samples = samples; c.use_denoising = True; p = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "METAL", "HIP", "ONEAPI", "CUDA"):
        try: p.compute_device_type = kind
        except TypeError: continue
        p.get_devices(); mine = [d for d in p.devices if d.type == kind]
        if mine:
            for d in p.devices: d.use = d.type == kind
            c.device = "GPU"; c.denoising_use_gpu = True; return kind
    c.device = "CPU"; return "CPU"
