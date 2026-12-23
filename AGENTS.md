# AGENTS.md · DECO 窗帘地毯官网

最后更新：2026-12-23。开工前先读本文件；完成一轮改动后更新进展与待办，删除过期信息。

## 项目与业务口径

- 纯中文展示与获客官网，双品类为窗帘和地毯；电话详谈为主，意向清单留资为辅。
- Django 6.x SSR、SQLite、DRF、Vue 3 岛屿与 Tailwind；视觉采用 G2「青雾白」。
- 需求基线：`docs/requirements-v1.2.md`；用户最新指示与已确认的业务口径优先。
- 地毯本地含上门铺装，异地服务与费用另议；货源待确认，使用中性介绍。
- 窗帘按整窗、地毯按标准尺寸档展示预估价，附基准、服务范围与 ±15% 说明。
- 运营不可见询盘；销售处理询盘；不增加支付、访客账户、ERP 或外部通知。

## 协作规则

1. 工作分支为 `codex/requirements-implementation`；只有用户明确验收确认后才合并 main。
2. 未经用户明确授权，不自动提交或推送。本轮用户已确认 Android 实施方案（含验证、提交和发布开发分支）；这不代表授权合并 main。
3. 开始前检查 Git 状态，保留用户已有改动，不把本地 IDE 配置顺带提交。
4. 使用能完整解决问题的最小改动；不顺手重构前端或留资、限流、导出逻辑。
5. 运行相关测试、迁移一致性与系统检查，再报告结果；演示 seed 不是日常验收命令，显式执行会覆盖演示 slug 下的编辑内容。
6. `graphify-out/graph.json` 存在时，代码问题先运行 `graphify query`，只读图谱或已有读取定位到的源文件；代码修改后运行 `graphify update .`。
7. 图片删除必须在数据库提交成功后执行，保留仍被其他内容引用的文件；事务回滚不能导致旧图丢失。
8. 使用中文说明改动与验证；进展详见 `docs/progress.md`，本次补丁交付见 `docs/admin-patch-integration.md`。

## 环境与验证

仓库现已通过标准 Git 克隆，保留远端共同历史，可正常 fetch/push。外部沙箱的域名拦截只适用于当时的沙箱，不是本机限制；首次补丁通过文件传递，禁止把沙箱快照仓库的独立历史直接推到本仓库。

在仓库根目录使用虚拟环境：

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test catalog
.venv/bin/python manage.py migrate
```

首次安装与管理员创建见 `README.md`。前端修改后运行 `npm test` 与 `npm run build`，提交更新的构建产物。管理样式/脚本位于 `static/catalog/admin/`，模板位于 `templates/admin/`，保留原生 Django media 与功能 IDs。

## 当前进展

- 2026-12-23 Android WebView 第一版：`android/` 工程和 debug APK，复用官网/青雾后台。Android Studio 打开 android；PyCharm 使用“DECO App 后端”配置。默认 10.0.2.2:8000，Android 17 仅 debug 请求局域网权限。
- Android 11 项 JVM、导出 JS 回归、Django 76 项、Node 8 项与前端构建通过；模拟器真实上传、分类 opener、角色、询盘状态与 Excel 保存/旋转通过。仅修补 product_list 的 HTML/JSON 缓存 Vary，无新增业务 API 或迁移。详见 `docs/android-verification.md`、`docs/android-progress.md`、`android/README.md`。

- 2026-12-18 用户选择 A「青雾工作台」：真实登录、权限导航/统计、产品列表与编辑、询盘只读工作台及官网页脚/移动管理员入口。详见 `docs/admin-mist-design.md`；Django 74 项、Node 8 项与构建通过，无新增迁移。
- 管理模板继承原生 Django 模板；保留图片/SKU inline、list_editable、CSRF、批量上下架与询盘普通 POST 403。富文本脚本等待 DOM 完成后初始化。

- 基线提交 `7b95d86`：v1.2 页面、清单留资、三角色后台、图片优化、在线备份与部署文档；原有 Django 43 项、Node 8 项测试通过。
- 本次补丁：分类发布开关与迁移 0007、五类内容批量上下架、删除/替换图片后的文件回收。
- 本地补强：文件清理延迟到事务提交，回滚/保存失败保护、共享文件保护、只读账号动作权限，以及筛选列表的动作计数修正。
- 分类下架仅隐藏分类入口与分类页，不自动下架产品；产品仍按自身 published 状态展示。完整隐藏商品请单独下架产品。
- 批量上下架只更新 published，不触发图片优化；不引入软删除、回收站或额外审计系统。

## 待办与上线边界

- 等待用户验收开发分支，再决定合并 main。
- 上线前配置真实电话、微信二维码、服务城市与尺寸范围，替换演示图片、产品资料、虚构案例和资质。
- 真实 4G LCP、Safari/微信实机、正式域名 HTTPS 和异机恢复需在上线环境验证。
- 审计日志、软删除及回收站只有收到明确需求后才实现。
