from decimal import Decimal

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import (
    Article, CaseProject, Category, HeroSlide, Inquiry, Look, Product,
    ProductImage, Qualification, SiteConfig, Sku,
)


CONTENT_MODELS = (
    Category, Product, ProductImage, Sku, Look, CaseProject, Article,
    Qualification, HeroSlide, SiteConfig,
)

CURTAINS = [
    {"slug": "linen-natural", "name": "亚麻肌理帘（演示）", "category": "finished", "material": "棉麻混纺", "style": "自然简约", "function": "柔光", "space": "客厅、卧室", "price": "6600", "image": "catalog/demo/curtain.webp"},
    {"slug": "chenille-soft", "name": "雾感雪尼尔帘（演示）", "category": "finished", "material": "雪尼尔", "style": "现代轻奢", "function": "遮光、隔音", "space": "卧室、酒店", "price": "7200", "image": "catalog/demo/bedroom.webp"},
    {"slug": "sheer-mist", "name": "云雾透光纱帘（演示）", "category": "finished", "material": "涤纶纱", "style": "轻盈现代", "function": "透光", "space": "客厅、卧室", "price": "3200", "image": "catalog/demo/curtain.webp"},
    {"slug": "velvet-evening", "name": "暮色绒面帘（演示）", "category": "finished", "material": "绒布", "style": "现代简约", "function": "遮光、隔热", "space": "卧室", "price": "8600", "image": "catalog/demo/bedroom.webp"},
    {"slug": "smart-track", "name": "静音轨道帘（演示）", "category": "smart", "material": "混纺面料", "style": "简约", "function": "电动、遮光", "space": "客厅、办公", "price": "9800", "image": "catalog/demo/curtain.webp"},
]

RUGS = [
    {"slug": "wool-cloud", "name": "云栖羊毛簇绒毯（演示）", "category": "tufted", "material": "羊毛", "craft": "手工簇绒", "pile": "中绒8-12mm", "features": "静音、易清洁", "price": "5800", "image": "catalog/demo/rug.webp"},
    {"slug": "silk-river", "name": "流光丝羊绒毯（演示）", "category": "silk-cashmere", "material": "丝羊绒", "craft": "手工簇绒", "pile": "短绒≤6mm", "features": "柔软、静音", "price": "8600", "image": "catalog/demo/living.webp"},
    {"slug": "flat-weave", "name": "原野平织毯（演示）", "category": "flatweave", "material": "羊毛、棉", "craft": "平织", "pile": "长绒≥15mm", "features": "易清洁、防滑底", "price": "4600", "image": "catalog/demo/rug.webp"},
    {"slug": "office-grid", "name": "静音方块毯（演示）", "category": "commercial", "material": "丙纶", "craft": "方块毯", "pile": "短绒≤6mm", "features": "耐用、易清洁", "price": "3900", "image": "catalog/demo/office.webp"},
    {"slug": "jute-texture", "name": "织野黄麻毯（演示）", "category": "flatweave", "material": "黄麻、棉", "craft": "手工编织", "pile": "中绒8-12mm", "features": "自然纹理", "price": "4200", "image": "catalog/demo/rug.webp"},
]

CATEGORY_ROWS = [
    ("finished", "成品帘", "curtain"), ("accessories", "轨道辅料", "curtain"),
    ("smart", "电动智能", "curtain"), ("engineering", "工程定制", "curtain"),
    ("tufted", "手工簇绒", "rug"), ("flatweave", "平织", "rug"),
    ("silk-cashmere", "丝羊绒", "rug"), ("commercial", "商用地毯", "rug"),
]


