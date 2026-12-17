from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from .images import validate_uploaded_image

LINES = [("curtain", "窗帘"), ("rug", "地毯")]
INTENTS = LINES + [("both", "整套都要")]

def default_steps():
    return [
        {"title": "致电沟通", "description": "聊聊空间、风格和预算，也可以先留下意向清单。"},
        {"title": "免费寄样", "description": "在家看看真实的颜色与触感，再做决定。"},
        {"title": "上门量尺", "description": "确认实际尺寸、安装条件与最终报价。"},
        {"title": "定制制作", "description": "制作周期通常为 30–45 天，以确认的方案为准。"},
        {"title": "安装铺装", "description": "窗帘安装与本地地毯铺装，一起完成空间。"},
    ]

def default_commitments():
    return [
        {"title": "±15%", "description": "预估价浮动参考，量尺后确认报价"},
        {"title": "免费寄样", "description": "先看质感，再选适合的那一款"},
        {"title": "45 天", "description": "常规定制交付参考，具体见合同"},
        {"title": "10 年质保", "description": "适用产品与范围以合同约定为准"},
    ]

def default_notifiers():
    return ["null"]

class SiteConfig(models.Model):
    site_name = models.CharField("站点名称", max_length=80, default="DECO 软装")
    tagline = models.CharField("品牌副标题", max_length=120, default="高定窗帘 · 手工地毯")
    phone = models.CharField("联系电话", max_length=40, default="400-000-0000")
    phone_configured = models.BooleanField("真实联系电话已确认", default=False)
    work_hours = models.CharField("工作时间", max_length=100, default="周一至周六 09:00–18:00")
    wechat_qr = models.ImageField("微信二维码", upload_to="site/", blank=True, validators=[validate_uploaded_image])
    address = models.CharField("地址", max_length=250, default="公司地址待配置")
    map_url = models.URLField("地图地址（HTTPS）", blank=True)
    map_embed_url = models.URLField("地图嵌入地址（HTTPS，可选）", blank=True)
    company_image = models.ImageField("厂房 / 公司实拍", upload_to="site/", blank=True, validators=[validate_uploaded_image])
    icp = models.CharField("备案号", max_length=80, blank=True)
    company_intro = models.TextField("公司介绍", default="我们专注高定窗帘与手工地毯，用材质、色彩和比例，为生活空间提供一屋一配的整体软装方案。")
    history = models.JSONField("发展历程", default=list, blank=True)
    hero_title = models.CharField("首页主标题", max_length=120, default="让家的质感，")
    hero_emphasis = models.CharField("首页强调标题", max_length=120, default="从一帘一毯开始。")
    hero_description = models.TextField("首页说明", default="高定窗帘与手工地毯，一起搭配才更出色。从一束光到脚下的温柔，找到属于你的空间表达。")
    primary_cta = models.CharField("电话主按钮", max_length=80, default="电话聊聊我的家")
    secondary_cta = models.CharField("浏览次按钮", max_length=80, default="探索窗帘与地毯")
    success_message = models.TextField("留资成功话术", default="已收到！顾问看到后会尽快与您联系。着急的话，直接电话详谈会更快。")
    inquiry_cta = models.CharField("留资按钮", max_length=120, default="留下我的意向清单")
    contact_title = models.CharField("联系区标题", max_length=120, default="先聊三分钟，还是留下清单？")
    contact_description = models.TextField("联系区说明", default="不用先想好所有细节。告诉我们你的空间与偏好，从一场轻松的沟通开始。")
    inquiry_description = models.TextField("留资说明", default="暂不方便打电话？留下意向清单，我们看到后会尽快联系您。")
    price_disclaimer = models.CharField("价格浮动说明", max_length=200, default="最终以量尺报价为准，通常浮动 ±15% 以内。")
    curtain_intro = models.TextField("窗帘品类导语", default="让光有层次，让家有温度。为每一扇窗，选一份恰到好处的质感。")
    rug_intro = models.TextField("地毯品类导语", default="从脚下开始，铺陈空间的温柔。纹理、色彩与触感，呼应你的生活。")
    curtain_service = models.CharField("窗帘服务口径", max_length=200, default="含轨道、加工及本地安装")
    rug_service = models.CharField("地毯服务口径", max_length=200, default="本地含上门铺装，异地服务与费用另议")
    rug_service_cities = models.JSONField("本地铺装服务城市", default=list, blank=True)
    rug_origin = models.CharField("地毯货源说明", max_length=200, default="精选手工地毯，货源及工艺详情请咨询顾问")
    process_steps = models.JSONField("定制流程", default=default_steps)
    process_title = models.CharField("流程区标题", max_length=120, default="五步，走进理想生活")
    process_description = models.TextField("流程区说明", default="从第一通电话到安装铺装，每一步都有人为你用心。")
    commitments = models.JSONField("承诺带", default=default_commitments)
    notifiers = models.JSONField("通知通道（一期仅 null）", default=default_notifiers, blank=True)
    footer_notice = models.CharField("页脚说明", max_length=250, default="演示内容仅供体验，产品、案例与联系方式请在正式上线前核实。", blank=True)
    show_hero_slides = models.BooleanField("启用 Hero 轮播", default=False)
    show_trust_stats = models.BooleanField("显示信任数字", default=False)
    show_news = models.BooleanField("首页显示新闻", default=False)
    trust_stats = models.JSONField("信任数字", default=list, blank=True)
    seo_title = models.CharField("默认 SEO 标题", max_length=160, default="DECO 软装｜高定窗帘与手工地毯，一屋一配")
    seo_description = models.TextField("默认 SEO 简介", default="探索高定窗帘、手工地毯与整体软装搭配。查看预估价格、空间案例与定制流程，电话咨询或留下意向清单。")

    class Meta:
        verbose_name = verbose_name_plural = "站点配置"

    @classmethod
    def get_solo(cls):
        return cls.objects.get_or_create(pk=1)[0]

    def save(self, *args, **kwargs):
        self.pk = 1
        if self.company_image and not self.company_image._committed:
            from .images import optimize_upload
            optimize_upload(self.company_image)
        super().save(*args, **kwargs)

    def clean(self):
        for field in ("process_steps", "commitments"):
            value = getattr(self, field)
            if not isinstance(value, list) or not value or any(not isinstance(row, dict) or not row.get("title") or not row.get("description") for row in value):
                raise ValidationError({field: "请输入包含 title 和 description 的非空列表。"})
        for field in ("map_url", "map_embed_url"):
            if getattr(self, field) and not getattr(self, field).startswith("https://"):
                raise ValidationError({field: "地图地址必须使用 HTTPS。"})
        if self.notifiers not in ([], ["null"]):
            raise ValidationError({"notifiers": "一期只支持 null 通知通道。"})

    @property
    def phone_href(self):
        return "tel:" + self.phone.replace(" ", "") if self.phone_configured else "/contact/#contact"

    @property
    def wechat_qr_url(self):
        return self.wechat_qr.url if self.wechat_qr else ""

    @property
    def company_image_url(self):
        return self.company_image.url if self.company_image else static("catalog/demo/office.webp")

    def __str__(self):
        return self.site_name

