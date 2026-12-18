from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse

from .models import Category, Inquiry, Product, ProductImage


class MistAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.operator = User.objects.create_user("mist-operator", password="Mist-password-123", is_staff=True)
        operator_group = Group.objects.create(name="内容运营")
        operator_group.permissions.add(*Permission.objects.filter(
            content_type__app_label="catalog",
            codename__in=("view_product", "add_product", "change_product", "view_category", "change_category"),
        ))
        cls.operator.groups.add(operator_group)
        cls.sales = User.objects.create_user("mist-sales", password="Mist-password-123", is_staff=True)
        sales_group = Group.objects.create(name="销售")
        sales_group.permissions.add(*Permission.objects.filter(
            content_type__app_label="catalog", codename__in=("view_inquiry", "change_inquiry"),
        ))
        cls.sales.groups.add(sales_group)
        cls.viewer = User.objects.create_user("mist-viewer", is_staff=True)
        cls.viewer.user_permissions.add(Permission.objects.get(
            content_type__app_label="catalog", codename="view_inquiry",
        ))
        cls.superuser = User.objects.create_superuser("mist-admin", "mist@example.invalid", "Mist-password-123")
        cls.category = Category.objects.create(name="测试成品帘", slug="mist-curtains", line="curtain")
        cls.product = Product.objects.create(
            name="青雾 <script>alert('x')</script>", slug="mist-product", category=cls.category,
            line="curtain", published=True, is_home=True, order=0,
        )
        cls.draft = Product.objects.create(
            name="待发布产品", slug="mist-draft", category=cls.category, line="curtain", published=False, order=1,
        )
        Product.objects.create(name="另一产品", slug="mist-other", category=cls.category, line="curtain", order=2)
        ProductImage.objects.create(product=cls.product, image="products/mist-secondary.webp", order=0)
        ProductImage.objects.create(product=cls.product, image="products/mist-cover.webp", order=1, is_cover=True)
        cls.inquiry = Inquiry.objects.create(contact_name="陈女士", phone="13812345670", city="杭州", status="new")
        for number, status in enumerate(("new", "contacted", "won"), start=1):
            Inquiry.objects.create(contact_name=f"客户{number}", phone=f"1381234567{number}", city="杭州", status=status)

    @staticmethod
    def nav_links(response):
        return [link for group in response.context.get("deco_nav_groups", []) for link in group["links"]]

    @staticmethod
    def stats(response):
        return {stat["label"]: stat["value"] for stat in response.context.get("deco_stats", [])}

    def test_operator_index_has_content_navigation_and_only_product_stats(self):
        self.client.force_login(self.operator)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "admin/index.html")
        urls = [link["url"] for link in self.nav_links(response)]
        self.assertIn(reverse("admin:catalog_product_changelist"), urls)
        self.assertNotIn(reverse("admin:catalog_inquiry_changelist"), urls)
        self.assertEqual(self.stats(response), {"产品总数": 3, "已发布产品": 2, "待发布产品": 1, "首页推荐": 1})
        self.assertEqual(response.context["unread_inquiry_count"], 0)
        self.assertNotContains(response, "13812345670")
        self.assertNotContains(response, reverse("admin:catalog_inquiry_changelist"))
        self.assertEqual(self.client.get(reverse("admin:catalog_inquiry_changelist")).status_code, 403)

    def test_sales_index_has_inquiry_navigation_and_only_inquiry_stats(self):
        self.client.force_login(self.sales)
        response = self.client.get(reverse("admin:index"))
        urls = [link["url"] for link in self.nav_links(response)]
        self.assertIn(reverse("admin:catalog_inquiry_changelist"), urls)
        self.assertNotIn(reverse("admin:catalog_product_changelist"), urls)
        self.assertEqual(self.stats(response), {"询盘总数": 4, "未读询盘": 2, "已联系": 1, "已成交": 1})
        self.assertEqual(response.context["unread_inquiry_count"], 2)
        self.assertNotContains(response, reverse("admin:catalog_product_changelist"))
        self.assertEqual(self.client.get(reverse("admin:catalog_product_changelist")).status_code, 403)

    def test_superuser_navigation_includes_site_and_auth_groups(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("admin:index"))
        titles = [group["title"] for group in response.context.get("deco_nav_groups", [])]
        for title in ("内容管理", "询盘管理", "站点设置", "权限管理"):
            self.assertIn(title, titles)
        self.assertEqual(len(self.stats(response)), 8)
        self.assertContains(response, "未读询盘 2")

    def test_staff_without_model_permissions_has_no_model_links_or_stats(self):
        staff = get_user_model().objects.create_user("mist-empty", is_staff=True)
        self.client.force_login(staff)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(all(link["url"] == reverse("admin:index") for link in self.nav_links(response)))
        self.assertEqual(self.stats(response), {})
        self.assertNotContains(response, reverse("admin:catalog_product_changelist"))
        self.assertNotContains(response, reverse("admin:catalog_inquiry_changelist"))

    def test_product_list_renders_real_cover_and_escaped_identity_with_stats(self):
        self.client.force_login(self.operator)
        response = self.client.get(reverse("admin:catalog_product_changelist"))
        self.assertTemplateUsed(response, "admin/catalog/product/change_list.html")
        self.assertContains(response, 'src="/media/products/mist-cover.webp"')
        self.assertContains(response, "青雾 &lt;script&gt;")
        self.assertNotContains(response, "<script>alert('x')</script>")
        self.assertContains(response, "测试成品帘")
        self.assertEqual(self.stats(response)["产品总数"], 3)
        self.assertTrue(response.context.get("deco_section_description"))
        self.assertContains(response, 'id="changelist-form"')
        self.assertContains(response, 'name="form-0-published"')

    def test_product_identity_does_not_query_for_each_category_or_cover(self):
        request = RequestFactory().get(reverse("admin:catalog_product_changelist"))
        request.user = self.operator
        model_admin = admin.site._registry[Product]
        with self.assertNumQueries(2):
            products = list(model_admin.get_queryset(request))
        with self.assertNumQueries(0):
            for product in products:
                model_admin.product_identity(product)

    def test_product_form_keeps_native_inline_and_media_with_active_navigation(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("admin:catalog_product_change", args=(self.product.pk,)))
        self.assertTemplateUsed(response, "admin/catalog/product/change_form.html")
        active_links = [link["url"] for link in self.nav_links(response) if link["active"]]
        self.assertEqual(active_links, [reverse("admin:catalog_product_changelist")])
        self.assertContains(response, 'id="id_name"')
        self.assertContains(response, 'name="images-__prefix__-order"')
        self.assertContains(response, 'name="skus-__prefix__-code"')
        self.assertContains(response, "catalog/admin/product-fields.js")
        self.assertEqual(self.stats(response), {})

    def test_product_list_save_changes_native_editable_fields(self):
        self.client.force_login(self.operator)
        url = reverse("admin:catalog_product_changelist")
        response = self.client.get(url)
        forms = response.context["cl"].formset.forms
        data = {"_save": "保存", "form-TOTAL_FORMS": str(len(forms)), "form-INITIAL_FORMS": str(len(forms)),
                "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000"}
        for index, form in enumerate(forms):
            product = form.instance
            data[f"form-{index}-id"] = str(product.pk)
            data[f"form-{index}-order"] = "8" if product.pk == self.product.pk else str(product.order)
            for field in ("is_home", "is_new", "published"):
                checked = field == "is_new" if product.pk == self.product.pk else getattr(product, field)
                if checked:
                    data[f"form-{index}-{field}"] = "on"
        saved = self.client.post(url, data)
        self.assertEqual(saved.status_code, 302)
        self.product.refresh_from_db()
        self.assertEqual((self.product.is_home, self.product.is_new, self.product.published, self.product.order),
                         (False, True, False, 8))

    def test_product_bulk_action_keeps_selection_scope(self):
        self.client.force_login(self.operator)
        response = self.client.post(reverse("admin:catalog_product_changelist"), {
            "action": "publish_selected", "index": "0", "_selected_action": [str(self.draft.pk)],
        })
        self.assertEqual(response.status_code, 302)
        self.draft.refresh_from_db()
        self.assertTrue(self.draft.published)
        self.assertEqual(Product.objects.filter(published=True).count(), 3)

    def test_view_only_product_user_sees_stats_without_add_edit_or_publish_controls(self):
        viewer = get_user_model().objects.create_user("mist-product-viewer", is_staff=True)
        viewer.user_permissions.add(Permission.objects.get(content_type__app_label="catalog", codename="view_product"))
        self.client.force_login(viewer)
        response = self.client.get(reverse("admin:catalog_product_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.stats(response)["产品总数"], 3)
        self.assertNotContains(response, 'value="publish_selected"')
        self.assertNotContains(response, 'name="form-0-published"')
        self.assertNotContains(response, reverse("admin:catalog_product_add"))

    def test_unrelated_content_page_does_not_show_product_or_inquiry_stats(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("admin:catalog_category_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.stats(response), {})

    def test_inquiry_list_and_detail_render_existing_permission_checked_actions(self):
        self.client.force_login(self.sales)
        response = self.client.get(reverse("admin:catalog_inquiry_changelist"))
        self.assertTemplateUsed(response, "admin/catalog/inquiry/change_list.html")
        self.assertEqual(self.stats(response)["未读询盘"], 2)
        detail = self.client.get(reverse("admin:catalog_inquiry_change", args=(self.inquiry.pk,)))
        self.assertTemplateUsed(detail, "admin/catalog/inquiry/change_form.html")
        self.assertIn("标记已联系", detail.context.get("inquiry_status_actions", ""))
        self.assertContains(detail, 'data-transition-url="' + reverse(
            "admin:catalog_inquiry_transition", args=(self.inquiry.pk, "contacted"),
        ) + '"')
        self.assertContains(detail, "13812345670")
        self.assertContains(detail, "catalog/admin/inquiry-actions.js")
        for name in ("_save", "_continue", "_addanother", "_saveasnew"):
            self.assertNotContains(detail, f'name="{name}"')
        rejected = self.client.post(reverse("admin:catalog_inquiry_change", args=(self.inquiry.pk,)),
                                    {"status": "won", "_save": "保存"})
        self.assertEqual(rejected.status_code, 403)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, "new")
        changed = self.client.post(reverse("admin:catalog_inquiry_transition", args=(self.inquiry.pk, "contacted")))
        self.assertEqual(changed.status_code, 302)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, "contacted")

    def test_view_only_inquiry_user_can_read_without_status_controls(self):
        self.client.force_login(self.viewer)
        listing = self.client.get(reverse("admin:catalog_inquiry_changelist"))
        self.assertEqual(listing.status_code, 200)
        self.assertNotContains(listing, "inquiry-transition")
        detail = self.client.get(reverse("admin:catalog_inquiry_change", args=(self.inquiry.pk,)))
        self.assertContains(detail, "13812345670")
        self.assertEqual(detail.context.get("inquiry_status_actions", ""), "")
        self.assertNotContains(detail, "inquiry-transition")
        self.assertNotContains(detail, 'name="_save"')
        self.assertEqual(self.client.post(reverse("admin:catalog_inquiry_transition", args=(self.inquiry.pk, "contacted"))).status_code, 403)

    def test_login_template_requires_csrf_and_authenticates_real_credentials(self):
        client = Client(enforce_csrf_checks=True)
        url = reverse("admin:login")
        response = client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "admin/login.html")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertEqual(self.stats(response), {})
        credentials = {"username": self.operator.username, "password": "Mist-password-123", "next": reverse("admin:index")}
        self.assertEqual(client.post(url, credentials).status_code, 403)
        credentials["csrfmiddlewaretoken"] = client.cookies["csrftoken"].value
        logged_in = client.post(url, credentials)
        self.assertRedirects(logged_in, reverse("admin:index"), fetch_redirect_response=False)
        self.assertEqual(client.get(reverse("admin:index")).status_code, 200)

    def test_inquiry_transition_rejects_missing_csrf_even_for_sales(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.sales)
        response = client.post(reverse("admin:catalog_inquiry_transition", args=(self.inquiry.pk, "contacted")))
        self.assertEqual(response.status_code, 403)
        self.inquiry.refresh_from_db()
        self.assertEqual(self.inquiry.status, "new")

    def test_nonstaff_login_does_not_expose_inquiry_counts_despite_model_permission(self):
        user = get_user_model().objects.create_user("mist-nonstaff")
        user.user_permissions.add(Permission.objects.get(content_type__app_label="catalog", codename="view_inquiry"))
        self.client.force_login(user)
        response = self.client.get(reverse("admin:login"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["unread_inquiry_count"], 0)
        self.assertEqual(self.nav_links(response), [])
        self.assertEqual(self.stats(response), {})