class Command(BaseCommand):
    help = "创建可重复运行的双品类演示内容与后台角色组。"

    @transaction.atomic
    def handle(self, *args, **options):
        categories = {}
        for order, (slug, name, line) in enumerate(CATEGORY_ROWS):
            category, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={"name": name, "line": line, "order": order},
            )
            categories[slug] = category

        products = {}
        for line, rows in (("curtain", CURTAINS), ("rug", RUGS)):
            for index, row in enumerate(rows):
                defaults = {
                    "name": row["name"],
                    "summary": "演示产品资料，用于后台与页面验收；规格及报价请以正式资料为准。",
                    "detail": "<p>此为演示产品内容，图片、规格和价格用于功能验收，正式上线前请替换为已确认资料。</p><h2>产品说明</h2><p>请根据实际空间、材质样册与测量结果确认配置。</p>",
                    "category": categories[row["category"]],
                    "line": line,
                    "material": row["material"],
                    "style": row.get("style", ""),
                    "function": row.get("function", ""),
                    "space": row.get("space", "客厅、卧室"),
                    "craft": row.get("craft", ""),
                    "pile_height": row.get("pile", ""),
                    "features": row.get("features", ""),
                    "size_options": ["160×230cm", "200×300cm", "300×400cm"] if line == "rug" else [],
                    "parameters": {"内容说明": "演示资料，上线前请核实"},
                    "price_mode": "est",
                    "est_price": Decimal(row["price"]),
                    "est_basis": "按 3.2m 标准大窗估算" if line == "curtain" else "按 200×300cm 常规尺寸估算",
                    "est_unit": "整窗" if line == "curtain" else "200×300cm",
                    "is_home": index < 3,
                    "is_new": index == 0,
                    "published": True,
                    "order": index,
                    "demo_image": row["image"],
                }
                product, _ = Product.objects.update_or_create(slug=row["slug"], defaults=defaults)
                products[row["slug"]] = product
                Sku.objects.update_or_create(
                    code=f"DEMO-{row['slug'].upper()}",
                    defaults={
                        "product": product,
                        "spec_name": "演示规格",
                        "size_label": "200×300cm" if line == "rug" else "标准窗型",
                        "price": Decimal(row["price"]),
                        "moq": 1,
                    },
                )

        Category.objects.filter(slug__in=("linen", "blackout", "sheer", "track", "wool"), product__isnull=True).delete()

        look_rows = [
            ("living-natural-demo", "演示搭配｜客厅自然系", "客厅", "linen-natural", "wool-cloud", "12400"),
            ("bedroom-soft-demo", "演示搭配｜卧室柔和系", "卧室", "chenille-soft", "silk-river", "15800"),
            ("office-calm-demo", "演示搭配｜办公静谧系", "办公", "smart-track", "office-grid", "13700"),
        ]
        looks = {}
        for order, (slug, name, scene, curtain, rug, total) in enumerate(look_rows):
            look, _ = Look.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name, "scene": scene,
                    "curtain": products[curtain], "rug": products[rug],
                    "est_price_total": Decimal(total),
                    "intro": "演示搭配内容，仅用于功能验收；单品配置与整套预估价请以正式方案为准。",
                    "demo_image": "catalog/demo/living.webp" if scene != "办公" else "catalog/demo/office.webp",
                    "is_home": True, "order": order, "published": True,
                },
            )
            look.products.set([products[curtain], products[rug]])
            looks[slug] = look

        case_rows = [
            ("demo-hotel-lobby", "示例案例（虚构演示）｜酒店公共空间", "酒店", "杭州（演示）", "公共区域（演示）", ["curtain", "rug"], "catalog/demo/living.webp"),
            ("demo-office-floor", "示例案例（虚构演示）｜办公空间", "办公", "上海（演示）", "办公区域（演示）", ["curtain", "rug"], "catalog/demo/office.webp"),
            ("demo-home-living", "示例案例（虚构演示）｜居住空间", "家装", "苏州（演示）", "客厅（演示）", ["curtain"], "catalog/demo/bedroom.webp"),
        ]
        for order, (slug, title, scene, city, scale, lines, image) in enumerate(case_rows):
            case, _ = CaseProject.objects.update_or_create(
                slug=slug,
                defaults={
                    "title": title, "scene": scene, "city": city, "scale": scale,
                    "intro": "虚构演示案例，不代表公司真实客户、项目或业绩。",
                    "demo_image": image, "images": [], "lines": lines,
                    "order": order, "published": True,
                },
            )
            case.products.set([products["linen-natural"], products["wool-cloud"]] if len(lines) == 2 else [products["chenille-soft"]])

        article_rows = [
            ("demo-curtain-care", "演示文章｜窗帘日常养护", "面料知识", ["linen-natural"], []),
            ("demo-rug-care", "演示文章｜地毯清洁小贴士", "地毯养护", ["wool-cloud"], []),
            ("demo-soft-furnishing", "演示文章｜从色彩开始做软装搭配", "行业资讯", ["linen-natural", "wool-cloud"], ["living-natural-demo"]),
            ("demo-company-note", "演示文章｜双品类内容展示示例", "公司动态", [], ["bedroom-soft-demo"]),
        ]
        for order, (slug, title, column, product_slugs, look_slugs) in enumerate(article_rows):
            article, _ = Article.objects.update_or_create(
                slug=slug,
                defaults={
                    "title": title, "column": column,
                    "body": "本文为演示内容，不构成产品或服务承诺。\n\n软装方案应结合实际空间、样品与测量结果确认。正式上线前请替换为经确认的资料。",
                    "demo_image": "catalog/demo/detail.webp", "is_top": order == 0,
                    "published": True,
                },
            )
            article.products.set([products[slug] for slug in product_slugs])
            article.looks.set([looks[slug] for slug in look_slugs])

        SiteConfig.get_solo()
        self._seed_groups()
        self.stdout.write(self.style.SUCCESS("已创建或更新 10 个演示产品、3 个搭配、3 个示例案例、4 篇演示文章及后台角色组。"))

    @staticmethod
    def _seed_groups():
        app_permissions = Permission.objects.filter(content_type__app_label="catalog")
        content_permissions = app_permissions.filter(content_type__model__in=[model._meta.model_name for model in CONTENT_MODELS])
        Group.objects.get_or_create(name="超级管理员")
        admin_group = Group.objects.get(name="超级管理员")
        auth_permissions = Permission.objects.filter(
            content_type__app_label="auth",
            content_type__model__in=("user", "group"),
        )
        admin_group.permissions.set(app_permissions | auth_permissions)

        operator, _ = Group.objects.get_or_create(name="内容运营")
        operator.permissions.set(content_permissions)

        sales, _ = Group.objects.get_or_create(name="销售")
        inquiry_type = ContentType.objects.get_for_model(Inquiry)
        sales.permissions.set(Permission.objects.filter(
            content_type=inquiry_type,
            codename__in=("view_inquiry", "change_inquiry"),
        ))
