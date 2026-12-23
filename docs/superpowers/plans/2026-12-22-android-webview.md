# Android WebView Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 交付在 Android 模拟器安装运行的 DECO debug APK，复用官网和青雾后台，走通顾客、管理员、图片上传和 Excel 保存。

**Architecture:** 一个 Kotlin Activity 承载主 WebView 与受控关联对象弹窗。WebNavigationPolicy 统一来源判定；ExcelDownloads 通过限定来源的 WebKit 消息与系统保存器处理 POST Excel，保留原 Django 表单、Cookie、CSRF 和权限。

**Tech Stack:** Kotlin / Android Views / SDK 37.0 / minSdk 26 / AGP 9.5.3 / Gradle 9.6.0 / AndroidX Activity 1.13.1 / WebKit 1.18.0 / JUnit 4.13.2。

**Spec:** `docs/superpowers/specs/2026-12-22-android-webview-design.md`；用户已确认，方案提交 `eccc4be`。

## Global Constraints

- 使用开发分支 `codex/requirements-implementation`，不合并 main，不提交用户 `.idea`、数据库、密码、Cookie、SDK 路径或 APK 构建产物。
- App 名称 DECO，Android Studio 打开 `android/`，PyCharm 继续打开 Django 项目根目录。
- 默认 `http://10.0.2.2:8000/`，可通过 Gradle 属性 `decoBaseUrl` 覆盖；HTTP 仅 debug 放行主机 10.0.2.2，release 不放行。
- 后端启动环境提供 `DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,10.0.2.2`，不修改业务 API、权限或 CSRF。
- 顾客无需新建账户；管理员使用真实 Django 登录，销售/运营权限保持现状。
- Excel 是原 action POST 响应，不能重新 GET；只接收可信来源主页面的 Excel 保存消息，解码大小上限 20 MiB。
- 系统选图/保存文件、取消、错误反馈、关联对象 opener 弹窗、返回键、旋转、会话与本地清单均需保持可用。
- 原生下载桥没有通用执行能力，不忽略证书错误，不扩大存储或拨号权限。
- 在隔离的验收数据库进行写入验证，代码修改后更新 graphify 图谱。

## 文件与接口

根 agent 负责 Gradle/manifest/主题/图标、WebNavigationPolicy 与测试、构建与模拟器验证、文档和 Git。页面 worker 只写 AppActivity.kt 与 strings.xml。下载 worker 只写 ExcelDownloads.kt、DownloadRules.kt、assets/admin-downloads.js 与 DownloadRulesTest.kt。两名 worker 不修改 Gradle、不运行构建、不提交或更新图谱。

```kotlin
package com.deco.app

class WebNavigationPolicy(baseUrl: String) {
    val homeUrl: String
    val origin: String
    fun isTrusted(url: String): Boolean
    fun isInquiryList(url: String): Boolean
}

class ExcelDownloads(
    activity: androidx.activity.ComponentActivity,
    policy: WebNavigationPolicy,
    onError: (String) -> Unit,
    savedState: android.os.Bundle? = null,
) : AutoCloseable {
    fun attach(webView: android.webkit.WebView)
    fun onPageFinished(webView: android.webkit.WebView)
    fun saveState(outState: android.os.Bundle)
    override fun close()
}
```

上述块为接口契约，具体实现归以下任务。关闭下载组件时，旋转保留已准备的私有临时文件；完成保存、取消、普通销毁则清理。保存状态只含受控临时文件路径与文件名，不把文件内容放入 Bundle。

## Task 1: 可构建工程与来源规则

**Files:** `android/{settings.gradle.kts,build.gradle.kts,gradle.properties,.gitignore,gradlew,gradlew.bat,gradle/wrapper/*}`；`android/app/build.gradle.kts`；main manifest、network_security_config、debug 同名覆盖 XML、主题/颜色/图标；WebNavigationPolicy.kt 与 WebNavigationPolicyTest.kt。

