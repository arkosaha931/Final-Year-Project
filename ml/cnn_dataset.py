import numpy as np
import pandas as pd
import tensorflow as tf
from sklearn.model_selection import train_test_split

IMG_SIZE = 128


def _load_and_preprocess(path, label):
    image = tf.io.read_file(path)
    image = tf.image.decode_png(image, channels=1)
    image = tf.image.resize(image, [IMG_SIZE, IMG_SIZE])
    image = image / 255.0
    return image, label


def _make_dataset(paths, labels, batch_size, shuffle):
    ds = tf.data.Dataset.from_tensor_slices((paths, labels))
    if shuffle:
        ds = ds.shuffle(buffer_size=len(paths), seed=42)
    ds = ds.map(_load_and_preprocess, num_parallel_calls=tf.data.AUTOTUNE)
    ds = ds.batch(batch_size)
    ds = ds.prefetch(tf.data.AUTOTUNE)
    return ds


def load_splits(manifest_path="data/manifest.csv", batch_size=64, limit=None):
    manifest = pd.read_csv(manifest_path)
    if limit:
        manifest = manifest.groupby("label").head(limit).reset_index(drop=True)

    paths = manifest["filepath"].values
    labels = manifest["label"].values.astype(np.float32)

    paths_trainval, paths_test, y_trainval, y_test = train_test_split(
        paths, labels, test_size=0.2, stratify=labels, random_state=42
    )
    paths_train, paths_val, y_train, y_val = train_test_split(
        paths_trainval, y_trainval, test_size=0.2, stratify=y_trainval, random_state=42
    )

    train_ds = _make_dataset(paths_train, y_train, batch_size, shuffle=True)
    val_ds = _make_dataset(paths_val, y_val, batch_size, shuffle=False)
    test_ds = _make_dataset(paths_test, y_test, batch_size, shuffle=False)

    return train_ds, val_ds, test_ds, (paths_test, y_test)