import json
from django.core.cache import cache
from django.test import TestCase, Client, override_settings
from django.utils import timezone
from .models import Category, Product, Sku, Look, Article, Inquiry, SiteConfig

class InquiryFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="窗帘", slug="curtain", line="curtain")
        cls.product = Product.objects.create(name="亚麻窗帘", slug="linen", category=cat, line="curtain", est_price="6600.00")
        cls.sku = Sku.objects.create(product=cls.product, code="C01", spec_name="米白", size_label="3.2m", price="6600.00")

    def setUp(self):
        cache.clear()
        self.payload = {"contact_name": "林女士", "phone": "13812345678", "city": "杭州", "category_intent": "both", "privacy_consent": True, "items": [{"product_id": self.product.id, "sku_id": self.sku.id, "quantity": 2}]}

    def submit(self, data=None, **extra):
        return self.client.post("/api/inquiries/", json.dumps(data or self.payload), content_type="application/json", **extra)

    def test_valid_submission_persists_trusted_snapshot(self):
        self.payload["items"][0]["name"] = "伪造产品名"
        response = self.submit()
        self.assertEqual(response.status_code, 201)
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.category_intent, "both")
        self.assertEqual(inquiry.items[0]["name"], "亚麻窗帘")
        self.assertEqual(inquiry.items[0]["quantity"], 2)

    def test_same_phone_same_day_merges_and_updates_intent(self):
        self.submit()
        self.payload.update(category_intent="rug", room_size="200×300")
        response = self.submit()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Inquiry.objects.count(), 1)
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.duplicate_count, 1)
        self.assertEqual(inquiry.room_size, "200×300")
        self.assertEqual(inquiry.category_intent, "rug")

    def test_ip_limit_three_attempts_in_ten_minutes(self):
        for index in range(3):
            self.payload["phone"] = f"1381234567{index}"
            self.assertEqual(self.submit().status_code, 201)
        self.assertEqual(self.submit().status_code, 429)
        self.assertEqual(Inquiry.objects.count(), 3)

    def test_honeypot_silently_succeeds_without_storage(self):
        self.payload["company"] = "spam"
        self.assertEqual(self.submit().status_code, 201)
        self.assertFalse(Inquiry.objects.exists())

    def test_consent_must_be_true_and_phone_is_validated(self):
        for field, value in [("privacy_consent", False), ("privacy_consent", "false"), ("phone", "23812345678"), ("category_intent", "other")]:
            cache.clear()
            data = {**self.payload, field: value}
            response = self.submit(data)
            self.assertEqual(response.status_code, 400)
            self.assertIn(field, response.json()["errors"])
        self.assertFalse(Inquiry.objects.exists())

    def test_items_reject_invalid_quantity_and_foreign_sku(self):
        for quantity in [0, 100, -1, 1.5, True]:
            cache.clear()
            self.payload["items"][0]["quantity"] = quantity
            self.assertEqual(self.submit().status_code, 400)
        cache.clear()
        self.payload["items"] = [{"product_id": self.product.id, "sku_id": 9999, "quantity": 1}]
        self.assertEqual(self.submit().status_code, 400)
        self.assertFalse(Inquiry.objects.exists())

    def test_today_duplicate_reopens_closed_inquiry(self):
        self.assertEqual(self.submit().status_code, 201)
        Inquiry.objects.update(status="lost")
        self.submit()
        self.assertEqual(Inquiry.objects.get().status, "new")

    def test_followup_without_list_keeps_original_product_snapshot(self):
        self.assertEqual(self.submit().status_code, 201)
        self.payload.update(items=[], message="补充：希望下周沟通")
        self.assertEqual(self.submit().status_code, 200)
        inquiry = Inquiry.objects.get()
        self.assertEqual(len(inquiry.items), 1)
        self.assertEqual(inquiry.items[0]["quantity"], 2)
        self.assertEqual(inquiry.message, "补充：希望下周沟通")

    def test_api_requires_csrf_for_browser_requests(self):
        client = Client(enforce_csrf_checks=True)
        response = client.post("/api/inquiries/", json.dumps(self.payload), content_type="application/json")
        self.assertEqual(response.status_code, 403)

    def test_unpublished_product_cannot_enter_snapshot(self):
        self.product.published = False
        self.product.save()
        self.assertEqual(self.submit().status_code, 400)

    def test_untrusted_forwarded_header_cannot_bypass_ip_limit(self):
        for index in range(3):
            self.assertIn(self.submit(REMOTE_ADDR="10.0.0.9", HTTP_X_REAL_IP=f"1.1.1.{index}").status_code, [200, 201])
        self.assertEqual(self.submit(REMOTE_ADDR="10.0.0.9", HTTP_X_REAL_IP="1.1.1.99").status_code, 429)

    @override_settings(TRUSTED_PROXY_IPS=["127.0.0.1"])
    def test_trusted_proxy_keeps_limits_separate_for_real_visitors(self):
        for index in range(4):
            response = self.submit(REMOTE_ADDR="127.0.0.1", HTTP_X_REAL_IP=f"10.0.0.{index+1}")
            self.assertIn(response.status_code, [200, 201])

class CatalogApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.c = Category.objects.create(name="窗帘", slug="curtains", line="curtain")
        cls.r = Category.objects.create(name="地毯", slug="rugs", line="rug")
        cls.curtain = Product.objects.create(name="亚麻", slug="linen", category=cls.c, line="curtain", est_price="6600")
        cls.rug = Product.objects.create(name="羊毛", slug="wool", category=cls.r, line="rug", est_price="5800")
        Product.objects.create(name="未发布", slug="draft", category=cls.r, line="rug", published=False)
        cls.look = Look.objects.create(name="静客厅", slug="quiet", curtain=cls.curtain, rug=cls.rug, est_price_total="12000")
        Article.objects.create(title="养护", slug="care", body="定期吸尘", column="地毯养护")

    def test_readonly_products_filter_by_line(self):
        response = self.client.get("/api/products/?line=rug")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(response.json()["results"][0]["line"], "rug")
        self.assertEqual(self.client.post("/api/products/", {}).status_code, 405)

    def test_published_looks_and_articles_have_readonly_api(self):
        for url in ["/api/looks/", "/api/articles/"]:
            self.assertEqual(self.client.get(url).status_code, 200)
            self.assertEqual(self.client.post(url, {}).status_code, 405)

    def test_hidden_product_hides_its_look(self):
        self.rug.published = False
        self.rug.save()
        response = self.client.get("/api/looks/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 0)

    def test_sitemap_excludes_unpublished_product(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/curtains/")
        self.assertContains(response, "/rugs/")
        self.assertNotContains(response, "/products/draft/")

    def test_inquiries_cannot_be_read_anonymously(self):
        self.assertEqual(self.client.get("/api/inquiries/").status_code, 405)
