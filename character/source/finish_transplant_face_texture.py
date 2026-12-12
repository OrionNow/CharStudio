"""Finish a transplanted face without changing its 512px atlas registration.

Run with --donor-assets pointing to the source head project's character/assets.
Only the face rectangle in the three existing transplant layers is rewritten.
Requires NumPy, Pillow and SciPy, like the original atlas authoring scripts.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter

FACE = np.s_[:192, :160]
# The source's unpainted cheek vs a midtone of the original neck plate, sRGB.
SOURCE_SKIN = np.array([245, 208, 194], dtype=float)
BODY_SKIN = np.array([238, 210, 188], dtype=float)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def linear(srgb):
    srgb = srgb / 255.
    return np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055) ** 2.4)


def encoded(rgb):
    rgb = np.clip(rgb, 0, 1)
    return 255 * np.where(rgb <= .0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - .055)


def crisp(values, amount):
    """A one-texel clarity pass, bounded by nearby values to avoid halos."""
    low = minimum_filter(values, 3, mode='nearest')
    high = maximum_filter(values, 3, mode='nearest')
    return np.clip(values + amount * (values - gaussian_filter(values, .76)), low, high)


def finish(atlas, clean, pigments):
    old = atlas[FACE][..., :3].astype(float)
    backing = clean[FACE][..., :3].astype(float)
    masks = pigments[FACE][..., :3].astype(float) / 255
    eye, iris, brow = np.moveaxis(masks, -1, 0)
    y, x = np.indices(old.shape[:2])
    # Protect the existing painted mouth (and its local antialiasing); all
    # other complexion rolls smoothly into the untouched jaw/neck palette.
    mouth_window = 1 - smooth(.83, 1.0, np.hypot((x - 79) / 17., (y - 151.5) / 9.))
    mouth = mouth_window * (1 - smooth(196, 207, old[..., 1]))
    boundary = smooth(0, 6, x) * (1 - smooth(153, 159, x))
    boundary *= (1 - smooth(172, 191, y))
    skin = boundary * (1 - mouth)
    # Separate a change to skin under a soft lash/iris/brow from a change to
    # the pigment itself. Apply the same shift to the alternate palette plate.
    paint = np.maximum(eye, brow)
    # A few opaque iris texels are close in hue to shadowed skin. Luma
    # gating protects that whole dark painted footprint during the tone
    # blend rather than pushing any iris or lash pixels toward green.
    eye_window = smooth(16, 22, np.minimum(x,159-x))
    eye_window *= 1 - smooth(60, 66, np.minimum(x,159-x))
    eye_window *= smooth(66, 72, y) * (1 - smooth(103, 109, y))
    opaque_eye = eye_window * (1 - smooth(165, 221, old @ [.2126, .7152, .0722]))
    coverage = np.maximum(paint, opaque_eye)
    change = linear(BODY_SKIN) - linear(SOURCE_SKIN)
    updated = encoded(linear(old) + (skin * (1 - coverage))[..., None] * change)
    cleaned = encoded(linear(backing) + skin[..., None] * change)
    # Recover clarity in the approved eye and brow ink only. Luminance
    # sharpening keeps the texture's color and register; damp it on highlights.
    detail_zone = smooth(.015, .35, maximum_filter(paint, 3, mode='nearest')) * boundary
    luma = updated @ [.2126, .7152, .0722]
    shade = (crisp(luma, .82) - luma) * detail_zone
    # Add the same luma change to all channels, without clipping any of them.
    shade = np.clip(shade, -updated.min(axis=2), 255 - updated.max(axis=2))
    atlas[FACE][..., :3] = np.rint(updated + shade[..., None]).astype('uint8')
    clean[FACE][..., :3] = np.rint(cleaned).astype('uint8')
    # The original brow and eyes in alternate colors get the equivalent
    # soft edge finish without modifying the iris hue or alternative styles.
    pigments[FACE][..., 0] = np.rint(255 * crisp(eye, .23)).astype('uint8')
    pigments[FACE][..., 2] = np.rint(255 * crisp(brow, .23)).astype('uint8')
    return atlas, clean, pigments


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor-assets', type=Path, required=True)
    parser.add_argument('--output-assets', type=Path, default=Path(__file__).resolve().parents[1] / 'assets')
    args = parser.parse_args()
    inputs = ('female_512.png', 'female_face_clean.png', 'female_face_pigments.png')
    outputs = ('transplant_head_atlas.png', 'transplant_face_clean.png', 'transplant_face_pigments.png')
    src = [np.array(Image.open(args.donor_assets / name)) for name in inputs]
    if any(a.shape[:2] != (512, 512) for a in src):
        raise ValueError('Expected three approved 512 x 512 donor layers')
    for name, image in zip(outputs, finish(*src)):
        Image.fromarray(image).save(args.output_assets / name, optimize=True)


if __name__ == '__main__':
    main()
