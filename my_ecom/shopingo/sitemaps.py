from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Category, Product


class StaticViewSitemap(Sitemap):
    priority = 0.6
    changefreq = "weekly"

    def items(self):
        return [
            "home",
            "shop-categories",
            "about",
            "contact",
            "privacy-policy",
            "terms-conditions",
            "refund-policy",
            "faq",
        ]

    def location(self, item):
        return reverse(item)


class CategorySitemap(Sitemap):
    priority = 0.7
    changefreq = "weekly"

    def items(self):
        return Category.objects.all().order_by("id")

    def location(self, obj):
        return reverse("produc_category_view", kwargs={"slug": obj.slug})


class ProductSitemap(Sitemap):
    priority = 0.9
    changefreq = "daily"

    def items(self):
        return Product.objects.all().order_by("-created_at")

    def lastmod(self, obj):
        return obj.created_at

    def location(self, obj):
        return reverse("product-detail", kwargs={"slug": obj.slug})