- [x] 写 JUnit 测试：同来源的产品/admin URL 允许；端口不匹配、恶意后缀域名、userinfo、file/javascript 地址拒绝；默认端口规范化；仅询盘列表路径识别为 export 页面。

```kotlin
val policy = WebNavigationPolicy("http://10.0.2.2:8000/")
assertTrue(policy.isTrusted("http://10.0.2.2:8000/admin/"))
assertFalse(policy.isTrusted("http://10.0.2.2.evil:8000/admin/"))
assertFalse(policy.isTrusted("http://user@10.0.2.2:8000/admin/"))
assertFalse(policy.isInquiryList("http://10.0.2.2:8000/admin/catalog/inquiry/1/change/"))
```

- [x] 实现 policy：用 java.net.URI 解析，拒绝 userinfo，比较 scheme/host/有效端口，不用 startsWith 判定 URL；根地址无 query/fragment 且路径为 `/`，输出 homeUrl 与 origin。
- [x] Gradle 固定上述版本；AGP 自带 Kotlin，不再重复应用 Kotlin Android 插件。Java/Kotlin 字节码目标 17，compile SDK 37.0，target SDK 37。默认基础地址从 property 读取并正确转义 BuildConfig 字符串。
- [x] 下载官方 Gradle 9.6.0 ZIP 与 SHA256，校验后在临时空工程生成官方 wrapper，复制至 android，distribution 指向 downloads.gradle.org 并固定 distributionSha256Sum。
- [x] Main Manifest 只请求 INTERNET；debug 在 Android17 访问10.0.2.2前请求 ACCESS_LOCAL_NETWORK，主 Activity launcher exported，application 关闭备份，使用青雾主题和 DECO 图标。main 网络配置默认拒绝 HTTP，debug XML 只放行 10.0.2.2。local.properties 仅本地生成并忽略。
- [x] 在页面/下载文件到位后运行 `:app:testDebugUnitTest :app:assembleDebug :app:lintDebug`，检查 APK 与测试结果。

## Task 2: 页面、文件选择与受控窗口

**Files:** `android/app/src/main/java/com/deco/app/AppActivity.kt`、`android/app/src/main/res/values/strings.xml`。

- [x] 实现单 Activity，原生加载条/中文错误面板/重试按钮。调用 `enableEdgeToEdge` 并处理 systemBars/ime Insets，按系统字体缩放，控件有可访问名称。
- [x] 创建 policy 与 ExcelDownloads；每个可信 WebView 配置 JavaScript、DOM storage、第一方 Cookie、禁第三方 Cookie与文件跨域访问；绑定下载组件，不另写登录页。

```kotlin
val policy = WebNavigationPolicy(BuildConfig.DECO_BASE_URL)
downloads = ExcelDownloads(this, policy, ::showError, savedInstanceState)
downloads.attach(mainWebView)
mainWebView.webViewClient = object : android.webkit.WebViewClient() {
    override fun onPageFinished(view: android.webkit.WebView, url: String) {
        downloads.onPageFinished(view)
    }
}
```

- [x] WebViewClient 仅允许同来源页面，tel 用 ACTION_DIAL，外部 HTTP(S) 用浏览器，有错误时明确提示；file/javascript 等不作为导航开放。仅主页面连接失败显示原生错误，403/404及表单错误留在网页；SSL handler.cancel。
- [x] WebChromeClient.onShowFileChooser 使用 ActivityResultContracts.StartActivityForResult、FileChooserParams.createIntent/parseResult；支持取消/多选，旧 callback 接收 null 后替换，销毁时取消。
- [x] onCreateWindow 使用 WebViewTransport 建受控 Dialog 子 WebView，保留 opener；允许初始化 about:blank，后续导航限制同来源；onCloseWindow 关闭并销毁对应窗口。
- [x] 返回键：子窗口 → 网页 dialog → 网页历史 → Activity 退出。saveState/restoreState 保留网页历史，下载保存状态传入 outState；普通销毁清理 WebView 和回调。
- [x] 真模拟器检查加载失败/重试、浏览/筛选/清单/咨询、管理员登录/退出、上传和分类弹窗、返回/旋转。

