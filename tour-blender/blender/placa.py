"""Liga a placa de vídeo no Cycles (OptiX, depois CUDA). Devolve o nome do dispositivo usado; 'CPU' se não houver placa."""
import bpy


def ativar(sc):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for tipo in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = tipo
            (getattr(prefs, "refresh_devices", None) or prefs.get_devices)()
            gpus = [d for d in prefs.devices if d.type == tipo]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == tipo
                sc.cycles.device = "GPU"
                try:
                    sc.cycles.denoiser = "OPENIMAGEDENOISE"
                    sc.cycles.denoising_use_gpu = True
                except Exception:
                    pass
                return f"{tipo}: " + ", ".join(d.name for d in gpus)
        except Exception as e:
            print("[gpu] sem", tipo, e)
    return "CPU"
