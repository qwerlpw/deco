from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Product, Look, CaseProject, Article, Category
from .api import published_looks
from .views import articles_query

class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7
    def items(self):
        return ["home", "curtains", "rugs", "looks", "cases", "news", "process", "about", "qualifications", "contact", "privacy"]
    def location(self, item):
        return reverse(item)

class ProductSitemap(Sitemap):
    def items(self):
        return Product.objects.filter(published=True)

class CategorySitemap(Sitemap):
    def items(self):
        return Category.objects.filter(published=True)

class LookSitemap(Sitemap):
    def items(self):
        return published_looks()

class CaseSitemap(Sitemap):
    def items(self):
        return CaseProject.objects.filter(published=True)

class ArticleSitemap(Sitemap):
    def items(self):
        return articles_query()

sitemaps = {"static": StaticSitemap, "categories": CategorySitemap, "products": ProductSitemap, "looks": LookSitemap, "cases": CaseSitemap, "articles": ArticleSitemap}