class Category(models.Model):
    name = models.CharField("分类名称", max_length=80)
    slug = models.SlugField("网址标识", unique=True)
    parent = models.ForeignKey("self", blank=True, null=True, on_delete=models.SET_NULL, verbose_name="父分类")
    line = models.CharField("品类", max_length=10, choices=LINES)
    image = models.ImageField("分类图", upload_to="categories/", blank=True, validators=[validate_uploaded_image])
    order = models.PositiveIntegerField("排序", default=0)
    published = models.BooleanField("已发布", default=True)
    seo_title = models.CharField("SEO 标题", max_length=160, blank=True)
    seo_description = models.TextField("SEO 简介", blank=True)
    class Meta:
        ordering = ["order", "id"]
        verbose_name = "分类"
        verbose_name_plural = "分类"
    def __str__(self):
        return self.name
    def get_absolute_url(self):
        return f"/{'curtains' if self.line == 'curtain' else 'rugs'}/{self.slug}/"

class Product(models.Model):
    name = models.CharField("产品名", max_length=120)
    slug = models.SlugField("网址标识", unique=True)
    summary = models.CharField("简介", max_length=300, blank=True)
    detail = models.TextField("详情", blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="分类")
    line = models.CharField("品类", max_length=10, choices=LINES)
    material = models.CharField("材质", max_length=120, blank=True)
    style = models.CharField("风格", max_length=120, blank=True)
    function = models.CharField("功能", max_length=120, blank=True)
    space = models.CharField("适用空间", max_length=120, blank=True)
    craft = models.CharField("工艺", max_length=120, blank=True)
    pile_height = models.CharField("绒高", max_length=120, blank=True)
    features = models.CharField("特性", max_length=200, blank=True)
    size_options = models.JSONField("可选尺寸", default=list, blank=True)
    parameters = models.JSONField("参数表", default=dict, blank=True)
    price_mode = models.CharField("价格模式", max_length=10, choices=[("est", "预估价"), ("range", "区间预估"), ("talk", "面议")], default="est")
    est_price = models.DecimalField("预估价", max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    est_basis = models.CharField("预估基准", max_length=200, blank=True)
    est_unit = models.CharField("计价单位", max_length=80, blank=True)
    price_range_text = models.CharField("区间预估文案", max_length=100, blank=True)
    is_home = models.BooleanField("首页推荐", default=False)
    is_new = models.BooleanField("新品", default=False)
    published = models.BooleanField("已发布", default=True)
    order = models.PositiveIntegerField("排序", default=0)
    views = models.PositiveIntegerField("浏览数", default=0)
    demo_image = models.CharField("演示图静态路径", max_length=200, default="catalog/demo/living.webp")
    seo_title = models.CharField("SEO 标题", max_length=160, blank=True)
    seo_description = models.TextField("SEO 简介", blank=True)
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    class Meta:
        ordering = ["order", "id"]
        verbose_name = "产品"
        verbose_name_plural = "产品"
    def clean(self):
        if self.category_id and self.category.line != self.line:
            raise ValidationError({"category": "分类与产品品类必须相同。"})
        if self.price_mode == "range" and not self.price_range_text:
            raise ValidationError({"price_range_text": "请填写区间预估价格。"})
    @property
    def image_url(self):
        images = list(self.images.all())
        cover = next((image for image in images if image.is_cover), images[0] if images else None)
        return cover.image.url if cover else static(self.demo_image)
    @property
    def image_srcset(self):
        images = list(self.images.all())
        cover = next((image for image in images if image.is_cover), images[0] if images else None)
        return cover.srcset if cover else ", ".join(f"{static(self.demo_image.removesuffix('.webp') + f'-{size}.webp')} {size}w" for size in (300, 768, 1200)) + f", {static(self.demo_image)} 1600w"
    @property
    def price_display(self):
        if self.price_mode == "talk":
            return "电话详询"
        if self.price_mode == "range":
            return self.price_range_text
        return f"¥{self.est_price:,.0f}"
    @property
    def price_heading(self):
        return "预估价" if self.line == "curtain" else "定制预估"
    @property
    def price_basis(self):
        return self.est_basis or ("按 3.2m 标准大窗估算" if self.line == "curtain" else "按 200×300cm 常规尺寸估算")
    @property
    def price_unit(self):
        return self.est_unit or ("整窗" if self.line == "curtain" else "200×300cm")
    @property
    def rendered_detail(self):
        from .richtext import render_richtext
        return render_richtext(self.detail)[0]
    def get_absolute_url(self):
        return reverse("product_detail", args=[self.slug])
    def __str__(self):
        return self.name

class ProductImage(models.Model):
    product = models.ForeignKey(Product, related_name="images", on_delete=models.CASCADE)
    image = models.ImageField("图片", upload_to="products/", validators=[validate_uploaded_image])
    order = models.PositiveIntegerField("排序", default=0)
    is_cover = models.BooleanField("封面", default=False)
    class Meta:
        ordering = ["order", "id"]
        verbose_name = "产品图"
        verbose_name_plural = "产品图"
    @property
    def image_url(self):
        return self.image.url
    @property
    def srcset(self):
        from .images import image_srcset
        return image_srcset(self.image)
    def save(self, *args, **kwargs):
        if self.image and not self.image._committed:
            from .images import optimize_upload
            optimize_upload(self.image)
        super().save(*args, **kwargs)
        if self.is_cover:
            ProductImage.objects.filter(product=self.product).exclude(pk=self.pk).update(is_cover=False)

class Sku(models.Model):
    product = models.ForeignKey(Product, related_name="skus", on_delete=models.CASCADE)
    spec_name = models.CharField("花色 / 规格", max_length=120)
    size_label = models.CharField("尺寸档", max_length=80, blank=True)
    code = models.CharField("编码", max_length=80, unique=True)
    price = models.DecimalField("预留价格", max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    moq = models.PositiveIntegerField("起订量", default=1, validators=[MinValueValidator(1)])
    class Meta:
        verbose_name = "SKU"
        verbose_name_plural = "SKU"
    def __str__(self):
        return f"{self.product.name} · {self.spec_name} {self.size_label}"

class Look(models.Model):
    name = models.CharField("搭配名", max_length=120)
    slug = models.SlugField("网址标识", unique=True)
    scene = models.CharField("场景", max_length=40, default="客厅")
    curtain = models.ForeignKey(Product, related_name="curtain_looks", on_delete=models.PROTECT, limit_choices_to={"line": "curtain"})
    rug = models.ForeignKey(Product, related_name="rug_looks", on_delete=models.PROTECT, limit_choices_to={"line": "rug"})
    products = models.ManyToManyField(Product, related_name="looks", blank=True, verbose_name="预留关联单品")
    est_price_total = models.DecimalField("整套预估价（人工填写）", max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    intro = models.TextField("搭配说明", blank=True)
    cover = models.ImageField("封面", upload_to="looks/", blank=True, validators=[validate_uploaded_image])
    demo_image = models.CharField("演示图", max_length=200, default="catalog/demo/living.webp")
    curtain_color = models.CharField("窗帘色样（HEX）", max_length=7, default="#738A7D", validators=[RegexValidator(r"^#[0-9A-Fa-f]{6}$", "请输入 #RRGGBB 色值。")])
    rug_color = models.CharField("地毯色样（HEX）", max_length=7, default="#B7A58B", validators=[RegexValidator(r"^#[0-9A-Fa-f]{6}$", "请输入 #RRGGBB 色值。")])
    is_home = models.BooleanField("首页推荐", default=True)
    order = models.PositiveIntegerField("排序", default=0)
    published = models.BooleanField("发布", default=True)
    class Meta:
        ordering = ["order", "id"]
        verbose_name = "搭配方案"
        verbose_name_plural = "搭配方案"
    def clean(self):
        if self.curtain_id and self.curtain.line != "curtain":
            raise ValidationError({"curtain": "请选择窗帘产品。"})
        if self.rug_id and self.rug.line != "rug":
            raise ValidationError({"rug": "请选择地毯产品。"})
        if self.published and ((self.curtain_id and not self.curtain.published) or (self.rug_id and not self.rug.published)):
            raise ValidationError("发布搭配前请先发布两个所含单品。")
    @property
    def image_url(self):
        return self.cover.url if self.cover else static(self.demo_image)
    @property
    def price_display(self):
        return f"¥{self.est_price_total:,.0f}"
    def get_absolute_url(self):
        return reverse("look_detail", args=[self.slug])
    def __str__(self):
        return self.name

class CaseProject(models.Model):
    title = models.CharField("项目名", max_length=150)
    slug = models.SlugField("网址标识", unique=True)
    scene = models.CharField("场景", max_length=20, choices=[("酒店", "酒店"), ("办公", "办公"), ("家装", "家装"), ("公建", "公建")])
    city = models.CharField("城市", max_length=80)
    scale = models.CharField("规模", max_length=120, blank=True)
    intro = models.TextField("说明", blank=True)
    cover = models.ImageField("封面", upload_to="cases/", blank=True, validators=[validate_uploaded_image])
    demo_image = models.CharField("演示图", max_length=200, default="catalog/demo/office.webp")
    images = models.JSONField("图集（图片 URL 列表）", default=list, blank=True)
    products = models.ManyToManyField(Product, blank=True)
    lines = models.JSONField("涉及品类", default=list)
    order = models.PositiveIntegerField("排序", default=0)
    published = models.BooleanField("发布", default=True)
    class Meta:
        ordering = ["order", "id"]
        verbose_name = "空间案例"
        verbose_name_plural = "空间案例"
    @property
    def image_url(self):
        return self.cover.url if self.cover else static(self.demo_image)
    def get_absolute_url(self):
        return reverse("case_detail", args=[self.slug])
    def __str__(self):
        return self.title

class Article(models.Model):
    title = models.CharField("标题", max_length=180)
    slug = models.SlugField("网址标识", unique=True)
    body = models.TextField("正文（纯文本，按空行分段）")
    column = models.CharField("栏目", max_length=20, choices=[(x, x) for x in ("面料知识", "地毯养护", "行业资讯", "公司动态")])
    cover = models.ImageField("封面", upload_to="articles/", blank=True, validators=[validate_uploaded_image])
    demo_image = models.CharField("演示图", max_length=200, default="catalog/demo/detail.webp")
    is_top = models.BooleanField("置顶", default=False)
    published = models.BooleanField("发布", default=True)
    published_at = models.DateTimeField("发布时间", default=timezone.now)
    products = models.ManyToManyField(Product, blank=True)
    looks = models.ManyToManyField(Look, blank=True)
    class Meta:
        ordering = ["-is_top", "-published_at"]
        verbose_name = "新闻与知识"
        verbose_name_plural = "新闻与知识"
    @property
    def image_url(self):
        return self.cover.url if self.cover else static(self.demo_image)
    @property
    def rendered_body(self):
        from .richtext import render_richtext
        return render_richtext(self.body)[0]
    @property
    def table_of_contents(self):
        from .richtext import render_richtext
        return render_richtext(self.body)[1]
    def get_absolute_url(self):
        return reverse("article_detail", args=[self.slug])
    def __str__(self):
        return self.title

class Inquiry(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, editable=False, related_name="visitor_inquiries", verbose_name="预留所属用户")
    contact_name = models.CharField("称呼", max_length=60)
    phone = models.CharField("手机号", max_length=11, validators=[RegexValidator(r"^1[0-9]{10}$", "请输入 11 位、以 1 开头的手机号。")])
    city = models.CharField("城市", max_length=80)
    window_size = models.CharField("窗户尺寸", max_length=120, blank=True)
    room_size = models.CharField("房间尺寸", max_length=120, blank=True)
    message = models.TextField("备注", blank=True)
    category_intent = models.CharField("品类意向", max_length=10, choices=INTENTS, default="curtain")
    items = models.JSONField("产品快照", default=list, blank=True)
    status = models.CharField("状态", max_length=15, choices=[("new", "未读"), ("contacted", "已联系"), ("won", "已成交"), ("lost", "已关闭")], default="new")
    duplicate_count = models.PositiveIntegerField("当日重复次数", default=0)
    honeypot = models.CharField("蜜罐", max_length=120, blank=True)
    source = models.CharField("来源", max_length=20, default="表单")
    created_at = models.DateTimeField("首次提交", auto_now_add=True)
    updated_at = models.DateTimeField("最近更新", auto_now=True)
    submitted_on = models.DateField("提交日期", default=timezone.localdate)
    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["category_intent", "status", "-created_at"])]
        constraints = [models.UniqueConstraint(fields=["phone", "submitted_on"], name="inquiry_phone_day_unique")]
        verbose_name = "询盘"
        verbose_name_plural = "询盘工作台"
    def __str__(self):
        return f"{self.contact_name} · {self.get_category_intent_display()}"

class HeroSlide(models.Model):
    image = models.ImageField("图片", upload_to="hero/", validators=[validate_uploaded_image])
    title = models.CharField("标题", max_length=150)
    link = models.CharField("链接", max_length=250, default="/curtains/")
    order = models.PositiveIntegerField("排序", default=0)
    is_active = models.BooleanField("启用", default=True)
    class Meta:
        ordering = ["order"]
        verbose_name = "Hero 轮播帧"
        verbose_name_plural = "Hero 轮播帧"

class Qualification(models.Model):
    name = models.CharField("资质名称", max_length=150)
    cert_no = models.CharField("证书编号", max_length=120)
    issuer = models.CharField("颁发机构", max_length=150)
    image = models.ImageField("证书图", upload_to="qualifications/", blank=True, validators=[validate_uploaded_image])
    order = models.PositiveIntegerField("排序", default=0)
    class Meta:
        ordering = ["order"]
        verbose_name = "资质荣誉"
        verbose_name_plural = "资质荣誉"
    def __str__(self):
        return self.name
