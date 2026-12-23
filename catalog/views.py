import json
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import F, Q, Prefetch
from django.http import JsonResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.decorators.vary import vary_on_headers
from .api import published_looks
from .forms import InquiryForm
from .models import Product, Category, Look, CaseProject, Article, Qualification, HeroSlide, SiteConfig
from .services import submit_inquiry, RateLimitError
from .images import image_srcset

def products_query():
    return Product.objects.filter(published=True).select_related("category").prefetch_related("images", "skus")

def articles_query():
    return Article.objects.filter(published=True, published_at__lte=timezone.now())

def render_page(request, template, title="", status=200, **context):
    site = SiteConfig.get_solo()
    canonical = request.build_absolute_uri(request.path)
    context.setdefault("structured_data", {"@context": "https://schema.org", "@type": "WebPage", "name": title or site.seo_title, "url": canonical})
    context["structured_data_json"] = json.dumps(context["structured_data"], ensure_ascii=False).replace("<", "\\u003C").replace(">", "\\u003E").replace("&", "\\u0026")
    return render(request, f"catalog/{template}.html", {
        "site": site, "page_title": f"{title}｜{site.site_name}" if title else site.seo_title,
        "meta_description": context.pop("meta_description", site.seo_description), "canonical_url": canonical,
        "inquiry_form": context.pop("inquiry_form", InquiryForm()), "initial_intent": context.pop("initial_intent", "curtain"), **context,
    }, status=status)

def home(request):
    products = products_query().filter(is_home=True)
    site = SiteConfig.get_solo()
    slides = list(HeroSlide.objects.filter(is_active=True))
    category_images = {line: Category.objects.filter(line=line, published=True).exclude(image="").first() for line in ("curtain", "rug")}
    return render_page(request, "home",
        curtains=products.filter(line="curtain")[:3], rugs=products.filter(line="rug")[:3],
        featured_product=products.filter(line="curtain").first(), looks=published_looks().filter(is_home=True)[:3],
        cases=CaseProject.objects.filter(published=True)[:3], articles=articles_query()[:3],
        hero_slides=slides if site.show_hero_slides else [],
        hero_slide_data=[{"image": slide.image.url, "title": slide.title, "link": slide.link, "srcset": image_srcset(slide.image)} for slide in slides] if site.show_hero_slides else [],
        hero_image_url=slides[0].image.url if slides else static("catalog/demo/living.webp"),
        hero_image_alt=slides[0].title if slides else "明亮客厅中窗帘与手工地毯的整体搭配（示例）",
        hero_image_srcset=image_srcset(slides[0].image) if slides else ", ".join(f"{static('catalog/demo/living-' + str(size) + '.webp')} {size}w" for size in (300, 768, 1200)) + f", {static('catalog/demo/living.webp')} 1600w",
        category_curtain_image=category_images["curtain"].image.url if category_images["curtain"] else static("catalog/demo/curtain.webp"),
        category_rug_image=category_images["rug"].image.url if category_images["rug"] else static("catalog/demo/rug.webp"),
        structured_data={"@context": "https://schema.org", "@type": "Organization", "name": site.site_name,
                         "url": request.build_absolute_uri("/"), "description": site.company_intro,
                         **({"telephone": site.phone} if site.phone_configured else {})})

FILTERS = {
    "curtain": [("material", "材质", ["雪尼尔", "棉麻", "真丝", "绒布", "纱", "百叶"]),
                ("style", "风格", ["现代简约", "北欧", "新中式", "轻奢"]),
                ("function", "功能", ["遮光", "隔热", "阻燃", "隔音"]),
                ("space", "适用空间", ["卧室", "客厅", "办公", "酒店"])],
    "rug": [("craft", "工艺", ["手工簇绒", "平织", "机织", "方块毯"]),
            ("material", "材质", ["羊毛", "剑麻", "丝羊绒", "丙纶", "黄麻"]),
            ("pile_height", "绒高", ["短绒≤6mm", "中绒8-12mm", "长绒≥15mm"]),
            ("space", "适用空间", ["客厅", "卧室", "办公", "走廊"]),
            ("features", "特性", ["宠物友好", "易清洁", "防滑底", "静音"])],
}

@vary_on_headers("X-Requested-With")
def product_list(request, line, category_slug=None):
    products = products_query().filter(line=line)
    category = get_object_or_404(Category, slug=category_slug, line=line, published=True) if category_slug else None
    if category:
        products = products.filter(category=category)
    filters = {key: request.GET.get(key, "")[:120] for key, _, _ in FILTERS[line]}
    for key, value in filters.items():
        if value:
            products = products.filter(**{f"{key}__icontains": value})
    sort = request.GET.get("sort", "recommended")
    products = products.order_by({"new": "-created_at", "price": "est_price", "price_desc": "-est_price"}.get(sort, "order"), "id")
    count = products.count()
    page = Paginator(products, 24).get_page(request.GET.get("page"))
    title = category.name if category else ("高定窗帘" if line == "curtain" else "手工地毯")
    context = {"line": line, "line_name": title, "products": page, "categories": Category.objects.filter(line=line, published=True),
        "active_category": category, "filter_groups": [{"key": key, "label": label, "options": options} for key, label, options in FILTERS[line]],
        "filters": {**filters, "sort": sort}, "result_count": count}
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        html = render_to_string("catalog/includes/product_grid.html", {**context, "site": SiteConfig.get_solo()}, request=request)
        return JsonResponse({"html": html, "count": count, "title": title})
    return render_page(request, "product_list", category.seo_title if category and category.seo_title else title, **context,
                       meta_description=category.seo_description if category and category.seo_description else (SiteConfig.get_solo().curtain_intro if line == "curtain" else SiteConfig.get_solo().rug_intro))

