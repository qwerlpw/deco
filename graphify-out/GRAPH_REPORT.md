# Graph Report - deco  (2026-12-18)

## Corpus Check
- 70 files · ~27,740 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 2)

## Summary
- 631 nodes · 1077 edges · 54 communities (27 shown, 27 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 95 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `aaef11d2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- InquiryAdmin
- api.py
- islands.js
- richtext.py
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
- admin.py
- InquiryFlowTests
- register
- optimize_upload
- DECO 一期 Implementation Plan
- DECO 全分支最终代码审查
- views.py
- ImageUploadTests
- 后台补丁集成记录
- DECO 最终审查修复记录
- DECO 前台审查
- 实现与验收进度
- signals.py
- 浏览器验收记录
- G2 前台实现报告
- MASTER.md
- assets.md
- PageTests
- Inquiry
- AGENTS.md · DECO 窗帘地毯官网
- SiteConfig
- Look
- A「青雾工作台」实施计划
- PublishActionsMixin
- ProductAdmin
- Article
- 前后端共享接口
- A「青雾工作台」交付
- ProductImageInline
- CityListFilter
- ProductImageAdmin

## God Nodes (most connected - your core abstractions)
1. `Product` - 36 edges
2. `SiteConfig` - 30 edges
3. `Category` - 23 edges
4. `Article` - 23 edges
5. `Look` - 22 edges
6. `MistAdminTests` - 21 edges
7. `InquiryFlowTests` - 21 edges
8. `CaseProject` - 20 edges
9. `InquiryAdmin` - 17 edges
10. `Inquiry` - 17 edges

## Surprising Connections (you probably didn't know these)
- `Admin、种子与上线准备交付记录` --references--> `optimize_upload()`  [INFERRED]
  docs/admin-report.md → catalog/images.py
- `模型与属性` --references--> `Sku`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `Inquiry`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `Category`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `Look`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py

## Import Cycles
- None detected.

## Communities (54 total, 27 thin omitted)

### Community 1 - "api.py"
Cohesion: 0.06
Nodes (18): ArticleListApi, ArticleSerializer, Meta, InquiryApi, LookListApi, LookSerializer, Meta, ProductListApi (+10 more)

### Community 2 - "islands.js"
Cohesion: 0.08
Nodes (28): articleBody, data(), detail, filters, heroControls, listSetup(), menu, notify() (+20 more)

### Community 3 - "richtext.py"
Cohesion: 0.15
Nodes (3): CleanHTML, render_richtext(), safe_url()

### Community 4 - "check_inquiry_concurrency.py"
Cohesion: 0.09
Nodes (3): Command, main(), worker()

### Community 5 - "Product"
Cohesion: 0.21
Nodes (3): Product, Meta, 模型与属性

### Community 7 - "装饰材料有限公司官网 需求说明书"
Cohesion: 0.10
Nodes (20): 10. 变更记录, 1.1 背景, 1.2 一期目标, 1.3 一期明确不做（原因已对齐）, 1. 项目概述, 2. 用户与角色, 3.1 站点地图（纯中文，v1.2 加粗为新增）, 3.2 首页结构（自上而下，v1.2 以 G2 demo 为准） (+12 more)

### Community 8 - "package.json"
Cohesion: 0.14
Nodes (16): dependencies, vue@^3.5.24, devDependencies, tailwindcss@^4.1.17, @tailwindcss/vite@^4.1.17, vite@^7.2.2, name, private (+8 more)

### Community 9 - "models.py"
Cohesion: 0.18
Nodes (4): HeroSlide, Meta, ProductImage, Meta

### Community 10 - "InquiryAdminTests"
Cohesion: 0.06
Nodes (4): InquiryAdminTests, MediaCleanupTests, _png_upload(), PublishActionsTests

### Community 12 - "DECO 双品类软装展示站"
Cohesion: 0.12
Nodes (13): Admin、种子与上线准备交付记录, Gunicorn 与 Nginx, 上线前确认, 每日备份与恢复, 环境配置, 部署与备份, DECO 双品类软装展示站, 业务口径 (+5 more)

### Community 14 - "admin.py"
Cohesion: 0.16
Nodes (5): ArticleAdmin, richtext_widget(), RichTextWidget, Media, SkuInline

### Community 16 - "register"
Cohesion: 0.21
Nodes (7): CaseProjectAdmin, HeroSlideAdmin, LookAdmin, OptimizedImageAdmin, QualificationAdmin, SiteConfigAdmin, SkuAdmin

### Community 18 - "DECO 一期 Implementation Plan"
Cohesion: 0.22
Nodes (8): DECO 一期 Implementation Plan, Global Constraints, Task 1：模型、配置与留资安全, Task 2：SSR 页面与 API, Task 3：G2 页面与 Vue 交互, Task 4：Admin、种子与上线准备, Task 5：统一验收, 交付说明

### Community 19 - "DECO 全分支最终代码审查"
Cohesion: 0.25
Nodes (7): DECO 全分支最终代码审查, 代码质量结论, 审查中发现并已解决的问题, 已解决 P2：SQLite 同号并发合并抛出未处理的数据库锁错误, 已解决 P2：后台留资 CTA 配置无法改变实际提交按钮, 需求符合结论, 验证与边界

### Community 20 - "views.py"
Cohesion: 0.07
Nodes (29): published_looks(), InquiryForm, Meta, image_srcset(), CaseProject, Meta, ArticleSitemap, CaseSitemap (+21 more)

### Community 22 - "后台补丁集成记录"
Cohesion: 0.40
Nodes (4): 后台补丁集成记录, 本地审查修正, 补丁来源与范围, 验证

### Community 23 - "DECO 最终审查修复记录"
Cohesion: 0.40
Nodes (4): DECO 最终审查修复记录, SQLite 策略与复现方式, 边界与风险, 验证命令与结果

### Community 24 - "DECO 前台审查"
Cohesion: 0.40
Nodes (4): DECO 前台审查, 代码质量, 其余重点, 需求符合度

### Community 25 - "实现与验收进度"
Cohesion: 0.29
Nodes (6): 2026-12-17 后台补丁, 2026-12-18 A「青雾工作台」, 上线边界, 实现与验收进度, 已实现, 最终验证

### Community 26 - "signals.py"
Cohesion: 0.06
Nodes (18): CatalogConfig, delete_storage_files(), validate_uploaded_image(), Migration, Migration, Migration, Migration, Migration (+10 more)

### Community 27 - "浏览器验收记录"
Cohesion: 0.50
Nodes (3): 浏览器验收记录, 验收结果, 验证范围

### Community 40 - "Inquiry"
Cohesion: 0.20
Nodes (5): Command, Inquiry, Meta, Sku, Meta

### Community 41 - "AGENTS.md · DECO 窗帘地毯官网"
Cohesion: 0.29
Nodes (6): AGENTS.md · DECO 窗帘地毯官网, 协作规则, 当前进展, 待办与上线边界, 环境与验证, 项目与业务口径

### Community 42 - "SiteConfig"
Cohesion: 0.25
Nodes (3): site_context(), SiteConfig, Meta

### Community 44 - "A「青雾工作台」实施计划"
Cohesion: 0.29
Nodes (6): A「青雾工作台」实施计划, 任务 1：管理数据与权限, 任务 2：管理 UI, 任务 3：官网入口与集成验证, 协作接口, 必须保持

### Community 48 - "前后端共享接口"
Cohesion: 0.33
Nodes (5): 前后端共享接口, 文件所有权, 表单与清单, 静态与演示素材, 页面上下文

### Community 49 - "A「青雾工作台」交付"
Cohesion: 0.40
Nodes (4): A「青雾工作台」交付, 页面与操作, 验收与边界, 验证

## Knowledge Gaps
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Product` connect `Product` to `api.py`, `richtext.py`, `Inquiry`, `models.py`, `start_local.py`, `tests_admin.py`, `admin.py`, `InquiryFlowTests`, `Article`, `views.py`, `ImageUploadTests`?**
  _High betweenness centrality (0.092) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `Product` (e.g. with `ProductListApi` and `ProductSerializer`) actually correct?**
  _`Product` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `api.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05585106382978723 - nodes in this community are weakly interconnected._
- **Why does `SiteConfig` connect `SiteConfig` to `api.py`, `check_inquiry_concurrency.py`, `Product`, `Inquiry`, `models.py`, `admin.py`, `Article`, `optimize_upload`, `views.py`, `signals.py`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Are the 11 inferred relationships involving `SiteConfig` (e.g. with `InquiryApi` and `site_context()`) actually correct?**
  _`SiteConfig` has 11 INFERRED edges - model-reasoned connections that need verification._
- **Should `islands.js` be split into smaller, more focused modules?**
  _Cohesion score 0.07676767676767676 - nodes in this community are weakly interconnected._
- **Why does `Category` connect `tests_admin.py` to `Product`, `Inquiry`, `models.py`, `admin.py`, `InquiryFlowTests`, `Article`, `views.py`, `ImageUploadTests`, `signals.py`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._