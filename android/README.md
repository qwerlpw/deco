# DECO Android 第一版

一个 Kotlin WebView App，复用现有官网和青雾管理后台。顾客不需要账户；管理员使用 Django 中已有的账号。电脑上的 Django 服务运行时，Android Studio 模拟器才能使用本地版本。

## 打开与运行

1. PyCharm 打开仓库根目录（有 `manage.py` 的目录）。Android Studio 选择 **Open**，打开该仓库的 **android** 目录，等待 Gradle Sync。
2. Android Studio 使用内置 JDK（Settings → Build Tools → Gradle → Gradle JDK），安装 Android SDK 37.0、Build Tools 36.0.0。工程使用 AGP 9.5.3 / Gradle 9.6.0；最低 Android 8.0。
3. 继续使用你的一键启动 `manage.py start_local`（已支持模拟器 Host）；或选择仓库提供的 PyCharm 配置 **DECO App 后端**。只运行一个 8000 服务。也可以在已启用项目虚拟环境的终端执行：

```bash
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,10.0.2.2 python manage.py runserver 127.0.0.1:8000
```

4. 在 Android Studio 选择 Android 模拟器与 **app** 配置，点击运行。Android 17 首次运行会请求“附近设备 / 局域网”权限，请允许以连接电脑本地服务。App 默认连接 `http://10.0.2.2:8000/`；模拟器的 `10.0.2.2` 指向电脑。
5. 官网菜单或页脚的“管理员入口”进入 `/admin/`。使用本地 Django 账号登录；App 不预填、不硬编码密码。

`local.properties` 由 Android Studio 生成，本机 SDK 路径不进入 Git。PyCharm 与 Android Studio 是同一仓库的两个工程入口，不需要复制 Django 代码到 Android 工程。

旧代码启动的服务若没有允许 `10.0.2.2`，App 会显示 Django 400 / DisallowedHost。更新代码后重新运行 `start_local`，或使用上述配置；仅重新安装 APK 不会更改 Django 的启动环境。

## 构建与检查

在 `android/` 运行（命令行需要设置 `JAVA_HOME` 到 Android Studio 的内置 JDK）：

```bash
./gradlew :app:testDebugUnitTest :app:assembleDebug :app:lintDebug
```

APK 位于 `app/build/outputs/apk/debug/app-debug.apk`。可把它拖到已启动的 Android 模拟器安装；构建产物不进入 Git。

仓库已有 Node 环境时，在 `android/` 运行导出脚本的回归检查：

```bash
node --test app/src/test/js/admin-downloads.test.cjs
```

这项检查覆盖 Django 同名 action 控件、原 POST 地址/筛选/选中行/CSRF/index、重复点击，以及附件和大小错误反馈。

覆盖服务地址用于独立验收或后续 HTTPS 部署：

```bash
./gradlew :app:assembleDebug -PdecoBaseUrl=http://10.0.2.2:8001/
./gradlew :app:assembleRelease -PdecoBaseUrl=https://your-domain.example/
```

只接受 HTTP(S) 根地址。Debug 仅对 `10.0.2.2` 放行 HTTP；release 需要 HTTPS，并需另行配置正式签名。当前交付是本地模拟器 debug 版本。

如果本机 Gradle 全局代理指向 Charles，且提示 PKIX / 插件无法解析，可在此次构建覆盖代理：

```bash
JAVA_OPTS='-Dhttps.proxyHost= -Dhttp.proxyHost=' ./gradlew -Dhttps.proxyHost= -Dhttp.proxyHost= :app:assembleDebug
```

也可在 Android Studio 的 HTTP Proxy 与本机 `~/.gradle/gradle.properties` 检查代理设置；不要关闭证书校验。

## 文件、返回与会话

- 上传图片调用系统文件选择器，支持网页要求的单选/多选；取消后仍可重新选择。不申请全盘相册权限。
- Android 17 / target 37 对局域网强制权限校验。仅 debug 声明 `ACCESS_LOCAL_NETWORK`，只在连接 `10.0.2.2` 时请求；正式 HTTPS 版本不声明该开发权限。依据：[Android 本地网络权限](https://developer.android.com/privacy-and-security/local-network-permission)。
- 询盘导出保留 Django 原 action POST、筛选、选中行、Cookie 和 CSRF，通过系统保存器选择 Excel 保存位置。最大 20 MiB；取消或失败会反馈。
- 后台关联分类弹窗保留 `window.opener`；返回先关闭子窗口，再关闭网页 dialog、返回历史。旋转恢复主页面历史，关联子窗口会关闭。
- 登录会话和意向清单使用系统 WebView 的第一方 Cookie / DOM storage。外部网页由浏览器打开，电话链接进入拨号界面。
- 连接失败显示重试页；重试使用 GET，避免重复提交管理表单。

验收记录见 `../docs/android-verification.md`。开发分支为 `codex/requirements-implementation`，用户验收后才合并 main。
