from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.models import Permission
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command, CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from openpyxl import load_workbook
from PIL import Image

from catalog.models import Article, Category, CaseProject, Inquiry, Look, Product


class InquiryAdminTests(TestCase):
    inquiry_list = "/admin/catalog/inquiry/"
    product_list = "/admin/catalog/product/"

    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)
        User = get_user_model()
        cls.operator = User.objects.create_user("operator", password="Example-operator-Password-1", is_staff=True)
        cls.operator.groups.add(Group.objects.get(name="内容运营"))
        cls.sales = User.objects.create_user("sales-demo", password="Example-sales-Password-1", is_staff=True)
        cls.sales.groups.add(Group.objects.get(name="销售"))
        cls.superuser = User.objects.create_superuser("admin-demo", "admin@example.invalid", "Example-admin-Password-1")
        cls.inquiry = Inquiry.objects.create(
            contact_name="=1+1", phone="13812345678", city="杭州",
            category_intent="both", message="客厅软装咨询", items=[{"name": "演示帘毯"}],
            duplicate_count=2,
        )

    def test_content_operator_cannot_see_inquiry_admin_or_phone(self):
        self.client.force_login(self.operator)
        index = self.client.get("/admin/")
        self.assertEqual(index.status_code, 200)
        self.assertNotContains(index, "询盘工作台")
        self.assertEqual(self.client.get(self.inquiry_list).status_code, 403)

    def test_superuser_sees_unread_inquiry_count_in_admin_header(self):
        self.client.force_login(self.superuser)
        response = self.client.get("/admin/")
        self.assertContains(response, "未读询盘 1")

    def test_sales_can_view_inquiries_but_cannot_open_product_admin(self):
        self.client.force_login(self.sales)
        response = self.client.get(self.inquiry_list)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "整套都要")
        self.assertContains(response, "13812345678")
        self.assertEqual(self.client.get(self.product_list).status_code, 403)

    def test_content_operator_can_open_product_change_form_with_image_inline_and_shared_rug_fields(self):
        self.client.force_login(self.operator)
        product = Product.objects.get(slug="linen-natural")
        response = self.client.get(f"{self.product_list}{product.pk}/change/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="images-__prefix__-order"')
        self.assertContains(response, 'id="id_material"')
        self.assertContains(response, 'id="id_space"')

    def test_look_admin_syncs_the_two_selected_products_to_m2m(self):
        self.client.force_login(self.operator)
        look = Look.objects.get(slug="living-natural-demo")
        curtain = Product.objects.get(slug="chenille-soft")
        rug = Product.objects.get(slug="silk-river")
        response = self.client.post(f"/admin/catalog/look/{look.pk}/change/", {
            "name": look.name, "slug": look.slug, "scene": look.scene,
            "curtain": str(curtain.pk), "rug": str(rug.pk), "est_price_total": "16600.00",
            "intro": look.intro, "demo_image": look.demo_image,
            "curtain_color": "#738A7D", "rug_color": "#B7A58B",
            "is_home": "on", "order": str(look.order), "published": "on", "_save": "保存",
        })
        self.assertEqual(response.status_code, 302)
        look.refresh_from_db()
        self.assertSetEqual(set(look.products.values_list("pk", flat=True)), {curtain.pk, rug.pk})

    def test_status_buttons_allow_only_new_to_contacted_then_won_or_lost(self):
        self.client.force_login(self.sales)
        invalid = self.client.post(f"/admin/catalog/inquiry/{self.inquiry.pk}/transition/won/")
        self.assertEqual(invalid.status_code, 400)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, "new")

        changed = self.client.post(f"/admin/catalog/inquiry/{self.inquiry.pk}/transition/contacted/")
        self.assertEqual(changed.status_code, 302)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, "contacted")

        # A forged standard admin form cannot set status around the action buttons.
        self.client.post(f"/admin/catalog/inquiry/{self.inquiry.pk}/change/", {"status": "won", "_save": "保存"})
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, "contacted")

        changed = self.client.post(f"/admin/catalog/inquiry/{self.inquiry.pk}/transition/lost/")
        self.assertEqual(changed.status_code, 302)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, "lost")

    def test_sales_cannot_add_or_delete_inquiries(self):
        self.client.force_login(self.sales)
        self.assertEqual(self.client.get("/admin/catalog/inquiry/add/").status_code, 403)
        self.assertEqual(self.client.post(f"/admin/catalog/inquiry/{self.inquiry.pk}/delete/").status_code, 403)

    def test_superuser_can_open_delete_confirmation_for_privacy_requests(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.get(f"/admin/catalog/inquiry/{self.inquiry.pk}/delete/").status_code, 200)

    def test_stale_status_action_cannot_overwrite_a_completed_inquiry(self):
        from django.contrib import admin
        stale = Inquiry.objects.get(pk=self.inquiry.pk)
        stale.status = "contacted"
        Inquiry.objects.filter(pk=stale.pk).update(status="won")
        self.client.force_login(self.sales)
        with patch.object(admin.site._registry[Inquiry], "get_object", return_value=stale):
            response = self.client.post(f"/admin/catalog/inquiry/{stale.pk}/transition/lost/")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Inquiry.objects.get(pk=stale.pk).status, "won")

    def test_readonly_inquiry_detail_hides_standard_save_controls(self):
        for user in (self.sales, self.superuser):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                response = self.client.get(f"{self.inquiry_list}{self.inquiry.pk}/change/")
                self.assertContains(response, "13812345678")
                for name in ("_save", "_continue", "_addanother", "_saveasnew"):
                    self.assertNotContains(response, f'name="{name}"')

    def test_stale_standard_change_post_cannot_overwrite_a_completed_inquiry(self):
        from django.contrib import admin
        stale = Inquiry.objects.get(pk=self.inquiry.pk)
        stale.status = "contacted"
        Inquiry.objects.filter(pk=stale.pk).update(status="won", duplicate_count=4)
        for user in (self.sales, self.superuser):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                with patch.object(admin.site._registry[Inquiry], "get_object", return_value=stale):
                    response = self.client.post(f"{self.inquiry_list}{stale.pk}/change/", {"_save": "保存"})
                self.assertEqual(response.status_code, 403)
                current = Inquiry.objects.get(pk=stale.pk)
                self.assertEqual(current.status, "won")
                self.assertEqual(current.duplicate_count, 4)

    def test_seed_rug_filter_values_categories_and_units_match_frontend_contract(self):
        curtain_categories = set(Category.objects.filter(line="curtain").values_list("name", flat=True))
        rug_categories = set(Category.objects.filter(line="rug").values_list("name", flat=True))
        self.assertEqual(curtain_categories, {"成品帘", "轨道辅料", "电动智能", "工程定制"})
        self.assertEqual(rug_categories, {"手工簇绒", "平织", "丝羊绒", "商用地毯"})
        pile_options = set(Product.objects.filter(line="rug").values_list("pile_height", flat=True))
        self.assertEqual(pile_options, {"短绒≤6mm", "中绒8-12mm", "长绒≥15mm"})
        rug_units = set(Product.objects.filter(line="rug").values_list("est_unit", flat=True))
        self.assertEqual(rug_units, {"200×300cm"})

    def test_backup_db_refuses_a_missing_source_database(self):
        with TemporaryDirectory() as directory:
            missing_database = Path(directory) / "missing.sqlite3"
            databases = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(missing_database)}}
            with override_settings(BASE_DIR=Path(directory)):
                with patch("catalog.management.commands.backup_db.settings.DATABASES", databases):
                    with self.assertRaises(CommandError):
                        call_command("backup_db", verbosity=0)
            self.assertFalse(missing_database.exists())
            self.assertFalse((Path(directory) / "backups").exists())

    def test_sales_excel_export_contains_phone_category_and_operator_time_watermark(self):
        self.client.force_login(self.sales)
        response = self.client.post(self.inquiry_list, {
            "action": "export_inquiries", "index": "0", "_selected_action": [str(self.inquiry.pk)],
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("spreadsheetml.sheet", response["Content-Type"])
        sheet = load_workbook(BytesIO(response.content), read_only=True).active
        rows = list(sheet.iter_rows(values_only=True))
        headers, inquiry_row = rows[0], rows[1]
        self.assertIn("品类意向", headers)
        self.assertIn("称呼", headers)
        self.assertIn("手机号（含导出水印）", headers)
        self.assertEqual(inquiry_row[headers.index("品类意向")], "整套都要")
        contact_name = sheet.cell(2, headers.index("称呼") + 1)
        self.assertEqual(contact_name.value, "=1+1")
        self.assertEqual(contact_name.data_type, "s")
        phone = inquiry_row[headers.index("手机号（含导出水印）")]
        self.assertIn("13812345678", phone)
        self.assertIn("sales-demo", phone)
        self.assertIn("导出时间", phone)


def _png_upload(name="sample.png", width=800, height=600):
    buffer = BytesIO()
    Image.new("RGB", (width, height), "#2E5D4F").save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class PublishActionsTests(TestCase):
    """批量上下架 action 与分类发布过滤（admin 后端补强）。"""

    @classmethod
    def setUpTestData(cls):
        call_command("seed", verbosity=0)
        User = get_user_model()
        cls.operator = User.objects.create_user("operator-pub", password="Example-operator-Password-1", is_staff=True)
        cls.operator.groups.add(Group.objects.get(name="内容运营"))

    def test_unpublish_then_publish_action_toggles_products(self):
        self.client.force_login(self.operator)
        targets = list(Product.objects.filter(line="curtain")[:3])
        response = self.client.post("/admin/catalog/product/", {
            "action": "unpublish_selected", "index": "0",
            "_selected_action": [str(p.pk) for p in targets],
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Product.objects.filter(pk__in=[p.pk for p in targets], published=False).count(), len(targets))
        self.client.post("/admin/catalog/product/", {
            "action": "publish_selected", "index": "0",
            "_selected_action": [str(p.pk) for p in targets],
        })
        self.assertEqual(Product.objects.filter(pk__in=[p.pk for p in targets], published=True).count(), len(targets))

    def test_publish_actions_count_filtered_results_before_updating(self):
        self.client.force_login(self.operator)
        product = Product.objects.first()
        for published, action, expected in (
            (1, "unpublish_selected", "已下架 1 个，前台不再展示。"),
            (0, "publish_selected", "已上架 1 个。"),
        ):
            response = self.client.post(f"/admin/catalog/product/?published__exact={published}", {
                "action": action, "index": "0", "_selected_action": [str(product.pk)],
            })
            self.assertEqual(response.status_code, 302)
            self.assertIn(expected, [str(message) for message in get_messages(response.wsgi_request)])

    def test_unpublished_category_hidden_from_frontend_and_sitemap(self):
        category = Category.objects.get(slug="finished")
        category.image = "categories/published.webp"
        category.save(update_fields=("image",))
        product = Product.objects.filter(category=category, published=True).first()
        self.client.force_login(self.operator)
        self.client.post("/admin/catalog/category/", {
            "action": "unpublish_selected", "index": "0", "_selected_action": [str(category.pk)],
        })
        category.refresh_from_db()
        self.assertFalse(category.published)
        list_page = self.client.get("/curtains/")
        self.assertEqual(list_page.status_code, 200)
        self.assertNotIn(category.slug, [c.slug for c in list_page.context["categories"]])
        self.assertContains(list_page, product.name)
        self.assertEqual(self.client.get(product.get_absolute_url()).status_code, 200)
        self.assertNotEqual(self.client.get("/").context["category_curtain_image"], category.image.url)
        self.assertEqual(self.client.get(f"/curtains/{category.slug}/").status_code, 404)
        sitemap = self.client.get("/sitemap.xml")
        self.assertNotIn(f"/curtains/{category.slug}/", sitemap.content.decode())

    def test_all_content_admins_expose_publish_actions(self):
        self.client.force_login(self.operator)
        for model_path in ("product", "category", "look", "caseproject", "article"):
            response = self.client.get(f"/admin/catalog/{model_path}/")
            self.assertEqual(response.status_code, 200, model_path)
            self.assertIn("publish_selected", response.content.decode(), model_path)
            self.assertIn("unpublish_selected", response.content.decode(), model_path)

    def test_view_only_user_cannot_run_publish_actions(self):
        viewer = get_user_model().objects.create_user("viewer", is_staff=True)
        viewer.user_permissions.add(Permission.objects.get(codename="view_product", content_type__app_label="catalog"))
        self.client.force_login(viewer)
        product = Product.objects.first()
        response = self.client.get("/admin/catalog/product/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('value="unpublish_selected"', response.content.decode())
        self.client.post("/admin/catalog/product/", {
            "action": "unpublish_selected", "index": "0", "_selected_action": [str(product.pk)],
        })
        product.refresh_from_db()
        self.assertTrue(product.published)

    def test_admin_delete_of_in_use_category_is_blocked_not_crashing(self):
        category = Category.objects.get(slug="finished")
        self.client.force_login(self.operator)
        response = self.client.get(f"/admin/catalog/category/{category.pk}/delete/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "无法删除")
        self.assertTrue(Category.objects.filter(pk=category.pk).exists())


class MediaCleanupTests(TestCase):
    """删除内容或换图后回收 storage 中的主图与派生尺寸。"""

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="窗帘", slug="curtain", line="curtain")
        cls.product = Product.objects.create(name="成品帘", slug="ready", line="curtain", category=cls.category)

    def test_delete_removes_product_image_files(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = self.product.images.create(image=_png_upload(), is_cover=True)
            files = [image.image.path] + [image.image.path.replace(".webp", f"-{w}.webp") for w in (300, 1200, 1920)]
            for path in files:
                self.assertTrue(Path(path).exists(), path)
            with self.captureOnCommitCallbacks(execute=True):
                image.delete()
            for path in files:
                self.assertFalse(Path(path).exists(), path)

    def test_replacing_cover_deletes_old_files_keeps_new(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            category = Category.objects.create(name="地毯", slug="rugx", line="rug")
            look = Look.objects.create(name="搭配", slug="look-a", scene="客厅", est_price_total="9100",
                                       curtain=self.product,
                                       rug=Product.objects.create(name="手工毯", slug="rug-1", line="rug", category=category))
            look.cover = _png_upload("a.png")
            look.save()
            old_name = look.cover.name
            self.assertTrue(Path(look.cover.path).exists())
            look.cover = _png_upload("b.png")
            with self.captureOnCommitCallbacks(execute=True):
                look.save()
            new_name = look.cover.name
            self.assertNotEqual(old_name, new_name)
            self.assertFalse((Path(directory) / old_name).exists(), "旧封面未回收")
            self.assertTrue(Path(look.cover.path).exists(), "新封面被误删")

    def test_article_delete_removes_cover(self):
        from django.utils import timezone
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            article = Article.objects.create(title="养护", slug="care", column="地毯养护",
                                             body="正文", cover=_png_upload(), published_at=timezone.now())
            path = article.cover.path
            self.assertTrue(Path(path).exists())
            with self.captureOnCommitCallbacks(execute=True):
                article.delete()
            self.assertFalse(Path(path).exists())

    def test_replace_rollback_keeps_original_files(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = self.product.images.create(image=_png_upload())
            old_name, old_path = image.image.name, image.image.path
            with self.captureOnCommitCallbacks(execute=True):
                with self.assertRaises(RuntimeError), transaction.atomic():
                    image.image = _png_upload("replacement.png")
                    image.save()
                    raise RuntimeError("rollback")
            image.refresh_from_db()
            self.assertEqual(image.image.name, old_name)
            self.assertTrue(Path(old_path).exists())

    def test_delete_rollback_keeps_original_files(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = self.product.images.create(image=_png_upload())
            image_id, old_path = image.pk, image.image.path
            with self.captureOnCommitCallbacks(execute=True):
                with self.assertRaises(RuntimeError), transaction.atomic():
                    image.delete()
                    raise RuntimeError("rollback")
            self.assertTrue(self.product.images.filter(pk=image_id).exists())
            self.assertTrue(Path(old_path).exists())

    def test_unrelated_update_does_not_delete_stored_image(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = self.product.images.create(image=_png_upload())
            old_name, old_path = image.image.name, image.image.path
            image.image = "products/unsaved.webp"
            image.order = 1
            with self.captureOnCommitCallbacks(execute=True):
                image.save(update_fields=("order",))
            image.refresh_from_db()
            self.assertEqual(image.image.name, old_name)
            self.assertTrue(Path(old_path).exists())

    def test_failed_save_keeps_original_cover(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            article = Article.objects.create(title="原文", slug="original", body="正文", cover=_png_upload())
            Article.objects.create(title="占用网址", slug="existing", body="正文")
            old_name, old_path = article.cover.name, article.cover.path
            article.slug = "existing"
            article.cover = _png_upload("replacement.png")
            with self.captureOnCommitCallbacks(execute=True):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    article.save()
            article.refresh_from_db()
            self.assertEqual(article.cover.name, old_name)
            self.assertTrue(Path(old_path).exists())

    def test_shared_image_is_removed_only_after_last_reference(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            image = self.product.images.create(image=_png_upload())
            shared = self.product.images.create(image=image.image.name)
            path = image.image.path
            with self.captureOnCommitCallbacks(execute=True):
                image.delete()
            self.assertTrue(Path(path).exists())
            with self.captureOnCommitCallbacks(execute=True):
                shared.delete()
            self.assertFalse(Path(path).exists())
