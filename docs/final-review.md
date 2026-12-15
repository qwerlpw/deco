# DECO 全分支最终代码审查

审查基线：`origin/main = 3da08e8`；开发分支：`codex/requirements-implementation`。审查范围为 `/private/tmp/deco-backend-review.diff`、`/private/tmp/deco-frontend-final.diff`、需求与接口文档，并复核审查修复后的最终工作树。审查开始时项目没有 `graphify-out/graph.json`，因此按已提供 diff 定位原文件。

## 需求符合结论

双品类 SSR 路由、价格口径、搭配展示、清单身份字段、共用留资校验、防垃圾四件套、后台三角色、Excel 水印与公式防护、图片 WebP、在线 SQLite 备份、SEO 和发布过滤的主路径已实现。抽屉二维码和存储读写失败持续提示已在最终前台包接入；Hero 为手动切换，流程标题与步骤、厂房图、分类图、地图 iframe 均读取站点配置。

审查发现的三项 P2 均已修复并独立复验：同号并发创建/合并成功，案例与文章不再展示草稿关联产品，实际留资按钮读取后台 CTA。询盘只读详情的默认保存入口也已在服务端禁用。当前没有未解决的重要需求或代码缺陷，可进入本地交付；真实网络性能、兼容设备与生产环境仍按上线清单验证。

## 代码质量结论

共享表单和服务层避免表单/API校验分叉；服务端恢复产品/SKU快照，避免客户端篡改名称与价格；只读 API 不暴露询盘；Admin 导出把字符串固定为 Excel 文本；备份使用只读源 URI、SQLite 在线备份与限定清理范围。代码规模与一期范围相符，无需额外架构重构。

已用 SQLite `IMMEDIATE` 事务避免读后升级写锁的竞争；发布状态检查覆盖关联内容；询盘默认表单 POST 被拒绝，状态仅由权限与 CAS 保护的 transition 入口写入。修复保持既有 Django/SQLite/DRF/Vue 架构，无需额外重构。最终代码质量结论：通过，未发现未解决的 P0/P1/P2。

## 审查中发现并已解决的问题

### 已解决 P2：SQLite 同号并发合并抛出未处理的数据库锁错误

位置：`catalog/services.py:57–69`，尤其 `select_for_update()` 与随后的 `inquiry.save()`。

触发：在已存在当日询盘的情况下，两条同手机号请求在事务内完成首次读取，再同时合并。当前部署明确使用 SQLite、一个 Gunicorn worker 和四线程；SQLite 不支持该行锁，两个已读事务竞争升级为写事务。

影响：一条请求成功，另一条抛出 `OperationalError: database is locked`；API和普通表单均未处理该异常，返回 500，第二次意向未合并，重复计数只增加一次。数据库 timeout 不能解决已经形成的读写升级竞争。

证据：独立临时 SQLite 数据库、两线程探针 `/private/tmp/deco-review-concurrency.py` 输出一条 success、一条 OperationalError，最终 `duplicate_count = 1`。

修复：`deco/settings.py:32` 设置 SQLite `transaction_mode=IMMEDIATE`，在读取合并对象之前取得写锁，保留 20 秒 timeout。独立最终探针 `/private/tmp/deco-review-concurrency-final.py` 将同步点置于服务调用之前，分别验证首次同号创建与已有询盘合并：两请求均成功、均只有一行，重复计数分别为 1 和 2。限流不因重试重复消耗。

### 已解决 P2：已发布文章与案例公开展示关联草稿产品/搭配

位置：`catalog/views.py:126–128`、`catalog/views.py:137–142`；消费入口为 `templates/catalog/case_detail.html:1` 和 `templates/catalog/article_detail.html:1` 的关联 `.all`。

触发：给已发布案例或文章关联一个 `published=False` 产品；文章亦可关联未发布 Look，或所含单品已下架的 Look。详情 view 只过滤主体的发布状态，未过滤关联内容。

影响：草稿产品详情直接访问返回 404，但案例和文章返回 200 并展示其名称、图片、价格及收藏入口，公开尚未发布/已撤回的资料；关联搭配也会出现不可访问的链接。

证据：独立临时库探针 `/private/tmp/deco-review-boundaries.py`：`/products/review-draft/` 返回 404；已发布案例与文章均返回 200 且包含 `SECRET-DRAFT-PRODUCT`。

修复：`catalog/views.py:126`、`catalog/views.py:137–138` 对关联产品 Prefetch `products_query()`，对文章关联 Look Prefetch `published_looks()`，模板的 `.all` 消费过滤后的缓存。独立最终复验：草稿直达仍为 404；案例与文章均正常返回 200，且均不再包含草稿名称。Look 查询同步检查自身及两件单品的发布状态。

### 已解决 P2：后台留资 CTA 配置无法改变实际提交按钮

位置：`templates/catalog/includes/inquiry_form.html:9`；字段定义 `catalog/models.py` 的 `SiteConfig.inquiry_cta`。

触发：运营在后台更改“留资按钮”文案。表单按钮仍硬编码“留下意向，等候联系”；`inquiry_cta` 仅作为非空默认 `inquiry_description` 的 fallback，常态不会显示。

影响：需求 FR-B03 的 CTA 文案后台可配未完成，运营必须发版才能更改实际留资按钮；首页、联系页和清单页共用同一表单，均受影响。

修复：`templates/catalog/includes/inquiry_form.html:9` 直接读取 `site.inquiry_cta` 并保留空值回退。独立模板渲染以 `REVIEW-CONFIGURED-CTA` 验证配置出现在实际 submit 按钮。Vue 的异步处理保留并恢复该按钮的原内容，配置文案不会被固定文本覆盖。

## 验证与边界

本轮独立复现仅使用临时数据库和测试账号，不修改生产代码或开发数据库，未重复执行主代理已通过的同树测试。修复代理报告最终 Django 43/43、Node 8/8，以及真实文件 SQLite/API 并发探针 20 轮/40 请求全部成功；此前证据包括 28 个模板与四个 Vue 模板编译、生产 `check --deploy`、构建及真实浏览器完整清单留资链路。

曾用模拟陈旧 `get_object` 的探针观察到询盘默认 Admin 保存会写回旧对象；它不证明真实 SQLite HTTP 竞态能成功回滚状态，因此未列入重要缺陷。最终 `catalog/admin.py:277–283` 已拒绝标准 changeform POST 并隐藏保存控件；独立复验返回 403，数据库 `won` 保持不变。独立探针请求被拒绝时的日志是预期行为。

本轮未重测真实 4G LCP、Safari/微信近两版兼容、真实域名 HTTPS 与异机恢复；这些仍属于上线前验证。域名采购、ICP备案、线上部署及真实电话/二维码/业务素材明确后置，不列作代码缺陷。示例图来源与生成工具不可用的说明见 `docs/assets.md`。
