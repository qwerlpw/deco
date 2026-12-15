# 前后端共享接口

## 模型与属性
`Product`: id/name/slug/summary/detail/category/line(material/style/function/space/craft/pile_height/features/size_options 均字符串或 JSON)/price_mode/est_price/est_basis/est_unit/price_range_text/is_home/is_new/published/order/demo_image/parameters(JSON)。
属性 `image_url`, `image_srcset`, `price_display`（如 ¥6,600）, `price_heading`, `price_basis`, `price_unit`, `get_absolute_url()`；关系 `images`、`skus`。
`ProductImage`: product/image/order/is_cover，属性 image_url/srcset；`Sku`: product/spec_name/size_label/code/price/moq。
`Category`: name/slug/line/parent/image/order/seo_title/seo_description。
`Look`: name/slug/scene/curtain/rug/est_price_total/intro/cover/demo_image/is_home/order/published；属性 image_url/price_display/products（M2M）。
`CaseProject`: title/slug/scene/city/scale/intro/cover/demo_image/images(JSON)/products(M2M)/lines(JSON)/order/published；属性 image_url。
`Article`: title/slug/body/column/cover/demo_image/is_top/published/published_at/products(M2M)/looks(M2M)；属性 image_url。
`Qualification`: name/cert_no/issuer/image/order。
`HeroSlide`: image/title/link/order/is_active。
`SiteConfig`: 单例，模板全局变量 `site`：site_name/tagline/phone/work_hours/wechat_qr/address/map_url/icp/company_intro/history(JSON)/hero_title/hero_emphasis/hero_description/primary_cta/secondary_cta/success_message/inquiry_cta/curtain_intro/rug_intro/curtain_service/rug_service/rug_service_cities/rug_origin/process_steps(JSON[{title,description}])/commitments(JSON[{title,description}])/notifiers/show_hero_slides/show_trust_stats/show_news/trust_stats(JSON)/seo_title/seo_description/phone_configured；`phone_href` 未配置时指向 /contact/#contact；`wechat_qr_url` 为空时显示“微信二维码待配置”。
`Inquiry`: contact_name/phone/city/window_size/room_size/message/category_intent/items/status/duplicate_count/honeypot/source/created_at/updated_at/submitted_on。

## 页面上下文
所有页有 site/page_title/meta_description/canonical_url/structured_data（json_script）。
- 首页 home.html：curtains/rugs（各3）、looks/cases（各3）、featured_product、articles、hero_slides。
- product_list.html：line（curtain/rug）、line_name、products（Page）、categories、active_category、filter_groups（list[{key,label,options}]）、filters、result_count。query: material/style/function/space/craft/pile_height/features/sort/page。
- `GET 品类URL` + header `X-Requested-With: XMLHttpRequest` 返回 `{html: product_grid.html渲染, count: int, title: str}`；原 URL 支持完整 SSR。`popstate` 重取，移动端筛选不得依赖 hover。
- product_detail.html：product、skus（QuerySet）、sku_data（list[{id,spec_name,size_label,price}]）、related_products。
- looks.html / look_detail.html：looks（Page） / look、look_products（两个单品）、related_looks。
- cases.html / case_detail.html：cases（Page）/case、related_cases；query scene/line。
- news.html / article_detail.html：articles（Page）、columns / article、related_articles；query column。
- process.html：site.process_steps；about.html：site；qualifications.html：qualifications。
- contact.html / wishlist.html：inquiry_form（Django form）、initial_intent；页面复用 includes/inquiry_form.html。
- privacy.html；search.html：query/products/looks/cases/articles；success.html：site.success_message。

## 表单与清单
POST `/inquiries/` 普通表单（含 CSRF）成功重定向 `/inquiries/success/`，错误重渲染 contact.html。
POST `/api/inquiries/` JSON 成功 `{success:true,message:site.success_message}` HTTP201（合并HTTP200）；错误 `{errors:{field:[message]}}` HTTP400；限流HTTP429。
必填 contact_name/phone/city/category_intent/privacy_consent=true；选填 window_size/room_size/message/company（蜜罐）。items JSON array `[{product_id,sku_id:null|id,quantity:1..99}]`，最多30项，服务端从产品/SKU恢复可信快照。
Vue 清单 storage key `deco-wishlist-v1`：每行 product_id/sku_id/name/slug/image/spec_name/size_label/line/quantity。按钮 `data-add-product` 包含安全 JSON 或关联 json_script；来自 product_detail 的所选 sku。
SSR 所有表单字段要保持可用，Vue 增强错误与自动预选；Vue 自定义 delimiters `[[`、`]]` 避免 Django 冲突。传数据使用 json_script，禁止 v-html 输出用户内容。

## 静态与演示素材
模板 `{% load static %}`；编译 CSS `/static/catalog/styles.css`；Vue bundle `/static/catalog/islands.js`；输入 frontend/styles.css 与 frontend/islands.js。
演示照片静态路径：catalog/demo/living.webp、bedroom.webp、curtain.webp、rug.webp、office.webp、detail.webp（根代理准备）。真实图由 admin 上传后替换；证书与二维码无虚构占位图。
价格模板统一 includes/price.html，展示 product.price_display/price_unit/price_basis，服务说明按 line 读取 site.curtain_service/site.rug_service，并含 ±15% 提示。

## 文件所有权
前台代理：templates/catalog/**、frontend/**、package.json/package-lock.json、static/catalog/styles.css/islands.js、design-system/**；后台代理：catalog/admin.py、catalog/management/**、templates/admin/**、catalog/tests_admin.py、docs/deployment.md、README.md；根代理：其余 Python、models、views、API、安全服务与测试，demo 素材。不得修改其他代理文件。
