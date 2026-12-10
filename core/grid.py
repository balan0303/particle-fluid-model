import cv2
from core.particle import ParticleSystem


def image_to_particle_system(image_bgr, max_cells=24):
    """Resize an image while preserving aspect ratio; one output pixel = one cell."""
    if image_bgr is None:
        raise ValueError("Gecerli bir goruntu verilmedi.")
    if max_cells < 2:
        raise ValueError("Grid boyutu en az 2 olmalidir.")

    height, width = image_bgr.shape[:2]
    scale = min(1.0, max_cells / max(height, width))
    new_width = max(1, int(round(width * scale)))
    new_height = max(1, int(round(height * scale)))
    interpolation = cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR
    resized = cv2.resize(image_bgr, (new_width, new_height), interpolation=interpolation)
    rgb_grid = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    return ParticleSystem.from_rgb_grid(rgb_grid), rgb_grid
