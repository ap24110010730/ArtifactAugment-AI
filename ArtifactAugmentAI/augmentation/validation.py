"""Objective image integrity and quality indicators; not archaeological review."""
import hashlib
import cv2
import numpy as np


def inspect_image(image: np.ndarray, source: np.ndarray | None = None) -> dict:
    if image is None or not isinstance(image, np.ndarray) or image.size == 0:
        return {"valid": False, "issues": ["Image could not be decoded."], "metrics": {}}
    height, width = image.shape[:2]
    if image.ndim != 3 or image.shape[2] != 3:
        return {"valid": False, "issues": ["Expected a three-channel color image."], "metrics": {}}
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    mean_luma = float(np.mean(gray))
    clipping = float(np.mean((gray <= 3) | (gray >= 252)) * 100)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    edge_density = float(np.mean(cv2.Canny(gray, 80, 160) > 0) * 100)
    source_edge_density = None
    edge_ratio = None
    if source is not None and source.size:
        source_gray = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY)
        source_edge_density = float(np.mean(cv2.Canny(source_gray, 80, 160) > 0) * 100)
        edge_ratio = float(edge_density / max(source_edge_density, 0.05))
    issues = []
    if min(width, height) < 32:
        issues.append("Image is smaller than 32 pixels on one side.")
    if clipping > 35:
        issues.append("Large clipped black or white areas detected.")
    if mean_luma < 24:
        issues.append("Image may be underexposed.")
    if mean_luma > 232:
        issues.append("Image may be overexposed.")
    if sharpness < 8:
        issues.append("Image appears very soft by the Laplacian indicator.")
    if edge_ratio is not None and (edge_ratio < 0.30 or edge_ratio > 3.2):
        issues.append("Edge density changed substantially; review for crop or detail loss.")
    return {
        "valid": width >= 32 and height >= 32,
        "issues": issues,
        "metrics": {
            "width": width, "height": height, "mean_luminance": round(mean_luma, 2),
            "clipped_pixels_percent": round(clipping, 3), "sharpness_laplacian_variance": round(sharpness, 2),
            "edge_density_percent": round(edge_density, 3), "source_edge_density_percent": round(source_edge_density, 3) if source_edge_density is not None else None,
            "edge_density_ratio": round(edge_ratio, 3) if edge_ratio is not None else None,
            "human_visual_review_required": True,
        },
    }


def image_digest(image: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(image).tobytes()).hexdigest()

