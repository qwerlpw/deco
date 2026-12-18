# A「青雾工作台」实施计划

用户已选择 A 并授权实施；最终验收后才合并 main。设计参考为 2026-12-18 已展示的青雾 demo。

## 必须保持

- 在 `codex/requirements-implementation` 实现，不合并 main，不覆盖本地 IDE 配置。
- 使用现有 Django Admin、账号与权限，保留原生表单验证、CSRF、批量动作、列表编辑、图片/SKU inline、筛选与分页。
- 运营不可见询盘导航或统计，销售不可编辑内容；统计只来自数据库。
- 询盘普通表单 POST 保持 403，状态仍通过已有专用 POST 接口和并发条件更新。
- 青雾画布 #f3f6f4、品牌绿 #2e5d4f、文字 #1c3027、白色卡片；系统中文字体、清晰焦点、移动适配和减少动效。
- 不增加管理 SPA、依赖、虚构营业额/订单/跟进记录，也不把演示数组用于生产。

## 任务 1：管理数据与权限

修改 `catalog/admin.py`，提供权限过滤的 `deco_nav_groups`（title、links，link 含 label/url/active）、`deco_stats`（label/value/url/note）和页面介绍。保留 unread_inquiry_count。

产品列表添加真实封面与名称，避免 N+1；产品和询盘列表提供真实摘要。询盘详情提供现有状态按钮，只有 change 权限可见。增加 `catalog/tests_admin_mist.py` 覆盖角色隔离、统计、产品列表保存、真实登录和询盘只读行为。

## 任务 2：管理 UI

修改 `templates/admin/` 与 `static/catalog/admin/`，保持 Django 模板 block、原生脚本/media 和功能 IDs。实现统一侧栏/顶部工具、工作台首页、分栏登录、产品列表/编辑与询盘列表/详情。

消费任务 1 的 context；空权限/空数据须有可用状态。移动侧栏可关闭、Escape 退出并恢复焦点；密码切换可访问。公开站点图片可复用，表格只在容器内横向滚动。避免自定义表单业务逻辑。

## 任务 3：官网入口与集成验证

在官网页脚、移动 SSR 导航和移动菜单增加管理员登录；已登录且 active staff 指向管理首页。入口使用 Django URL reverse，无 JS 时可用。

运行 Django 全套、迁移一致性、system check、Node 测试与 build；浏览器验证 375/768/1440 的登录、导航、列表、编辑、询盘与公开入口。更新进展和 `AGENTS.md`，运行 `graphify update .`。独立审查本轮差异并解决重要问题。

## 协作接口

任务 1 只写 admin.py 与 tests_admin_mist.py；任务 2 只写管理模板和管理静态资源；任务 3 由主 agent 完成，避免共享文件写入。任务 1 的 context 可缺省为空，任务 2 必须容错。两者均保持原接口与权限，不改变数据模型。
