# Graph Report - deco  (2026-12-15)

## Corpus Check
- 61 files · ~19,653 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 2)

## Summary
- 535 nodes · 922 edges · 39 communities (20 shown, 19 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 99 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3da08e8f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- admin.py
- views.py
- islands.js
- api.py
- tests_admin.py
- Product
- services.py
- 装饰材料有限公司官网 需求说明书
- package.json
- models.py
- InquiryAdminTests
- InquiryFlowTests
- DECO 双品类软装展示站
- django_db
- richtext.py
- PageTests
- images.py
- ProductImage
- DECO 一期 Implementation Plan
- DECO 全分支最终代码审查
- Category
- ImageUploadTests
- DECO 最终审查修复记录
- DECO 前台审查
- 实现与验收进度
- apps.py
- 浏览器验收记录
- G2 前台实现报告
- MASTER.md
- assets.md

## God Nodes (most connected - your core abstractions)
1. `Product` - 37 edges
2. `SiteConfig` - 30 edges
3. `Category` - 22 edges
4. `Look` - 22 edges
5. `Article` - 21 edges
6. `InquiryFlowTests` - 21 edges
7. `InquiryAdminTests` - 21 edges
8. `Inquiry` - 20 edges
9. `CaseProject` - 18 edges
10. `PageTests` - 18 edges

## Surprising Connections (you probably didn't know these)
- `Admin、种子与上线准备交付记录` --references--> `optimize_upload()`  [INFERRED]
  docs/admin-report.md → catalog/images.py
- `模型与属性` --references--> `Category`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `ProductImage`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `Sku`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py
- `模型与属性` --references--> `Look`  [INFERRED]
  docs/frontend-contract.md → catalog/models.py

## Import Cycles
- None detected.

## Communities (39 total, 19 thin omitted)

### Community 0 - "admin.py"
Cohesion: 0.05
Nodes (24): ArticleAdmin, CaseProjectAdmin, CategoryAdmin, CityListFilter, _each_context_with_inquiry_badge(), HeroSlideAdmin, InquiryAdmin, Media (+16 more)

### Community 1 - "views.py"
Cohesion: 0.08
Nodes (29): published_looks(), CaseProject, Meta, HeroSlide, Meta, RateLimitError, ArticleSitemap, CaseSitemap (+21 more)

### Community 2 - "islands.js"
Cohesion: 0.08
Nodes (28): articleBody, data(), detail, filters, heroControls, listSetup(), menu, notify() (+20 more)

### Community 3 - "api.py"
Cohesion: 0.06
Nodes (14): ArticleListApi, ArticleSerializer, Meta, LookListApi, LookSerializer, Meta, ProductListApi, ProductSerializer (+6 more)

### Community 4 - "tests_admin.py"
Cohesion: 0.07
Nodes (4): Command, Command, main(), worker()

### Community 5 - "Product"
Cohesion: 0.08
Nodes (12): site_context(), Command, Product, Meta, SiteConfig, Meta, 前后端共享接口, 文件所有权 (+4 more)

### Community 6 - "services.py"
Cohesion: 0.11
Nodes (10): InquiryApi, InquiryForm, Meta, AdminLoginThrottle, client_ip(), consume_limit(), InquiryNotifier, notify_inquiry() (+2 more)

### Community 7 - "装饰材料有限公司官网 需求说明书"
Cohesion: 0.10
Nodes (20): 10. 变更记录, 1.1 背景, 1.2 一期目标, 1.3 一期明确不做（原因已对齐）, 1. 项目概述, 2. 用户与角色, 3.1 站点地图（纯中文，v1.2 加粗为新增）, 3.2 首页结构（自上而下，v1.2 以 G2 demo 为准） (+12 more)

### Community 8 - "package.json"
Cohesion: 0.14
Nodes (16): dependencies, vue@^3.5.24, devDependencies, tailwindcss@^4.1.17, @tailwindcss/vite@^4.1.17, vite@^7.2.2, name, private (+8 more)

### Community 9 - "models.py"
Cohesion: 0.15
Nodes (4): Qualification, Meta, Sku, Meta

### Community 12 - "DECO 双品类软装展示站"
Cohesion: 0.12
Nodes (13): Admin、种子与上线准备交付记录, Gunicorn 与 Nginx, 上线前确认, 每日备份与恢复, 环境配置, 部署与备份, DECO 双品类软装展示站, 业务口径 (+5 more)

### Community 13 - "django_db"
Cohesion: 0.15
Nodes (5): Migration, Migration, Migration, Migration, Migration

### Community 14 - "richtext.py"
Cohesion: 0.17
Nodes (3): CleanHTML, render_richtext(), safe_url()

### Community 17 - "ProductImage"
Cohesion: 0.22
Nodes (4): image_srcset(), optimize_upload(), ProductImage, Meta

### Community 18 - "DECO 一期 Implementation Plan"
Cohesion: 0.22
Nodes (8): DECO 一期 Implementation Plan, Global Constraints, Task 1：模型、配置与留资安全, Task 2：SSR 页面与 API, Task 3：G2 页面与 Vue 交互, Task 4：Admin、种子与上线准备, Task 5：统一验收, 交付说明

### Community 19 - "DECO 全分支最终代码审查"
Cohesion: 0.25
Nodes (7): DECO 全分支最终代码审查, 代码质量结论, 审查中发现并已解决的问题, 已解决 P2：SQLite 同号并发合并抛出未处理的数据库锁错误, 已解决 P2：后台留资 CTA 配置无法改变实际提交按钮, 需求符合结论, 验证与边界

### Community 23 - "DECO 最终审查修复记录"
Cohesion: 0.40
Nodes (4): DECO 最终审查修复记录, SQLite 策略与复现方式, 边界与风险, 验证命令与结果

### Community 24 - "DECO 前台审查"
Cohesion: 0.40
Nodes (4): DECO 前台审查, 代码质量, 其余重点, 需求符合度

### Community 25 - "实现与验收进度"
Cohesion: 0.40
Nodes (4): 上线边界, 实现与验收进度, 已实现, 最终验证

### Community 27 - "浏览器验收记录"
Cohesion: 0.50
Nodes (3): 浏览器验收记录, 验收结果, 验证范围

## Knowledge Gaps
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Product` connect `Product` to `admin.py`, `views.py`, `api.py`, `tests_admin.py`, `services.py`, `models.py`, `InquiryAdminTests`, `InquiryFlowTests`, `richtext.py`, `PageTests`, `images.py`, `Category`, `ImageUploadTests`?**
  _High betweenness centrality (0.104) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `Product` (e.g. with `ProductListApi` and `ProductSerializer`) actually correct?**
  _`Product` has 14 INFERRED edges - model-reasoned connections that need verification._
- **Should `admin.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05310734463276836 - nodes in this community are weakly interconnected._
- **Why does `SiteConfig` connect `Product` to `admin.py`, `views.py`, `api.py`, `tests_admin.py`, `services.py`, `models.py`, `PageTests`, `ProductImage`, `Category`?**
  _High betweenness centrality (0.068) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `SiteConfig` (e.g. with `SiteConfigAdmin` and `InquiryApi`) actually correct?**
  _`SiteConfig` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `views.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._
- **Why does `Inquiry` connect `admin.py` to `tests_admin.py`, `Product`, `services.py`, `models.py`, `InquiryAdminTests`, `InquiryFlowTests`, `Category`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._