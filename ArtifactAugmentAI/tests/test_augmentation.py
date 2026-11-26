import numpy as np

from augmentation.geometric import affine, flip_horizontal, flip_vertical, perspective, rotate
from augmentation.lighting import brightness_contrast, directional_light, gamma_correct
from augmentation.pipeline import generate_variation
from augmentation.validation import inspect_image


def test_lighting_transforms_change_pixels(encoded_image):
    image, _ = encoded_image
    assert not np.array_equal(brightness_contrast(image, .2, 1), image)
    assert not np.array_equal(gamma_correct(image, .6), image)
    assert not np.array_equal(directional_light(image, .2, 30), image)


def test_geometric_transforms_preserve_dimensions(encoded_image):
    image, _ = encoded_image
    assert rotate(image, 17).shape == image.shape
    assert affine(image, 1.04, .035).shape == image.shape
    assert flip_horizontal(image).shape == image.shape
    assert np.array_equal(flip_vertical(image), image[::-1])
    transformed = perspective(image, .08, np.random.default_rng(13))
    assert transformed.shape == image.shape
    assert not np.array_equal(transformed, image)


def test_pipeline_is_seeded_and_reports_quality(encoded_image):
    image, _ = encoded_image
    config = {"lighting": True, "geometry": True, "brightness": .15, "contrast": .15,
              "gamma_min": .8, "gamma_max": 1.2, "illumination": .1, "rotation": 10,
              "flip_probability": .5, "perspective": .05}
    first = generate_variation(image, config, 601)
    second = generate_variation(image, config, 601)
    assert np.array_equal(first[0], second[0])
    assert first[1]
    assert first[3]["valid"]
    assert first[3]["metrics"]["human_visual_review_required"]


def test_vertical_flip_is_a_seeded_pipeline_control(encoded_image):
    image, _ = encoded_image
    config = {"lighting": False, "geometry": True, "rotation": 0, "flip_probability": 0,
              "vertical_flip_probability": 1, "perspective": 0, "affine": 0, "probability": 1}
    output, names, parameters, _ = generate_variation(image, config, 91)
    assert "vertical_flip" in names
    assert parameters["vertical_flip"] is True
    assert np.array_equal(output, image[::-1])


def test_quality_validator_flags_exposure_and_bad_dimensions():
    dark = np.zeros((64, 64, 3), dtype=np.uint8)
    report = inspect_image(dark)
    assert report["valid"]
    assert any("underexposed" in issue for issue in report["issues"])
    assert any("clipped" in issue for issue in report["issues"])
    too_small = inspect_image(np.zeros((16, 24, 3), dtype=np.uint8))
    assert not too_small["valid"]
    assert any("32 pixels" in issue for issue in too_small["issues"])
