# Graph Report - deco  (2026-12-23)

## Corpus Check
- 88 files · ~34,790 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: .xml 9, (none) 3, .properties 2)

## Summary
- 836 nodes · 1386 edges · 61 communities (34 shown, 27 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 88 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `eccc4be7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- admin.py
- api.py
- islands.js
- ExcelDownloads.kt
- check_inquiry_concurrency.py
- Product
- MistAdminTests
- 装饰材料有限公司官网 需求说明书
- package.json
- models.py
- InquiryAdminTests
- start_local.py
- DECO 双品类软装展示站
- tests_admin.py
- django_db
- InquiryFlowTests
- Android 第一版验收记录
- images.py
- DECO 一期 Implementation Plan
- DECO 全分支最终代码审查
- views.py
- ImageUploadTests
- 后台补丁集成记录
- DECO 前台审查
- 实现与验收进度
- signals.py
- 浏览器验收记录
- G2 前台实现报告
- MASTER.md
- assets.md
- CaseProject
- AGENTS.md · DECO 窗帘地毯官网
- Look
- A「青雾工作台」实施计划
- richtext.py
- 前后端共享接口
- A「青雾工作台」交付
- Page
- AppActivity
- DECO Android WebView 第一版设计
- Android WebView Implementation Plan
- admin-downloads.js
- CatalogApiTests
- DECO Android 第一版
- android-progress.md

## God Nodes (most connected - your core abstractions)
1. `Product` - 33 edges
2. `SiteConfig` - 26 edges
3. `AppActivity` - 25 edges
4. `Look` - 22 edges
5. `Article` - 22 edges
6. `Category` - 21 edges
7. `InquiryFlowTests` - 21 edges
8. `MistAdminTests` - 21 edges
9. `ExcelDownloads` - 18 edges
10. `InquiryAdmin` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Admin、种子与上线准备交付记录` --references--> `optimize_upload()`  [INFERRED]
  docs/admin-report.md → catalog/images.py
- `模型与属性` --references--> `Category`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `ProductImage`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `HeroSlide`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `Qualification`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py

## Import Cycles
- None detected.

## Communities (61 total, 27 thin omitted)

### Community 0 - "admin.py"
Cohesion: 0.05
Nodes (22): ArticleAdmin, CaseProjectAdmin, CategoryAdmin, CityListFilter, HeroSlideAdmin, InquiryAdmin, Media, LookAdmin (+14 more)

### Community 1 - "api.py"
Cohesion: 0.07
Nodes (18): ArticleListApi, ArticleSerializer, Meta, InquiryApi, LookListApi, LookSerializer, Meta, ProductListApi (+10 more)

### Community 2 - "islands.js"
Cohesion: 0.06
Nodes (35): assert, fs, harness(), path, script, test, vm, articleBody (+27 more)

### Community 3 - "ExcelDownloads.kt"
Cohesion: 0.05
Nodes (7): DownloadRules, ExcelDownloads, ReadyFile, WebNavigationPolicy, Origin, DownloadRulesTest, WebNavigationPolicyTest

### Community 4 - "check_inquiry_concurrency.py"
Cohesion: 0.09
Nodes (3): Command, main(), worker()

### Community 5 - "Product"
Cohesion: 0.12
Nodes (6): site_context(), Product, Meta, SiteConfig, Meta, 模型与属性

### Community 7 - "装饰材料有限公司官网 需求说明书"
Cohesion: 0.10
Nodes (20): 10. 变更记录, 1.1 背景, 1.2 一期目标, 1.3 一期明确不做（原因已对齐）, 1. 项目概述, 2. 用户与角色, 3.1 站点地图（纯中文，v1.2 加粗为新增）, 3.2 首页结构（自上而下，v1.2 以 G2 demo 为准） (+12 more)

### Community 8 - "package.json"
Cohesion: 0.14
Nodes (16): dependencies, vue@^3.5.24, devDependencies, tailwindcss@^4.1.17, @tailwindcss/vite@^4.1.17, vite@^7.2.2, name, private (+8 more)

### Community 9 - "models.py"
Cohesion: 0.16
Nodes (4): Inquiry, Meta, Sku, Meta

### Community 10 - "InquiryAdminTests"
Cohesion: 0.06
Nodes (4): InquiryAdminTests, MediaCleanupTests, _png_upload(), PublishActionsTests

### Community 12 - "DECO 双品类软装展示站"
Cohesion: 0.12
Nodes (13): Admin、种子与上线准备交付记录, Gunicorn 与 Nginx, 上线前确认, 每日备份与恢复, 环境配置, 部署与备份, DECO 双品类软装展示站, 业务口径 (+5 more)

### Community 13 - "tests_admin.py"
Cohesion: 0.14
Nodes (3): Category, Meta, LocalStartTests

### Community 14 - "django_db"
Cohesion: 0.12
Nodes (6): Migration, Migration, Migration, Migration, Migration, Migration

### Community 16 - "Android 第一版验收记录"
Cohesion: 0.33
Nodes (5): Android 第一版验收记录, 最终本地运行, 模拟器实际流程, 自动检查, 验收修复

### Community 17 - "images.py"
Cohesion: 0.13
Nodes (5): optimize_upload(), validate_uploaded_image(), Migration, ProductImage, Meta

### Community 18 - "DECO 一期 Implementation Plan"
Cohesion: 0.22
Nodes (8): DECO 一期 Implementation Plan, Global Constraints, Task 1：模型、配置与留资安全, Task 2：SSR 页面与 API, Task 3：G2 页面与 Vue 交互, Task 4：Admin、种子与上线准备, Task 5：统一验收, 交付说明

### Community 19 - "DECO 全分支最终代码审查"
Cohesion: 0.25
Nodes (7): DECO 全分支最终代码审查, 代码质量结论, 审查中发现并已解决的问题, 已解决 P2：SQLite 同号并发合并抛出未处理的数据库锁错误, 已解决 P2：后台留资 CTA 配置无法改变实际提交按钮, 需求符合结论, 验证与边界

### Community 20 - "views.py"
Cohesion: 0.06
Nodes (31): published_looks(), InquiryForm, Meta, image_srcset(), ArticleSitemap, CaseSitemap, CategorySitemap, LookSitemap (+23 more)

### Community 22 - "后台补丁集成记录"
Cohesion: 0.40
Nodes (4): 后台补丁集成记录, 本地审查修正, 补丁来源与范围, 验证

### Community 24 - "DECO 前台审查"
Cohesion: 0.40
Nodes (4): DECO 前台审查, 代码质量, 其余重点, 需求符合度

### Community 25 - "实现与验收进度"
Cohesion: 0.29
Nodes (6): 2026-12-17 后台补丁, 2026-12-18 A「青雾工作台」, 上线边界, 实现与验收进度, 已实现, 最终验证

### Community 26 - "signals.py"
Cohesion: 0.12
Nodes (12): CatalogConfig, delete_storage_files(), HeroSlide, Meta, Qualification, Meta, connect_media_cleanup(), _delete_if_unused() (+4 more)

### Community 27 - "浏览器验收记录"
Cohesion: 0.50
Nodes (3): 浏览器验收记录, 验收结果, 验证范围

### Community 40 - "CaseProject"
Cohesion: 0.22
Nodes (3): Command, CaseProject, Meta

### Community 41 - "AGENTS.md · DECO 窗帘地毯官网"
Cohesion: 0.29
Nodes (6): AGENTS.md · DECO 窗帘地毯官网, 协作规则, 当前进展, 待办与上线边界, 环境与验证, 项目与业务口径

### Community 44 - "A「青雾工作台」实施计划"
Cohesion: 0.29
Nodes (6): A「青雾工作台」实施计划, 任务 1：管理数据与权限, 任务 2：管理 UI, 任务 3：官网入口与集成验证, 协作接口, 必须保持

### Community 47 - "richtext.py"
Cohesion: 0.17
Nodes (3): CleanHTML, render_richtext(), safe_url()

### Community 48 - "前后端共享接口"
Cohesion: 0.33
Nodes (5): 前后端共享接口, 文件所有权, 表单与清单, 静态与演示素材, 页面上下文

### Community 49 - "A「青雾工作台」交付"
Cohesion: 0.40
Nodes (4): A「青雾工作台」交付, 页面与操作, 验收与边界, 验证

### Community 58 - "DECO Android WebView 第一版设计"
Cohesion: 0.18
Nodes (10): DECO Android WebView 第一版设计, WebView 必须兼容的功能, 工程与数据, 已确认的目标, 第一版边界, 询盘 Excel 保存, 连接方式, 页面与来源边界 (+2 more)

### Community 59 - "Android WebView Implementation Plan"
Cohesion: 0.22
Nodes (8): Android WebView Implementation Plan, Global Constraints, Task 1: 可构建工程与来源规则, Task 2: 页面、文件选择与受控窗口, Task 3: POST Excel 与系统保存, Task 4: 集成、验收与交付, 文件与接口, 自检

### Community 60 - "admin-downloads.js"
Cohesion: 0.54
Nodes (7): complete(), downloadGet(), filename(), readLimited(), saveResponse(), showStatus(), start()

### Community 61 - "CatalogApiTests"
Cohesion: 0.13
Nodes (3): Article, Meta, CatalogApiTests

### Community 63 - "DECO Android 第一版"
Cohesion: 0.40
Nodes (4): DECO Android 第一版, 打开与运行, 文件、返回与会话, 构建与检查

## Knowledge Gaps
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Product` connect `Product` to `admin.py`, `api.py`, `CaseProject`, `models.py`, `start_local.py`, `tests_admin.py`, `django_db`, `richtext.py`, `InquiryFlowTests`, `views.py`, `ImageUploadTests`, `CatalogApiTests`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `Product` (e.g. with `ProductListApi` and `ProductSerializer`) actually correct?**
  _`Product` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Should `admin.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05273937532002048 - nodes in this community are weakly interconnected._
- **Why does `SiteConfig` connect `Product` to `admin.py`, `api.py`, `check_inquiry_concurrency.py`, `CaseProject`, `models.py`, `django_db`, `images.py`, `views.py`, `signals.py`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `SiteConfig` (e.g. with `InquiryApi` and `site_context()`) actually correct?**
  _`SiteConfig` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Should `api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06707317073170732 - nodes in this community are weakly interconnected._
- **Why does `Look` connect `Look` to `admin.py`, `api.py`, `Product`, `CaseProject`, `models.py`, `tests_admin.py`, `django_db`, `views.py`, `signals.py`, `CatalogApiTests`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._