def product_detail(request, slug):
    product = get_object_or_404(products_query(), slug=slug)
    Product.objects.filter(pk=product.pk).update(views=F("views") + 1)
    skus = product.skus.all()
    structured = {"@context": "https://schema.org", "@type": "Product", "name": product.name,
                  "description": product.summary, "image": request.build_absolute_uri(product.image_url),
                  "url": request.build_absolute_uri(product.get_absolute_url())}
    if product.price_mode == "est":
        structured["offers"] = {"@type": "Offer", "priceCurrency": "CNY", "price": str(product.est_price),
            "availability": "https://schema.org/PreOrder", "url": request.build_absolute_uri(product.get_absolute_url()),
            "description": product.price_basis + "；预估价，量尺后确认"}
    return render_page(request, "product_detail", product.seo_title or product.name, product=product, skus=skus,
        sku_data=[{"id": sku.pk, "spec_name": sku.spec_name, "size_label": sku.size_label, "price": str(sku.price)} for sku in skus],
        related_products=products_query().filter(line=product.line).exclude(pk=product.pk)[:3],
        initial_intent=product.line, structured_data=structured, meta_description=product.seo_description or product.summary)

def looks(request):
    return render_page(request, "looks", "一屋一配", looks=Paginator(published_looks(), 24).get_page(request.GET.get("page")))

def look_detail(request, slug):
    look = get_object_or_404(published_looks(), slug=slug)
    return render_page(request, "look_detail", look.name, look=look,
        look_products=products_query().filter(pk__in=[look.curtain_id, look.rug_id]),
        related_looks=published_looks().exclude(pk=look.pk)[:3], initial_intent="both",
        structured_data={"@context": "https://schema.org", "@type": "CollectionPage", "name": look.name,
                         "description": look.intro, "url": request.build_absolute_uri(look.get_absolute_url())})

def cases(request):
    projects = CaseProject.objects.filter(published=True)
    if request.GET.get("scene"):
        projects = projects.filter(scene=request.GET["scene"][:20])
    line = request.GET.get("line")
    if line in ("curtain", "rug", "both"):
        projects = [case for case in projects if (set(case.lines) >= {"curtain", "rug"} if line == "both" else line in case.lines)]
    return render_page(request, "cases", "空间案例", cases=Paginator(projects, 24).get_page(request.GET.get("page")))

def case_detail(request, slug):
    case = get_object_or_404(CaseProject.objects.filter(published=True).prefetch_related(Prefetch("products", queryset=products_query())), slug=slug)
    return render_page(request, "case_detail", case.title, case=case,
                       related_cases=CaseProject.objects.filter(published=True, scene=case.scene).exclude(pk=case.pk)[:3])

def news(request):
    articles = articles_query()
    if request.GET.get("column"):
        articles = articles.filter(column=request.GET["column"][:20])
    return render_page(request, "news", "新闻与知识", articles=Paginator(articles, 24).get_page(request.GET.get("page")), columns=["面料知识", "地毯养护", "行业资讯", "公司动态"])

def article_detail(request, slug):
    article = get_object_or_404(articles_query().prefetch_related(
        Prefetch("products", queryset=products_query()), Prefetch("looks", queryset=published_looks())), slug=slug)
    return render_page(request, "article_detail", article.title, article=article,
        related_articles=articles_query().filter(column=article.column).exclude(pk=article.pk)[:3],
        structured_data={"@context": "https://schema.org", "@type": "Article", "headline": article.title,
                         "datePublished": article.published_at.isoformat(), "image": request.build_absolute_uri(article.image_url),
                         "author": {"@type": "Organization", "name": SiteConfig.get_solo().site_name}})

def content_page(request, page):
    titles = {"process": "定制流程", "about": "关于我们", "qualifications": "资质荣誉", "contact": "联系我们", "privacy": "隐私政策", "wishlist": "我的意向清单", "success": "已收到您的意向"}
    context = {}
    intent = request.GET.get("intent", "curtain")
    if intent not in {"curtain", "rug", "both"}:
        intent = "curtain"
    if page == "qualifications":
        context["qualifications"] = Qualification.objects.all()
    return render_page(request, page, titles[page], initial_intent=intent, **context)

def search(request):
    query = request.GET.get("q", "").strip()[:100]
    return render_page(request, "search", "站内搜索", query=query,
        products=products_query().filter(Q(name__icontains=query) | Q(material__icontains=query))[:24] if query else [],
        looks=published_looks().filter(name__icontains=query)[:24] if query else [],
        cases=CaseProject.objects.filter(published=True, title__icontains=query)[:24] if query else [],
        articles=articles_query().filter(Q(title__icontains=query) | Q(body__icontains=query))[:24] if query else [])

@require_POST
def inquiry_submit(request):
    try:
        submit_inquiry(request.POST, request)
    except ValidationError as exc:
        form = InquiryForm(request.POST)
        form.is_valid()
        for field, errors in exc.message_dict.items():
            if field not in form.errors:
                form.add_error(field if field in form.fields else None, errors)
        return render_page(request, "contact", "请完善联系信息", inquiry_form=form, status=400)
    except RateLimitError as exc:
        form = InquiryForm(request.POST)
        form.is_valid()
        form.add_error(None, str(exc))
        return render_page(request, "contact", "提交较频繁", inquiry_form=form, status=429)
    return redirect("inquiry_success")

def robots(request):
    return HttpResponse("User-agent: *\nDisallow: /admin/\nDisallow: /api/\nDisallow: /inquiries/\nSitemap: " + request.build_absolute_uri("/sitemap.xml") + "\n", content_type="text/plain")
