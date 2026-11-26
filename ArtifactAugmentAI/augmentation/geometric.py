"""Controlled orientation and viewpoint transforms."""
import cv2
import numpy as np
import os
os.environ.setdefault("NO_ALBUMENTATIONS_UPDATE", "1")

try:
    import albumentations as A
except ImportError:  # OpenCV remains a functional fallback.
    A = None


def rotate(image: np.ndarray, degrees: float) -> np.ndarray:
    height, width = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), float(degrees), 1.0)
    return cv2.warpAffine(image, matrix, (width, height), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REFLECT_101)


def affine(image: np.ndarray, scale: float, shear: float) -> np.ndarray:
    """Apply a restrained scale/shear affine view change with reflected borders."""
    height, width = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), 0, float(np.clip(scale, .88, 1.12)))
    matrix[0, 1] += float(np.clip(shear, -.12, .12))
    return cv2.warpAffine(image, matrix, (width, height), flags=cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REFLECT_101)


def flip_horizontal(image: np.ndarray) -> np.ndarray:
    if A is not None:
        try:
            return A.Compose([A.HorizontalFlip(p=1.0)])(image=image)["image"]
        except (TypeError, ValueError, AttributeError):
            pass
    return cv2.flip(image, 1)


def flip_vertical(image: np.ndarray) -> np.ndarray:
    """Mirror an image across its horizontal axis."""
    return cv2.flip(image, 0)


def perspective(image: np.ndarray, strength: float, rng: np.random.Generator) -> np.ndarray:
    """Apply mild corner displacement with reflected borders and fixed dimensions."""
    height, width = image.shape[:2]
    strength = float(np.clip(strength, 0.0, 0.16))
    if strength <= 0:
        return image.copy()
    margin_x = width * strength
    margin_y = height * strength
    source = np.float32([[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]])
    destination = source + np.float32([
        [rng.uniform(-margin_x, margin_x), rng.uniform(-margin_y, margin_y)],
        [rng.uniform(-margin_x, margin_x), rng.uniform(-margin_y, margin_y)],
        [rng.uniform(-margin_x, margin_x), rng.uniform(-margin_y, margin_y)],
        [rng.uniform(-margin_x, margin_x), rng.uniform(-margin_y, margin_y)],
    ])
    matrix = cv2.getPerspectiveTransform(source, destination)
    return cv2.warpPerspective(image, matrix, (width, height), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REFLECT_101)

