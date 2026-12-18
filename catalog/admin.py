from io import BytesIO

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, HttpResponseBadRequest, HttpResponseNotAllowed
from django.shortcuts import redirect
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .images import optimize_upload
from .models import (
    Article, CaseProject, Category, HeroSlide, Inquiry, Look, Product,
    ProductImage, Qualification, SiteConfig, Sku,
)


class RichTextWidget(forms.Textarea):
    class Media:
        js = ("catalog/admin/richtext.js",)
        css = {"all": ("catalog/admin/admin.css",)}

    def __init__(self, attrs=None):
        super().__init__({**(attrs or {}), "class": "admin-richtext", "rows": 18})


def richtext_widget():
    return RichTextWidget()


class OptimizedImageAdmin(admin.ModelAdmin):
    image_fields = ()

    def save_model(self, request, obj, form, change):
        for name in self.image_fields:
            image = getattr(obj, name, None)
            if image and not image._committed:
                optimize_upload(image)
        super().save_model(request, obj, form, change)


class PublishActionsMixin:
    """为带 `published` 字段的模型提供批量上架/下架 action，免去逐行勾选。"""

    @admin.action(description="上架所选（置为已发布）", permissions=["change"])
    def publish_selected(self, request, queryset):
        total = queryset.count()
        updated = queryset.filter(published=False).update(published=True)
        skipped = total - updated
        note = f"，{skipped} 个已是上架状态" if skipped else ""
        self.message_user(request, f"已上架 {updated} 个{note}。", messages.SUCCESS)

    @admin.action(description="下架所选（取消发布，前台立即隐藏）", permissions=["change"])
    def unpublish_selected(self, request, queryset):
        total = queryset.count()
        updated = queryset.filter(published=True).update(published=False)
        skipped = total - updated
        note = f"，{skipped} 个已是下架状态" if skipped else ""
        self.message_user(request, f"已下架 {updated} 个，前台不再展示{note}。", messages.WARNING)


class ProductImageInline(admin.StackedInline):
    model = ProductImage
    extra = 0
    fields = ("sort_handle", "image_preview", "image", "order", "is_cover")
    readonly_fields = ("sort_handle", "image_preview")

    @admin.display(description="拖动排序")
    def sort_handle(self, obj):
        return format_html('<button type="button" class="image-drag-handle" aria-label="拖动调整图片顺序">{}</button>', "↕")

    @admin.display(description="预览")
    def image_preview(self, obj):
        if not obj.pk or not obj.image:
            return "保存后显示"
        return format_html('<img src="{}" alt="" width="96" height="64" style="object-fit:cover;border-radius:6px">', obj.image.url)

    class Media:
        js = ("catalog/admin/product-image-order.js",)
        css = {"all": ("catalog/admin/admin.css",)}


class SkuInline(admin.TabularInline):
    model = Sku
    extra = 0
    fields = ("spec_name", "size_label", "code", "price", "moq")


@admin.register(Category)
class CategoryAdmin(PublishActionsMixin, OptimizedImageAdmin):
    image_fields = ("image",)
    list_display = ("name", "line", "parent", "published", "order", "slug")
    list_filter = ("line", "published")
    list_editable = ("published", "order")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("line", "order", "id")
    actions = ("publish_selected", "unpublish_selected")
    fields = ("name", "slug", "line", "parent", "image", "order", "published", "seo_title", "seo_description")


