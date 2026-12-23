# Android 实施进度

用户已确认 Android 设计并授权实施。工作分支 `codex/requirements-implementation`，main 等用户验收后再合并。

- 工程：Kotlin / Android Views，AGP 9.5.3、Gradle 9.6.0 官方校验 wrapper、SDK 37.0、minSdk 26。Android Studio 打开 `android/`。
- 页面：官网/青雾后台、Cookie / DOM storage、返回/历史/旋转、系统选图、受控关联 Dialog、中文连接错误与重试。
- 下载：原 action POST 保留筛选、选择、index、CSRF 和 Cookie；限定来源消息、20 MiB、私有缓存、CreateDocument、取消与旋转恢复。
- 兼容：Android 17 debug-only 局域网权限、选图 URI 校验、Django 同名 action 控件与 HTML/JSON 缓存 Vary。
- 验证：Android 11 项 JVM、导出 JS 回归、Django 76 项、既有 Node 8 项与 Vite build 通过；lint 0 error。模拟器浏览、清单留资、角色、上传、分类、发布排序、询盘状态、Excel 保存/取消/旋转和重试均验证。
- 最终 APK 已切回 10.0.2.2:8000；提供 PyCharm **DECO App 后端** 配置。本地 start_local 已支持模拟器 Host；也可使用新的运行配置。

详细证据：`docs/android-verification.md`；使用步骤：`android/README.md`。代码已发布到 GitHub 开发分支，APK 与 Android 工程已同步 PyCharm 副本；原数据库、媒体和 6 个暂存 IDE 文件保留。最终 8000 APK 已在模拟器连接 PyCharm 原服务并验证首页。
