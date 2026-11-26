"""Build real ``tf.data`` image pipelines from prepared category folders."""
from pathlib import Path


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def load_tf_dataset(directory, image_size=(224, 224), batch_size=32, seed=42,
                    shuffle=True, class_names=None):
    """Read, decode, resize, normalize, batch, and prefetch a split.

    ``class_names`` should be supplied for every partition so a category keeps
    the same integer label in train, validation, and test.
    """
    try:
        import tensorflow as tf
    except ImportError as exc:
        raise RuntimeError(
            "TensorFlow is not installed. Install it with `pip install tensorflow` "
            "to build tf.data datasets."
        ) from exc

    height, width = (int(image_size[0]), int(image_size[1]))
    batch_size = int(batch_size)
    if height < 32 or width < 32 or height > 2048 or width > 2048:
        raise ValueError("Image dimensions must be between 32 and 2,048 pixels.")
    if batch_size < 1 or batch_size > 512:
        raise ValueError("Batch size must be between 1 and 512.")

    root = Path(directory)
    discovered = sorted(path.name for path in root.iterdir() if path.is_dir())
    names = list(class_names) if class_names is not None else discovered
    if not names or not discovered:
        raise ValueError("No matching category folders were found in this split.")

    paths, labels = [], []
    for label, name in enumerate(names):
        category_dir = root / name
        if not category_dir.is_dir():
            continue
        for path in sorted(category_dir.rglob("*")):
            if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
                paths.append(str(path.resolve()))
                labels.append(label)
    if not paths:
        raise ValueError("This split contains no readable image files.")

    dataset = tf.data.Dataset.from_tensor_slices((paths, labels))
    if shuffle:
        dataset = dataset.shuffle(len(paths), seed=int(seed), reshuffle_each_iteration=True)

    def decode_resize_normalize(path, label):
        contents = tf.io.read_file(path)
        image = tf.image.decode_image(contents, channels=3, expand_animations=False)
        image.set_shape([None, None, 3])
        image = tf.image.resize(image, [height, width], antialias=True)
        image = tf.cast(image, tf.float32) / 255.0
        image = tf.ensure_shape(image, [height, width, 3])
        return image, tf.cast(label, tf.int32)

    options = tf.data.Options()
    options.experimental_deterministic = True
    options.threading.private_threadpool_size = 2
    options.threading.max_intra_op_parallelism = 1
    dataset = (dataset.with_options(options)
               .map(decode_resize_normalize, num_parallel_calls=tf.data.AUTOTUNE)
               .batch(batch_size, drop_remainder=False)
               .prefetch(tf.data.AUTOTUNE))
    return dataset, names