@admin.register(Product)
class ProductAdmin(PublishActionsMixin, OptimizedImageAdmin):
    change_list_template = "admin/catalog/product/change_list.html"
    change_form_template = "admin/catalog/product/change_form.html"
    list_display = ("product_identity", "line", "price_display", "is_home", "is_new", "published", "order")
    actions = ("publish_selected", "unpublish_selected")
    list_filter = ("line", "category", "price_mode", "published", "is_home", "is_new")
    search_fields = ("name", "slug", "material", "style", "craft", "features")
    list_editable = ("is_home", "is_new", "published", "order")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("line", "order", "id")
    inlines = (ProductImageInline, SkuInline)
    fieldsets = (
        ("基本信息", {"fields": ("name", "slug", "line", "category", "summary", "detail")}),
        ("通用筛选字段", {"fields": ("material", "space")}),
        ("窗帘专属字段", {"classes": ("product-line-fields",), "fields": ("style", "function")}),
        ("地毯筛选字段", {"classes": ("product-line-fields",), "fields": ("craft", "pile_height", "features", "size_options")}),
        ("定价口径", {"fields": ("price_mode", "est_price", "est_basis", "est_unit", "price_range_text")}),
        ("产品参数", {"fields": ("parameters", "demo_image")}),
        ("发布与排序", {"fields": ("is_home", "is_new", "published", "order")}),
        ("搜索摘要", {"classes": ("collapse",), "fields": ("seo_title", "seo_description")}),
    )

    class Media:
        js = ("catalog/admin/product-fields.js",)
        css = {"all": ("catalog/admin/admin.css",)}

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("category").prefetch_related("images")

    @admin.display(description="产品", ordering="name")
    def product_identity(self, obj):
        return format_html(
            '<span class="deco-product-identity"><img src="{}" alt="" width="56" height="56" loading="lazy">'
            '<span><strong>{}</strong><small>{}</small></span></span>',
            obj.image_url, obj.name, obj.category.name,
        )

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "detail":
            kwargs["widget"] = richtext_widget()
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        line = request.GET.get("line", initial.get("line", "curtain"))
        if line in {"curtain", "rug"}:
            initial.setdefault("line", line)
            initial.setdefault("est_basis", "按 3.2m 标准大窗估算" if line == "curtain" else "按 200×300cm 常规尺寸估算")
            initial.setdefault("est_unit", "整窗" if line == "curtain" else "200×300cm")
        return initial

    @admin.display(description="预估价格", ordering="est_price")
    def price_display(self, obj):
        return f"{obj.price_display} / {obj.price_unit}"


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("product", "image_preview", "order", "is_cover")
    list_filter = ("is_cover", "product__line")
    search_fields = ("product__name",)
    list_editable = ("order", "is_cover")
    fields = ("product", "image", "order", "is_cover")
    readonly_fields = ()

    @admin.display(description="图片")
    def image_preview(self, obj):
        return format_html('<img src="{}" alt="" width="96" height="64" style="object-fit:cover;border-radius:6px">', obj.image.url) if obj.image else "—"


@admin.register(Sku)
class SkuAdmin(admin.ModelAdmin):
    list_display = ("code", "product", "spec_name", "size_label", "price", "moq")
    list_filter = ("product__line",)
    search_fields = ("code", "spec_name", "product__name")
    autocomplete_fields = ("product",)


@admin.register(Look)
class LookAdmin(PublishActionsMixin, OptimizedImageAdmin):
    image_fields = ("cover",)
    list_display = ("name", "scene", "curtain", "rug", "est_price_total", "is_home", "published", "order")
    actions = ("publish_selected", "unpublish_selected")
    list_filter = ("scene", "is_home", "published")
    search_fields = ("name", "slug", "scene")
    list_editable = ("is_home", "published", "order")
    prepopulated_fields = {"slug": ("name",)}
    exclude = ("products",)
    fieldsets = (
        ("搭配方案", {"fields": ("name", "slug", "scene", "intro", "cover", "demo_image")}),
        ("所含单品、色样与整套预估", {"fields": ("curtain", "rug", "curtain_color", "rug_color", "est_price_total")}),
        ("发布与排序", {"fields": ("is_home", "published", "order")}),
    )
    filter_horizontal = ()

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.products.set((form.instance.curtain, form.instance.rug))


@admin.register(CaseProject)
class CaseProjectAdmin(PublishActionsMixin, OptimizedImageAdmin):
    image_fields = ("cover",)
    list_display = ("title", "scene", "city", "lines", "published", "order")
    actions = ("publish_selected", "unpublish_selected")
    list_filter = ("scene", "published")
    search_fields = ("title", "city", "scale")
    list_editable = ("published", "order")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("products",)
    fieldsets = (
        ("案例信息", {"fields": ("title", "slug", "scene", "city", "scale", "intro")}),
        ("案例图片", {"fields": ("cover", "demo_image", "images")}),
        ("涉及品类与产品", {"fields": ("lines", "products")}),
        ("发布与排序", {"fields": ("published", "order")}),
    )


