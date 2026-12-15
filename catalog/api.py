from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import serializers, generics
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Product, Look, Article, SiteConfig
from .services import submit_inquiry, RateLimitError

class ProductSerializer(serializers.ModelSerializer):
    image_url = serializers.CharField(read_only=True)
    price_display = serializers.CharField(read_only=True)
    price_basis = serializers.CharField(read_only=True)
    url = serializers.CharField(source="get_absolute_url", read_only=True)
    class Meta:
        model = Product
        fields = ["id", "name", "slug", "summary", "line", "material", "style", "function", "space", "craft", "pile_height", "features", "size_options", "price_mode", "est_price", "price_basis", "est_unit", "price_display", "image_url", "url", "is_new"]

class ProductListApi(generics.ListAPIView):
    serializer_class = ProductSerializer
    def get_queryset(self):
        products = Product.objects.filter(published=True).select_related("category").prefetch_related("images")
        line = self.request.GET.get("line")
        if line:
            products = products.filter(line=line)
        for key in ("material", "style", "function", "space", "craft", "pile_height", "features"):
            if self.request.GET.get(key):
                products = products.filter(**{f"{key}__icontains": self.request.GET[key]})
        sort = self.request.GET.get("sort")
        return products.order_by({"new": "-created_at", "price": "est_price", "price_desc": "-est_price"}.get(sort, "order"), "id")

class LookSerializer(serializers.ModelSerializer):
    image_url = serializers.CharField(read_only=True)
    class Meta:
        model = Look
        fields = ["id", "name", "slug", "scene", "curtain", "rug", "est_price_total", "intro", "image_url"]

def published_looks():
    return Look.objects.filter(published=True, curtain__published=True, rug__published=True).select_related("curtain", "rug")

class LookListApi(generics.ListAPIView):
    serializer_class = LookSerializer
    def get_queryset(self):
        return published_looks()

class ArticleSerializer(serializers.ModelSerializer):
    image_url = serializers.CharField(read_only=True)
    class Meta:
        model = Article
        fields = ["id", "title", "slug", "body", "column", "published_at", "image_url"]

class ArticleListApi(generics.ListAPIView):
    serializer_class = ArticleSerializer
    def get_queryset(self):
        return Article.objects.filter(published=True, published_at__lte=timezone.now())

@method_decorator(csrf_protect, name="dispatch")
class InquiryApi(APIView):
    def post(self, request):
        if not isinstance(request.data, dict):
            return Response({"errors": {"__all__": ["请提交对象格式的表单。"]}}, status=400)
        try:
            _, created = submit_inquiry(request.data, request, source="api")
        except ValidationError as exc:
            return Response({"errors": exc.message_dict}, status=400)
        except RateLimitError as exc:
            return Response({"errors": {"__all__": [str(exc)]}}, status=429, headers={"Retry-After": "600"})
        return Response({"success": True, "message": SiteConfig.get_solo().success_message}, status=201 if created else 200)
