import unittest

from PIL import Image

from hikawa_p0.image_poc import composite_approved_mask


class ImagePocTests(unittest.TestCase):
    def test_composite_preserves_pixels_outside_approved_mask(self) -> None:
        original = Image.new("RGB", (3, 2), (10, 20, 30))
        processed = Image.new("RGB", (3, 2), (200, 150, 100))
        mask = Image.new("L", (3, 2), 0)
        mask.putpixel((1, 0), 255)

        output = composite_approved_mask(original, processed, mask)

        for y in range(2):
            for x in range(3):
                expected = processed.getpixel((x, y)) if (x, y) == (1, 0) else original.getpixel((x, y))
                self.assertEqual(output.getpixel((x, y)), expected)

    def test_composite_rejects_mismatched_images(self) -> None:
        original = Image.new("RGB", (2, 2))
        processed = Image.new("RGB", (1, 2))
        mask = Image.new("L", (2, 2))

        with self.assertRaises(ValueError):
            composite_approved_mask(original, processed, mask)


if __name__ == "__main__":
    unittest.main()