@admin.register(Article)
class ArticleAdmin(PublishActionsMixin, OptimizedImageAdmin):
    image_fields = ("cover",)
    list_display = ("title", "column", "is_top", "published", "published_at")
    actions = ("publish_selected", "unpublish_selected")
    list_filter = ("column", "is_top", "published")
    search_fields = ("title", "body")
    list_editable = ("is_top", "published")
    prepopulated_fields = {"slug": ("title",)}
    filter_horizontal = ("products", "looks")
    fields = ("title", "slug", "column", "body", "cover", "demo_image", "is_top", "published", "published_at", "products", "looks")

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "body":
            kwargs["widget"] = richtext_widget()
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(SiteConfig)
class SiteConfigAdmin(OptimizedImageAdmin):
    image_fields = ("wechat_qr",)
    list_display = ("site_name", "phone", "phone_configured")
    readonly_fields = ("id",)

    def get_fieldsets(self, request, obj=None):
        fields = tuple(field.name for field in SiteConfig._meta.fields if field.name != "id")
        return (("站点与联系信息", {"fields": fields}),)

    def has_add_permission(self, request):
        return not SiteConfig.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HeroSlide)
class HeroSlideAdmin(OptimizedImageAdmin):
    image_fields = ("image",)
    list_display = ("title", "link", "order", "is_active")
    list_editable = ("order", "is_active")
    search_fields = ("title", "link")


@admin.register(Qualification)
class QualificationAdmin(OptimizedImageAdmin):
    image_fields = ("image",)
    list_display = ("name", "cert_no", "issuer", "order", "image_preview")
    search_fields = ("name", "cert_no", "issuer")
    list_editable = ("order",)

    @admin.display(description="证书图")
    def image_preview(self, obj):
        return format_html('<img src="{}" alt="" width="88" height="60" style="object-fit:contain">', obj.image.url) if obj.image else "—"


