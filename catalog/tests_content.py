import json
from django.conf import settings
from django.test import TestCase, override_settings
from .models import Product, Category, Article, Look, CaseProject, SiteConfig

class PageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        c = Category.objects.create(name="成品帘", slug="ready", line="curtain")
        r = Category.objects.create(name="手工簇绒", slug="tuft", line="rug")
        cls.c = Product.objects.create(name="棉麻光影", slug="linen", category=c, line="curtain", material="棉麻", is_home=True, est_price=6600)
        cls.r = Product.objects.create(name="羊毛地毯", slug="wool", category=r, line="rug", material="羊毛", is_home=True, est_price=5800)
        Look.objects.create(name="自然客厅", slug="nature", curtain=cls.c, rug=cls.r, est_price_total=12000)
        CaseProject.objects.create(title="城市居所", slug="city", city="杭州", scene="家装", lines=["curtain", "rug"])
        Article.objects.create(title="地毯养护", slug="care", column="地毯养护", body="<h2>日常养护</h2><p>定期吸尘。</p>")

    def test_all_required_routes_render(self):
        for url in ["/", "/curtains/", "/curtains/ready/", "/rugs/", "/rugs/tuft/", "/products/linen/", "/products/wool/", "/looks/", "/looks/nature/", "/cases/", "/cases/city/", "/news/", "/news/care/", "/process/", "/about/", "/qualifications/", "/contact/", "/privacy/", "/wishlist/", "/search/?q=地毯", "/inquiries/success/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_admin_entry_is_available_without_javascript_and_respects_staff_status(self):
        from django.contrib.auth import get_user_model
        from django.urls import reverse

        login_url = reverse("admin:login") + "?next=" + reverse("admin:index")
        response = self.client.get("/")
        self.assertContains(response, f'href="{login_url}"', count=3)
        self.assertContains(response, "管理员登录", count=3)
        visitor = get_user_model().objects.create_user("visitor", is_staff=False)
        self.client.force_login(visitor)
        self.assertContains(self.client.get("/"), f'href="{login_url}"', count=3)
        visitor.is_staff = True
        visitor.save(update_fields=("is_staff",))
        response = self.client.get("/")
        self.assertContains(response, 'class="admin-entry" href="/admin/"', count=3)
        self.assertContains(response, "管理后台", count=3)
        self.client.logout()
        self.assertRedirects(self.client.get(reverse("admin:index")), login_url)

    def test_filter_is_server_rendered_and_ajax_uses_same_result(self):
        response = self.client.get("/curtains/?material=棉麻")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "棉麻光影")
        self.assertEqual(response.context["result_count"], 1)
        response = self.client.get("/curtains/?material=真丝", HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(response.json()["count"], 0)

    @override_settings(
        MIDDLEWARE=["django.middleware.cache.UpdateCacheMiddleware", *settings.MIDDLEWARE,
                    "django.middleware.cache.FetchFromCacheMiddleware"],
        CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                            "LOCATION": "android-html-json-variants"}},
    )
    def test_cached_ajax_filter_does_not_replace_full_page_on_return(self):
        url = "/curtains/?material=棉麻"
        fragment = self.client.get(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(fragment.json()["count"], 1)
        page = self.client.get(url)
        self.assertTrue(page["Content-Type"].startswith("text/html"))
        self.assertContains(page, "<!doctype html>")
        self.assertContains(page, "棉麻光影")
        for response in (fragment, page):
            self.assertIn("x-requested-with", response.get("Vary", "").lower())

    def test_structured_data_is_usable_without_javascript(self):
        response = self.client.get("/products/linen/")
        self.assertContains(response, 'type="application/ld+json"')
        self.assertContains(response, '"@type": "Product"')

    def test_rug_and_curtain_pricing_bases_and_services(self):
        self.assertContains(self.client.get("/products/linen/"), "3.2m")
        response = self.client.get("/products/wool/")
        self.assertContains(response, "200×300cm")
        self.assertContains(response, "本地含上门铺装")
        self.assertContains(response, "±15%")

    def test_contact_form_without_javascript_validates_and_redirects(self):
        from django.core.cache import cache
        cache.clear()
        response = self.client.post("/inquiries/", {"contact_name": "陈先生", "phone": "13912345678", "city": "上海", "category_intent": "rug", "privacy_consent": "on"})
        self.assertRedirects(response, "/inquiries/success/")

    def test_case_and_article_show_only_published_related_products(self):
        draft = Product.objects.create(name="SECRET-DRAFT-PRODUCT", slug="draft-product", category=self.c.category,
                                       line="curtain", published=False, est_price=777777)
        case = CaseProject.objects.get(slug="city")
        article = Article.objects.get(slug="care")
        case.products.add(self.c, draft)
        article.products.add(self.c, draft)
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)
        for url in (case.get_absolute_url(), article.get_absolute_url()):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, "棉麻光影")
                self.assertNotContains(response, "SECRET-DRAFT-PRODUCT")
                self.assertNotContains(response, "777,777")
                self.assertNotContains(response, draft.get_absolute_url())

    def test_article_hides_draft_looks_and_looks_with_unpublished_products(self):
        draft_rug = Product.objects.create(name="SECRET-DRAFT-RUG", slug="draft-rug", category=self.r.category,
                                           line="rug", published=False, est_price=888888)
        draft_look = Look.objects.create(name="SECRET-DRAFT-LOOK", slug="draft-look", curtain=self.c,
                                         rug=self.r, published=False, est_price_total=999999)
        incomplete_look = Look.objects.create(name="SECRET-INCOMPLETE-LOOK", slug="incomplete-look",
                                              curtain=self.c, rug=draft_rug, est_price_total=888888)
        article = Article.objects.get(slug="care")
        article.looks.add(Look.objects.get(slug="nature"), draft_look, incomplete_look)
        response = self.client.get(article.get_absolute_url())
        self.assertContains(response, "自然客厅")
        for hidden in (draft_rug.name, draft_look.name, incomplete_look.name, "888,888", "999,999",
                       draft_look.get_absolute_url(), incomplete_look.get_absolute_url()):
            self.assertNotContains(response, hidden)

    def test_site_inquiry_cta_is_used_on_all_shared_forms(self):
        site = SiteConfig.get_solo()
        site.inquiry_cta = "预约顾问回电"
        site.save()
        for url in ("/", "/contact/", "/wishlist/"):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), 'class="button button-secondary form-submit">预约顾问回电')

    def test_article_rich_text_removes_scripts_and_has_heading_anchors(self):
        article = Article.objects.get(slug="care")
        article.body = '<h2>日常养护</h2><script>alert(1)</script><img src="javascript:alert(1)" onerror="alert(1)"><p>定期吸尘</p>'
        self.assertNotIn("<script", article.rendered_body)
        self.assertNotIn("javascript:", article.rendered_body)
        self.assertNotIn("onerror", article.rendered_body)
        self.assertIn('id="section-1"', article.rendered_body)
        self.assertEqual(article.table_of_contents[0]["title"], "日常养护")
