"""Directional dark-line filters for grayscale inspection images."""

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import gaussian_filter, uniform_filter1d

WIDTH, HEIGHT, TILE = 128, 320, 8
GRID = HEIGHT // TILE, WIDTH // TILE
NAMES = (
    "dark_peak",
    "dark_mean",
    "short_line_peak",
    "short_line_mean",
    "long_line_peak",
    "long_line_mean",
    "texture_mean",
)


def tiles(array):
    return array.reshape(GRID[0], TILE, GRID[1], TILE).transpose(0, 2, 1, 3)


def image_features(image, blur=0):
    gray = image.convert("L")
    if blur:
        gray = gray.filter(ImageFilter.GaussianBlur(blur))
    pixels = np.asarray(
        gray.resize((WIDTH, HEIGHT), Image.Resampling.BOX), dtype=np.float32
    )
    background = gaussian_filter(pixels, 5)
    residual = background - gaussian_filter(pixels, 0.7)
    texture = np.sqrt(gaussian_filter((pixels - background) ** 2, 4) + 1)
    dark = residual / np.maximum(texture, 4)
    y, x = np.ogrid[:HEIGHT, :WIDTH]
    banks = [np.zeros_like(dark), np.zeros_like(dark)]
    # Shear the image to average along each line orientation, then undo the shear.
    pad = WIDTH // 4 + 1
    for slope in (-0.5, -0.25, 0, 0.25, 0.5):
        offset = np.rint((x - WIDTH / 2) * slope).astype(int)
        source_y = np.arange(-pad, HEIGHT + pad)[:, None] + offset
        sheared = dark[np.clip(source_y, 0, HEIGHT - 1), x]
        for bank, length in zip(banks, (7, 17)):
            response = uniform_filter1d(sheared, size=length, axis=1, mode="reflect")
            np.maximum(bank, response[y + pad - offset, x], out=bank)
    channels = []
    for response in (dark, *banks):
        blocks = tiles(response)
        channels.extend((blocks.max(axis=(2, 3)), blocks.mean(axis=(2, 3))))
    channels.append(tiles(texture).mean(axis=(2, 3)))
    return np.stack(channels, axis=-1).reshape(-1, len(NAMES))


def target_tiles(mask):
    binary = mask.convert("L").point(lambda p: 255 if p else 0)
    coverage = np.asarray(binary.resize((WIDTH, HEIGHT), Image.Resampling.BOX)) / 255
    return (tiles(coverage).mean(axis=(2, 3)) >= 0.01).ravel()