class CityListFilter(admin.SimpleListFilter):
    title = "城市"
    parameter_name = "city"

    def lookups(self, request, model_admin):
        return [(city, city) for city in Inquiry.objects.order_by("city").values_list("city", flat=True).distinct() if city]

    def queryset(self, request, queryset):
        return queryset.filter(city=self.value()) if self.value() else queryset


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    change_list_template = "admin/catalog/inquiry/change_list.html"
    change_form_template = "admin/catalog/inquiry/change_form.html"
    list_display = ("contact_name_display", "phone", "city", "intent_display", "status_display", "duplicate_display", "created_at", "status_actions")
    list_filter = ("status", "category_intent", CityListFilter)
    date_hierarchy = "created_at"
    search_fields = ("contact_name", "phone", "city", "message")
    ordering = ("-updated_at",)
    list_per_page = 50
    actions = ("export_inquiries",)
    readonly_fields = tuple(field.name for field in Inquiry._meta.fields)
    fieldsets = (
        ("联系人", {"fields": ("contact_name", "phone", "city", "category_intent", "window_size", "room_size")}),
        ("需求与产品清单", {"fields": ("message", "items", "source")}),
        ("询盘状态", {"fields": ("status", "duplicate_count", "created_at", "updated_at", "submitted_on")}),
    )

    class Media:
        js = ("catalog/admin/inquiry-actions.js",)
        css = {"all": ("catalog/admin/admin.css",)}

    def has_add_permission(self, request):
        return False

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        if request.method == "POST":
            # Only transition_view may write status; a readonly form can still save a stale model.
            raise PermissionDenied
        obj = self.get_object(request, object_id) if object_id and self.has_change_permission(request) else None
        status_actions = self.status_actions(obj) if obj and self.has_change_permission(request, obj) else ""
        extra_context = {**(extra_context or {}), "inquiry_status_actions": status_actions, "show_save": False,
                         "show_save_and_continue": False, "show_save_and_add_another": False}
        return super().changeform_view(request, object_id, form_url, extra_context)

    def get_list_display(self, request):
        fields = super().get_list_display(request)
        return fields if self.has_change_permission(request) else tuple(field for field in fields if field != "status_actions")

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser or (request.user.has_perm("catalog.delete_inquiry") and request.user.groups.filter(name="超级管理员").exists())

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not self.has_export_permission(request):
            actions.pop("export_inquiries", None)
        return actions

    @staticmethod
    def has_export_permission(request):
        return request.user.is_superuser or request.user.groups.filter(name__in=("销售", "超级管理员")).exists()

    @admin.display(description="称呼", ordering="contact_name")
    def contact_name_display(self, obj):
        return format_html("<strong>{}</strong>", obj.contact_name) if obj.status == "new" else obj.contact_name

    @admin.display(description="品类意向", ordering="category_intent")
    def intent_display(self, obj):
        label = obj.get_category_intent_display()
        return format_html('<span class="inquiry-intent inquiry-intent-both">{}</span>', label) if obj.category_intent == "both" else label

    @admin.display(description="状态", ordering="status")
    def status_display(self, obj):
        label = obj.get_status_display()
        color = {"new": "#b42318", "contacted": "#315f7d", "won": "#28744b", "lost": "#68736d"}.get(obj.status, "#68736d")
        return format_html('<strong style="color:{}">{}</strong>', color, label) if obj.status == "new" else format_html('<span style="color:{}">{}</span>', color, label)

    @admin.display(description="当日重复", ordering="duplicate_count")
    def duplicate_display(self, obj):
        value = obj.duplicate_count
        return format_html('<strong class="inquiry-duplicate">{}</strong>', value) if value >= 2 else value

    @admin.display(description="状态操作")
    def status_actions(self, obj):
        choices = {"new": (("contacted", "标记已联系"),), "contacted": (("won", "标记已成交"), ("lost", "标记已关闭"))}.get(obj.status, ())
        buttons = []
        for target, label in choices:
            url = reverse(f"{self.admin_site.name}:catalog_inquiry_transition", args=(obj.pk, target))
            buttons.append(format_html('<button type="button" class="button inquiry-transition" data-transition-url="{}">{}</button>', url, label))
        return format_html("{}", format_html_join(" ", "{}", ((button,) for button in buttons))) if buttons else "—"

    def get_urls(self):
        info = (self.opts.app_label, self.opts.model_name)
        custom = [path("<path:object_id>/transition/<str:target>/", self.admin_site.admin_view(self.transition_view), name="%s_%s_transition" % info)]
        return custom + super().get_urls()

    def transition_view(self, request, object_id, target):
        if request.method != "POST":
            return HttpResponseNotAllowed(("POST",))
        obj = self.get_object(request, object_id)
        if obj is None:
            raise Http404
        if not self.has_change_permission(request, obj):
            raise PermissionDenied
        allowed = {"new": {"contacted"}, "contacted": {"won", "lost"}}
        if target not in allowed.get(obj.status, set()):
            return HttpResponseBadRequest("此状态不能执行该操作。")
        changed = Inquiry.objects.filter(pk=obj.pk, status=obj.status).update(status=target, updated_at=timezone.now())
        if not changed:
            return HttpResponseBadRequest("状态已更新，请刷新后再试。")
        obj.status = target
        self.message_user(request, f"已将询盘状态更新为{obj.get_status_display()}。", messages.SUCCESS)
        return redirect(reverse(f"{self.admin_site.name}:catalog_inquiry_changelist"))

    @admin.action(description="导出所选询盘 Excel（手机号含操作人与时间水印）")
    def export_inquiries(self, request, queryset):
        if not self.has_export_permission(request):
            raise PermissionDenied
        exported_at = timezone.localtime()
        stamp = f"（导出人：{request.user.get_username()}；导出时间：{exported_at:%Y-%m-%d %H:%M:%S}）"
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "询盘"
        headers = ("首次提交", "称呼", "手机号（含导出水印）", "城市", "品类意向", "窗户尺寸", "房间尺寸", "备注", "产品清单", "状态", "当日重复", "来源")
        sheet.append(headers)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="315D50")
        for inquiry in queryset.order_by("-created_at"):
            items = "；".join(str(item.get("name", "产品")) for item in inquiry.items if isinstance(item, dict))
            sheet.append((
                timezone.localtime(inquiry.created_at).strftime("%Y-%m-%d %H:%M:%S"),
                inquiry.contact_name,
                inquiry.phone + stamp,
                inquiry.city,
                inquiry.get_category_intent_display(),
                inquiry.window_size,
                inquiry.room_size,
                inquiry.message,
                items,
                inquiry.get_status_display(),
                inquiry.duplicate_count,
                inquiry.source,
            ))
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"
        for column, width in {"A": 20, "B": 14, "C": 58, "D": 16, "E": 16, "F": 18, "G": 18, "H": 40, "I": 30, "J": 14, "K": 12, "L": 12}.items():
            sheet.column_dimensions[column].width = width
        content = BytesIO()
        workbook.save(content)
        filename = f"inquiries-{exported_at:%Y%m%d-%H%M%S}.xlsx"
        response = HttpResponse(content.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


_admin_each_context = admin.site.each_context


def _each_context_with_inquiry_badge(request):
    context = _admin_each_context(request)
    context.update(deco_nav_groups=[], deco_stats=[], deco_section_description="管理网站内容与客户咨询，处理日常工作。", unread_inquiry_count=0)
    if not context["has_permission"]:
        return context

    models = {(app["app_label"], model["object_name"]): model
              for app in context["available_apps"] for model in app["models"]}
    index_url = reverse(f"{admin.site.name}:index")
    context["deco_nav_groups"].append({"title": "工作台", "links": [
        {"label": "工作台首页", "url": index_url, "active": request.path == index_url},
    ]})
    for title, app_label, names in (
        ("内容管理", "catalog", ("Product", "Category", "Look", "CaseProject", "Article", "ProductImage", "Sku")),
        ("询盘管理", "catalog", ("Inquiry",)),
        ("站点设置", "catalog", ("SiteConfig", "HeroSlide", "Qualification")),
        ("权限管理", "auth", ("User", "Group")),
    ):
        links = []
        for name in names:
            model = models.get((app_label, name), {})
            url = model.get("admin_url") or model.get("add_url")
            if url:
                links.append({"label": model["name"], "url": url, "active": request.path.startswith(url)})
        if links:
            context["deco_nav_groups"].append({"title": title, "links": links})

    page = getattr(request.resolver_match, "url_name", "") or ""
    if page.startswith("catalog_product_"):
        context["deco_section_description"] = "维护产品资料、图片与规格，管理发布状态和首页推荐。"
    elif page.startswith("catalog_inquiry_"):
        context["deco_section_description"] = "查看客户需求，通过状态操作记录联系与成交结果。"

    product_url = models.get(("catalog", "Product"), {}).get("admin_url")
    inquiry_url = models.get(("catalog", "Inquiry"), {}).get("admin_url")
    if product_url and page in ("index", "catalog_product_changelist"):
        counts = Product.objects.aggregate(total=Count("pk"), published_count=Count("pk", filter=Q(published=True)),
                                           draft=Count("pk", filter=Q(published=False)), home=Count("pk", filter=Q(is_home=True)))
        for label, key, query, note in (
            ("产品总数", "total", "", "全部产品资料"),
            ("已发布产品", "published_count", "?published__exact=1", "已上架产品"),
            ("待发布产品", "draft", "?published__exact=0", "未发布产品"),
            ("首页推荐", "home", "?is_home__exact=1", "已勾选首页推荐"),
        ):
            context["deco_stats"].append({"label": label, "value": counts[key], "url": product_url + query, "note": note})
    if inquiry_url:
        if page in ("index", "catalog_inquiry_changelist"):
            counts = Inquiry.objects.aggregate(total=Count("pk"), unread=Count("pk", filter=Q(status="new")),
                                               contacted=Count("pk", filter=Q(status="contacted")), won=Count("pk", filter=Q(status="won")))
            context["unread_inquiry_count"] = counts["unread"]
            for label, key, query, note in (
                ("询盘总数", "total", "", "全部客户询盘"),
                ("未读询盘", "unread", "?status__exact=new", "等待首次联系"),
                ("已联系", "contacted", "?status__exact=contacted", "已联系的客户"),
                ("已成交", "won", "?status__exact=won", "已标记成交"),
            ):
                context["deco_stats"].append({"label": label, "value": counts[key], "url": inquiry_url + query, "note": note})
        else:
            context["unread_inquiry_count"] = Inquiry.objects.filter(status="new").count()
    return context


admin.site.each_context = _each_context_with_inquiry_badge