## Task 3: POST Excel 与系统保存

**Files:** `ExcelDownloads.kt`、`DownloadRules.kt`、`android/app/src/main/assets/admin-downloads.js`、`android/app/src/test/java/com/deco/app/DownloadRulesTest.kt`。

- [x] 写纯 JVM 规则测试：错误来源/非主页面拒绝；20 MiB 上界与超限；Excel MIME 规范化；去掉路径/control 字符、文件名空值回退 `.xlsx`；编码后尺寸先检查再解码。
- [x] ExcelDownloads 用 WebViewCompat.addWebMessageListener，allowedOriginRules 只有 policy.origin；校验 sourceOrigin 与 isMainFrame 及当前可信页面，拒绝非法消息。Feature 不支持则提示更新 WebView，不回退到 addJavascriptInterface。
- [x] JS 只拦截可信询盘列表 `#changelist-form` 的 export_inquiries 提交。按 submitter index 获取真正选中的 action，使用 FormData(form, submitter) 保留字段/按钮和 action，fetch 原 action URL、POST、same-origin Cookie，保留 CSRF。其他 action/保存照常执行。

```javascript
const response = await fetch(form.action, {
  method: 'POST', body: new FormData(form, event.submitter),
  credentials: 'same-origin',
});
```

- [x] 仅成功、同来源 Excel 附件读取 body，校验 20 MiB 后 base64 传限定消息对象；错误/取消/重复点击有可见反馈。注入每份 document 仅一次；普通可信 GET Excel 可走同一保存流程。
- [x] 原生端后台线程解析/解码写私有 cache 临时文件，主线程启动 CreateDocument；URI 返回后写文件，取消/失败清理；并发下载有 busy 反馈，不覆盖未完成选择。旋转通过路径/文件名状态恢复，普通关闭清理。不能把 Cookie/文件内容输出到日志。
- [x] 模拟器执行原 action，系统保存到 Downloads，adb 拉回文件，用 openpyxl 验证真实 Excel 内容、操作人与时间水印。

## Task 4: 集成、验收与交付

**Files:** `android/README.md`、`docs/android-progress.md`、`docs/android-verification.md`、AGENTS.md 的进展；构建产物仅忽略目录。

- [x] 本地创建独立验收 SQLite 与开发 settings 模块，准备示例产品、询盘、角色和管理员，启动单独端口；通过 Gradle property 指向该端口。所有修改/上传/状态测试使用隔离库。
- [x] 启动现有 AVD，安装 APK，通过 adb 与 WebView 调试验证 Task 2/3 所列流程，截图保存为本地验收产物。debug 开 WebView 调试，release 关闭。
- [x] 编译默认 8000 地址的最终 debug APK，再做启动/首页 smoke；记录 assemble、unit、lint 与必要 Django/Node 验证实际结果。遇到失败定位根因并修正，不重复提交业务动作。
- [x] 独立代码审查来源/消息/下载/生命周期和权限；修复重要发现并做覆盖验证。
- [x] 文档给出 Android Studio 打开 android、SDK/JDK、带 ALLOWED_HOSTS 的 PyCharm 启动命令、模拟器运行和 APK 位置。更新进展，运行 `graphify update .`。
- [x] 提交/发布开发分支，同步 PyCharm 副本保留 `.idea`，交付 APK 和预览图，不合并 main。

## 自检

四个任务覆盖已确认 spec 的工程、连接、角色、页面/上传/弹窗/返回、POST 下载、安全边界和验收要求。Task 2/3 通过明确接口协作，文件不重叠；Gradle/构建由 root 单独执行。主服务与隔离验收服务分开，最后 APK 回到默认8000。没有新增后台业务接口或生产配置变更。
