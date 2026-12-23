# Android 第一版验收记录

2026-12-23；分支 `codex/requirements-implementation`。使用 Android Studio 的 API 37 模拟器；产品、图片、分类、询盘和角色写入均在 `/private/tmp` 的独立 SQLite / media 中完成。

## 自动检查

| 检查 | 结果 |
| --- | --- |
| Android debug assemble / unit / lint | 通过；11 项 JVM 测试，lint 0 error |
| 导出脚本 Node 回归 | 通过；Django 同名 action 控件、POST/CSRF/index/选择范围、取消、重复点击及错误恢复 |
| Django catalog | 76 项通过；system check、迁移一致性通过 |
| 既有前端 | 8 项 Node 测试与 Vite build 通过 |
| Release manifest | 不包含 ACCESS_LOCAL_NETWORK；main 网络配置拒绝明文 HTTP |

Lint 保留 11 项提示，涉及上游 lint 版本、Gradle 更新、WebKit feature 的静态检查、KTX、备份转移及渲染进程终止处理。没有建立 lint baseline 或隐藏错误。API 26 与真机尚未运行本轮验收。

## 模拟器实际流程

| 流程 | 证据 |
| --- | --- |
| 首页、窗帘/详情、筛选与返回 | 正常加载；雪尼尔筛选得到 1 条；返回保留 URL 与完整 HTML |
| 清单、数量和留资 | 加入产品、打开清单、返回关闭 dialog；数量改为 2，真实提交成功，SQLite 快照数量为 2，清单清空 |
| 登录与退出 | 官网已有管理员入口 → 原 Django 表单登录 → 青雾工作台；退出走原 POST |
| 角色权限 | 运营：产品 200、询盘 403；销售：产品 403、询盘 200 |
| 产品编辑与图片 | Photo Picker → Browse → Downloads → JPEG；multipart 保存成功，生成 WebP 与 300/1200/1920 派生图 |
| 分类子窗口 | 真实触摸新增分类 → Dialog 子 WebView → 原表单保存 → 窗口关闭，产品分类回填新 ID |
| 发布与排序 | 原 action 下架/上架成功；list_editable 排序保存为 17 |
| 询盘状态 | 既有状态按钮更新成功，SQLite 确认 contacted |
| Excel POST 与取消 | 保留状态筛选，选中 1 条后原 POST；系统保存器打开；取消反馈、按钮恢复与再次导出正常 |
| Excel 旋转与保存 | 保存器横屏/竖屏保留文件名；Downloads 写入 5429 字节 XLSX，反馈“Excel 已保存” |
| Excel 内容 | adb 拉回后 openpyxl 校验：询盘 sheet、1 条所选客户、手机号含 admin 与时间水印 |
| 连接失败与恢复 | 停止隔离服务后显示中文错误与重试；恢复服务后原生重试成功加载首页 |
| 系统链接 | 电话进入系统拨号器；外链由 Chrome 接手，模拟器显示 Chrome 首次启动引导 |

## 验收修复

- Android 17 / target 37 强制局域网权限：仅 debug 声明并在连接 10.0.2.2 前请求 ACCESS_LOCAL_NETWORK；拒绝有中文提示，release 不请求。
- 只向选图回调传递具备读取授权、可读且来自其他 provider 的 content URI。
- Django `select[name=action]` 覆盖 `form.action`：改读 HTML attribute；回归先失败后通过，真实 XLSX 验证通过。
- HTML 与 AJAX JSON 共享筛选 URL：product_list 添加 Vary: X-Requested-With；缓存回归先失败后通过，模拟器返回完整网页。

## 最终本地运行

最终 APK 使用 `http://10.0.2.2:8000/`，约 2.65 MiB。本地 start_local 命令已允许模拟器 Host，并保留原配置；仓库同时提供 **DECO App 后端** 运行配置。最终 APK 已安装并连接 PyCharm 的原 8000 服务，首页成功加载。启动步骤见 `../android/README.md`。

APK、SQLite、媒体、临时脚本和截图不进入 Git。用户 PyCharm `.idea` 的 6 个暂存文件保留。main 不合并。

交付 APK：2782512 字节；SHA256 `f8539610c61ca627e916e8353ab5569e624866c042e2a0b2e24ff114383a1650`。主副本与 PyCharm 副本一致。
