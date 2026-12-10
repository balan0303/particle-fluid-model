import cv2
import numpy as np


def load_image(path):
    """Read image paths containing Turkish/non-ASCII characters safely."""
    data = np.fromfile(path, dtype=np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Goruntu okunamadi: {path}")
    return image
