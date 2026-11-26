"""Museum photography lighting transforms implemented with OpenCV/NumPy."""
import cv2
import numpy as np


def brightness_contrast(image: np.ndarray, brightness: float = 0.0, contrast: float = 1.0) -> np.ndarray:
    """Apply signed brightness (-1..1) and contrast (0.25..2) to a BGR image."""
    brightness = float(np.clip(brightness, -1.0, 1.0))
    contrast = float(np.clip(contrast, 0.25, 2.0))
    return cv2.convertScaleAbs(image, alpha=contrast, beta=brightness * 255.0)


def gamma_correct(image: np.ndarray, gamma: float = 1.0) -> np.ndarray:
    """Apply gamma correction using an 8-bit lookup table."""
    gamma = float(np.clip(gamma, 0.35, 2.5))
    table = np.array([((i / 255.0) ** (1.0 / gamma)) * 255 for i in range(256)], dtype=np.uint8)
    return cv2.LUT(image, table)


def directional_light(image: np.ndarray, strength: float = 0.12, angle: float = 0.0) -> np.ndarray:
    """Add a broad, soft directional illumination field without synthesizing content."""
    strength = float(np.clip(strength, 0.0, 0.35))
    if strength == 0:
        return image.copy()
    height, width = image.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    radians = np.deg2rad(angle)
    cx = width * (0.5 - 0.28 * np.cos(radians))
    cy = height * (0.5 - 0.28 * np.sin(radians))
    dx = (xx - cx) / max(width * 0.9, 1)
    dy = (yy - cy) / max(height * 0.9, 1)
    falloff = np.exp(-2.2 * (dx * dx + dy * dy))
    field = (1.0 - strength * 0.45) + strength * falloff
    return np.clip(image.astype(np.float32) * field[..., None], 0, 255).astype(np.uint8)

