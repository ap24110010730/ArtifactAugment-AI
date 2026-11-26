"""Deterministic batch of controlled, reproducible image variations."""
from __future__ import annotations
import numpy as np
from .lighting import brightness_contrast, directional_light, gamma_correct
from .geometric import affine, flip_horizontal, flip_vertical, perspective, rotate
from .validation import inspect_image


def generate_variation(source: np.ndarray, config: dict, seed: int, validate: bool = True) -> tuple[np.ndarray, list[str], dict, dict]:
    rng = np.random.default_rng(seed)
    image = source.copy()
    names: list[str] = []
    params: dict = {}
    probability = float(np.clip(config.get("probability", .85), .1, 1.0))
    if config.get("lighting", True):
        if rng.random() < probability:
            brightness_limit = float(config["brightness"])
            contrast_span = float(config["contrast"])
            brightness = float(rng.uniform(-brightness_limit, brightness_limit))
            contrast = float(rng.uniform(max(0.65, 1.0 - contrast_span), min(1.4, 1.0 + contrast_span)))
            image = brightness_contrast(image, brightness, contrast)
            names += ["brightness", "contrast"]
            params.update(brightness=round(brightness, 3), contrast=round(contrast, 3))
        if rng.random() < probability:
            gamma = float(rng.uniform(float(config["gamma_min"]), float(config["gamma_max"])))
            image = gamma_correct(image, gamma)
            names.append("gamma")
            params["gamma"] = round(gamma, 3)
        light_strength = float(config["illumination"])
        if light_strength > 0 and rng.random() < probability:
            angle = float(rng.uniform(0, 360))
            image = directional_light(image, light_strength, angle)
            names.append("directional_illumination")
            params.update(illumination=round(light_strength, 3), illumination_angle=round(angle, 1))
    if config.get("geometry", True):
        max_rotation = float(config["rotation"])
        angle = float(rng.uniform(-max_rotation, max_rotation)) if max_rotation else 0.0
        if angle and rng.random() < probability:
            image = rotate(image, angle)
            names.append("rotation")
            params["rotation_degrees"] = round(angle, 2)
        if rng.random() < float(config["flip_probability"]) * probability:
            image = flip_horizontal(image)
            names.append("horizontal_flip")
            params["horizontal_flip"] = True
        if rng.random() < float(config.get("vertical_flip_probability", 0.0)) * probability:
            image = flip_vertical(image)
            names.append("vertical_flip")
            params["vertical_flip"] = True
        perspective_strength = float(config["perspective"])
        if perspective_strength and rng.random() < probability:
            image = perspective(image, float(rng.uniform(perspective_strength * 0.45, perspective_strength)), rng)
            names.append("perspective")
            params["perspective_strength"] = round(perspective_strength, 3)
        affine_strength = float(config.get("affine", .04))
        if affine_strength and rng.random() < probability:
            scale = float(rng.uniform(1.0 - affine_strength, 1.0 + affine_strength))
            shear = float(rng.uniform(-affine_strength, affine_strength))
            image = affine(image, scale, shear)
            names.append("affine")
            params.update(affine_scale=round(scale, 3), affine_shear=round(shear, 4))
    if not names:
        # A sampled pipeline must always create a reviewable output, even if every
        # probabilistic operation was skipped for this seed.
        if config.get("lighting", True):
            gamma = float(config.get("gamma_min", .8))
            if abs(gamma - 1.0) < .02:
                gamma = 1.08
            image = gamma_correct(image, gamma)
            names.append("gamma")
            params["gamma"] = round(gamma, 3)
        else:
            image = flip_horizontal(image)
            names.append("horizontal_flip")
            params["horizontal_flip"] = True
    report = inspect_image(image, source) if validate else {}
    if validate and not report["valid"]:
        raise ValueError("Generated image failed integrity validation: " + "; ".join(report["issues"]))
    return image, names, params, report

