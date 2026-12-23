package com.deco.app

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.webkit.WebView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.result.contract.ActivityResultContracts
import androidx.lifecycle.DefaultLifecycleObserver
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleOwner
import androidx.webkit.WebMessageCompat
import androidx.webkit.WebViewCompat
import androidx.webkit.WebViewFeature
import org.json.JSONObject
import java.io.File
import java.util.Base64
import java.util.Collections
import java.util.WeakHashMap
import java.util.concurrent.Executors

class ExcelDownloads(
    private val activity: ComponentActivity,
    private val policy: WebNavigationPolicy,
    private val onError: (String) -> Unit,
    savedState: Bundle? = null,
) : AutoCloseable {
    private data class ReadyFile(val file: File, val filename: String, val mime: String)

    private val cacheDirectory = File(activity.cacheDir, "excel-downloads")
    private val executor = Executors.newSingleThreadExecutor()
    private val main = Handler(Looper.getMainLooper())
    private val webViews = Collections.newSetFromMap(WeakHashMap<WebView, Boolean>())
    private val safeMessages = WebViewFeature.isFeatureSupported(WebViewFeature.WEB_MESSAGE_LISTENER)
    private val script by lazy {
        activity.assets.open("admin-downloads.js").bufferedReader().use { it.readText() }
            .replace("__DECO_ORIGIN__", JSONObject.quote(policy.origin))
    }
    @Volatile private var closed = false
    private var ready: ReadyFile? = restore(savedState)
    private var busy = ready != null
    private var awaitingResult = ready != null && savedState?.getBoolean(STATE_CHOOSER) == true
    private var copying = false
    private var savedPath: String? = null
    private var sourceView: WebView? = null

    private val createDocument = activity.registerForActivityResult(
        object : ActivityResultContracts.CreateDocument("*/*") {
            override fun createIntent(context: Context, input: String): Intent =
                super.createIntent(context, input).setType(ready?.mime ?: DownloadRules.XLSX_MIME)
        },
    ) { uri ->
        if (!closed) documentSelected(uri)
    }
    private val lifecycleObserver = object : DefaultLifecycleObserver {
        override fun onStart(owner: LifecycleOwner) {
            if (ready != null && !awaitingResult && !copying) launchSave()
        }
    }

    init {
        activity.lifecycle.addObserver(lifecycleObserver)
    }

    fun attach(webView: WebView) {
        if (closed || !webViews.add(webView)) return
        if (safeMessages) {
            WebViewCompat.addWebMessageListener(webView, BRIDGE_NAME, setOf(policy.origin)) { view, message, origin, mainFrame, _ ->
                if (closed || view !in webViews || !DownloadRules.acceptsMessage(policy, origin.toString(), view.url, mainFrame)) return@addWebMessageListener
                if (message.type != WebMessageCompat.TYPE_STRING) {
                    report(view, "Excel 保存消息无效，请重试。", false)
                    return@addWebMessageListener
                }
                if (busy) {
                    report(view, "已有 Excel 正在保存，请先完成或取消。", view !== sourceView)
                    return@addWebMessageListener
                }
                val payload = message.data
                if (payload == null || payload.length > DownloadRules.MAX_ENCODED_CHARS + 2048) {
                    report(view, "Excel 超过 20 MiB 或保存消息无效。", true)
                    return@addWebMessageListener
                }
                busy = true
                sourceView = view
                prepare(payload, view)
            }
        }
        webView.setDownloadListener { url, _, _, mime, _ ->
            if (closed) return@setDownloadListener
            if (!policy.isTrusted(webView.url.orEmpty()) || !policy.isTrusted(url)) {
                onError("只能保存当前网站的 Excel 附件。")
            } else if (DownloadRules.excelMime(mime.orEmpty()) == null) {
                onError("此附件不是 Excel，无法在 App 中保存。")
            } else if (!safeMessages) {
                onError("请更新 Android 系统 WebView 后再导出 Excel。")
            } else {
                webView.evaluateJavascript(script, null)
                webView.evaluateJavascript("window.__decoExcelDownloads.downloadGet(${JSONObject.quote(url)});", null)
            }
        }
    }

    fun onPageFinished(webView: WebView) {
        if (!closed && webView in webViews && policy.isInquiryList(webView.url.orEmpty())) {
            webView.evaluateJavascript(script, null)
            if (busy && (sourceView == null || sourceView === webView)) {
                sourceView = webView
                webView.evaluateJavascript("window.__decoExcelDownloads.setPending();", null)
            }
        }
    }

    fun saveState(outState: Bundle) {
        val pending = ready ?: return
        if (copying) return
        outState.putString(STATE_PATH, pending.file.absolutePath)
        outState.putString(STATE_NAME, pending.filename)
        outState.putString(STATE_MIME, pending.mime)
        outState.putBoolean(STATE_CHOOSER, awaitingResult)
        savedPath = pending.file.absolutePath
    }

    private fun restore(state: Bundle?): ReadyFile? {
        val path = state?.getString(STATE_PATH) ?: return null
        val name = state.getString(STATE_NAME) ?: return null
        val mime = DownloadRules.excelMime(state.getString(STATE_MIME).orEmpty()) ?: return null
        return try {
            val file = File(path).canonicalFile
            if (file.parentFile != cacheDirectory.canonicalFile || !file.name.startsWith("export-") || !file.isFile || !DownloadRules.isDecodedSizeAllowed(file.length())) null
            else ReadyFile(file, DownloadRules.safeFilename(name, mime), mime)
        } catch (_: Exception) {
            null
        }
    }

    private fun prepare(payload: String, webView: WebView) {
        executor.execute {
            var file: File? = null
            try {
                val json = JSONObject(payload)
                val fields = json.keys().asSequence().toSet()
                require(fields == setOf("type", "filename", "mime", "base64") && json.opt("type") == "saveExcel")
                val mimeValue = json.opt("mime") as? String ?: error("mime")
                require(mimeValue.length <= 256)
                val mime = DownloadRules.excelMime(mimeValue) ?: error("mime")
                val filenameValue = json.opt("filename") as? String ?: error("filename")
                require(filenameValue.length <= 1024)
                val encoded = json.opt("base64") as? String ?: error("base64")
                require(DownloadRules.isBase64Allowed(encoded))
                val bytes = Base64.getDecoder().decode(encoded)
                require(DownloadRules.isDecodedSizeAllowed(bytes.size.toLong()))
                check(!closed)
                check(cacheDirectory.isDirectory || cacheDirectory.mkdirs())
                file = File.createTempFile("export-", ".tmp", cacheDirectory)
                file.outputStream().use { it.write(bytes) }
                val prepared = ReadyFile(file, DownloadRules.safeFilename(filenameValue, mime), mime)
                main.post {
                    if (closed || activity.isDestroyed || webView !in webViews || !policy.isTrusted(webView.url.orEmpty())) {
                        prepared.file.delete()
                        if (!closed) reset()
                    } else {
                        ready = prepared
                        launchSave()
                    }
                }
            } catch (_: Exception) {
                file?.delete()
                main.post {
                    if (!closed && !activity.isDestroyed) {
                        report(webView, "Excel 保存失败：文件无效、超过 20 MiB 或临时存储不可用，请重试。", true)
                        reset()
                    }
                }
            }
        }
    }

    private fun launchSave() {
        val pending = ready ?: return
        if (closed || activity.isDestroyed || awaitingResult || copying || !activity.lifecycle.currentState.isAtLeast(Lifecycle.State.STARTED)) return
        try {
            awaitingResult = true
            createDocument.launch(pending.filename)
        } catch (_: Exception) {
            pending.file.delete()
            report(sourceView, "无法打开系统文件保存器，请重试。", true)
            reset()
        }
    }

    private fun documentSelected(uri: Uri?) {
        val pending = ready ?: return
        awaitingResult = false
        if (uri == null) {
            pending.file.delete()
            report(sourceView, "已取消 Excel 保存。", true, false)
            reset()
            return
        }
        copying = true
        val resolver = activity.contentResolver
        executor.execute {
            var success = false
            try {
                pending.file.inputStream().use { input ->
                    val output = resolver.openOutputStream(uri, "wt") ?: error("output")
                    output.use { input.copyTo(it) }
                }
                success = true
            } catch (_: Exception) {
                // The picker URI belongs to the user; only the private cache is deleted.
            } finally {
                pending.file.delete()
            }
            main.post {
                if (!closed && !activity.isDestroyed) {
                    report(sourceView, if (success) "Excel 已保存。" else "Excel 写入失败，请选择其他位置重试。", true, !success)
                    reset()
                }
            }
        }
    }

    private fun report(view: WebView?, message: String, complete: Boolean, error: Boolean = true) {
        if (closed || activity.isDestroyed) return
        if (view != null && view in webViews && policy.isTrusted(view.url.orEmpty())) {
            val method = if (complete) "complete" else "showStatus"
            view.evaluateJavascript("if(window.__decoExcelDownloads)window.__decoExcelDownloads.$method(${JSONObject.quote(message)},$error);", null)
        }
        if (error) onError(message) else Toast.makeText(activity, message, Toast.LENGTH_SHORT).show()
    }

    private fun reset() {
        ready = null
        busy = false
        copying = false
        awaitingResult = false
        savedPath = null
        sourceView = null
    }

    override fun close() {
        if (closed) return
        closed = true
        activity.lifecycle.removeObserver(lifecycleObserver)
        webViews.forEach {
            runCatching {
                if (safeMessages) WebViewCompat.removeWebMessageListener(it, BRIDGE_NAME)
                it.setDownloadListener(null)
            }
        }
        webViews.clear()
        val preserve = activity.isChangingConfigurations && ready?.file?.absolutePath == savedPath
        if (!preserve && !copying) ready?.file?.delete()
        sourceView = null
        // A chosen document finishes copying without touching a destroyed Activity.
        executor.shutdown()
    }

    private companion object {
        const val BRIDGE_NAME = "DecoExcel"
        const val STATE_PATH = "deco.excel.path"
        const val STATE_NAME = "deco.excel.name"
        const val STATE_MIME = "deco.excel.mime"
        const val STATE_CHOOSER = "deco.excel.chooser"
    }
}
