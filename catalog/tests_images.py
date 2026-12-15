from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms import modelform_factory
from django.test import TestCase, override_settings
from .models import ProductImage, Product, Category

class ImageUploadTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="窗帘", slug="curtain", line="curtain")
        cls.product = Product.objects.create(name="窗帘", slug="curtain", line="curtain", category=category)

    def uploaded(self, width, height):
        buffer = BytesIO()
        Image.new("RGB", (width, height), "#738A7D").save(buffer, "PNG")
        return SimpleUploadedFile("sample.png", buffer.getvalue(), content_type="image/png")

    def test_oversized_pixels_are_field_error_before_admin_save(self):
        form_class = modelform_factory(ProductImage, fields=("product", "image"))
        form = form_class({"product": self.product.pk}, {"image": self.uploaded(5001, 4000)})
        self.assertFalse(form.is_valid())
        self.assertIn("image", form.errors)

    def test_upload_is_local_webp_with_three_responsive_sizes(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = ProductImage.objects.create(product=self.product, image=self.uploaded(2100, 1400), is_cover=True)
            with Image.open(image.image.path) as converted:
                self.assertEqual(converted.format, "WEBP")
                self.assertEqual(converted.width, 1920)
            for width in (300, 1200, 1920):
                self.assertIn(f"{width}w", image.srcset)

    def test_transparent_upload_gets_readable_white_background(self):
        buffer = BytesIO()
        original = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
        ImageDraw.Draw(original).rectangle((100, 100, 300, 300), fill=(0, 0, 0, 255))
        original.save(buffer, "PNG")
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = ProductImage.objects.create(product=self.product, image=SimpleUploadedFile("transparent.png", buffer.getvalue(), content_type="image/png"))
            with Image.open(image.image.path) as converted:
                self.assertGreater(min(converted.getpixel((20, 20))[:3]), 245)
                self.assertLess(max(converted.getpixel((200, 200))[:3]), 10)
