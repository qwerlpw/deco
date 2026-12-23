package com.deco.app

import android.app.Dialog
import android.Manifest
import android.content.ActivityNotFoundException
import android.content.pm.PackageManager
import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.net.http.SslError
import android.os.Bundle
import android.os.Build
import android.os.Message
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.webkit.CookieManager
import android.webkit.SslErrorHandler
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.OnBackPressedCallback
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import java.io.ByteArrayInputStream
import java.util.Locale
import kotlin.math.roundToInt

class AppActivity : ComponentActivity() {
    private val policy = WebNavigationPolicy(BuildConfig.DECO_BASE_URL)
    private lateinit var downloads: ExcelDownloads
    private lateinit var mainPage: Page
    private val popups = mutableListOf<Page>()
    private var fileCallback: ValueCallback<Array<Uri>>? = null
    private var fileChooserView: WebView? = null
    private var fileChooserActive = false
    private var handlingBack = false
    private var destroyed = false
    private var localNetworkPending = false
    private var localNetworkUrl: String? = null

    private val localNetworkPermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { allowed ->
        localNetworkPending = false
        val url = localNetworkUrl?.takeIf(policy::isTrusted) ?: policy.homeUrl
        localNetworkUrl = null
        if (allowed) mainPage.webView.loadUrl(url) else mainPage.showConnectionError(url, needsPermission = true)
    }

    private val fileChooser = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult(),
    ) { result ->
        val callback = fileCallback
        fileCallback = null
        fileChooserView = null
        fileChooserActive = false
        val selected = WebChromeClient.FileChooserParams.parseResult(result.resultCode, result.data)
        val valid = selected?.takeIf { uris -> uris.isNotEmpty() && uris.all(::canUpload) }
        if (selected != null && valid == null) showError(getString(R.string.invalid_file_selection))
        callback?.onReceiveValue(valid)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT),
        )
        window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG)
        CookieManager.getInstance().setAcceptCookie(true)
        // Register the document launcher before the Activity reaches STARTED.
        downloads = ExcelDownloads(this, policy, ::showError, savedInstanceState)
        mainPage = Page(isPopup = false)
        setContentView(mainPage.root)
        localNetworkPending = savedInstanceState?.getBoolean(STATE_NETWORK_PENDING) == true
        localNetworkUrl = savedInstanceState?.getString(STATE_NETWORK_URL)?.takeIf(policy::isTrusted)

        val savedUrl = savedInstanceState?.getString(STATE_URL)
        val webState = savedInstanceState?.getBundle(STATE_WEBVIEW)
        val restored = savedUrl != null && policy.isTrusted(savedUrl) && webState != null &&
            mainPage.webView.restoreState(webState) != null
        if (!restored) loadMainUrl(localNetworkUrl ?: policy.homeUrl)
        savedInstanceState?.getString(STATE_FAILED_URL)?.takeIf(policy::isTrusted)?.let { url ->
            mainPage.webView.stopLoading()
            mainPage.showConnectionError(url)
        }

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                popups.lastOrNull()?.let { closePopup(it); return }
                if (handlingBack) return
                handlingBack = true
                mainPage.webView.evaluateJavascript(
                    """
                    (() => {
                      const dialogs = document.querySelectorAll('dialog[open]');
                      const dialog = dialogs[dialogs.length - 1];
                      if (!dialog) return false;
                      dialog.close();
                      return true;
                    })()
                    """.trimIndent(),
                ) { closed ->
                    handlingBack = false
                    if (destroyed || closed == "true") return@evaluateJavascript
                    if (mainPage.webView.canGoBack()) mainPage.webView.goBack() else finish()
                }
            }
        })
    }

    private inner class Page(val isPopup: Boolean) {
        val root = LinearLayout(this@AppActivity).apply {
            orientation = LinearLayout.VERTICAL
            setBackgroundColor(getColor(R.color.deco_background))
        }
        val webView = WebView(this@AppActivity)
        private val progress = ProgressBar(
            this@AppActivity, null, android.R.attr.progressBarStyleHorizontal,
        ).apply {
            max = 100
            progressTintList = ColorStateList.valueOf(getColor(R.color.deco_primary))
            contentDescription = getString(R.string.loading_page)
        }
        private val errorPanel = ScrollView(this@AppActivity).apply {
            isFillViewport = true
            visibility = View.GONE
            setBackgroundColor(getColor(R.color.deco_background))
        }
        private val errorTitle = TextView(this@AppActivity).apply {
            setText(R.string.connection_error_title)
            setTextColor(getColor(R.color.deco_ink))
            textSize = 22f
            setTypeface(typeface, Typeface.BOLD)
            gravity = Gravity.CENTER
            accessibilityLiveRegion = View.ACCESSIBILITY_LIVE_REGION_POLITE
            ViewCompat.setAccessibilityHeading(this, true)
        }
        private val retryButton = Button(this@AppActivity).apply {
            setText(R.string.retry)
            minHeight = dp(48)
            backgroundTintList = ColorStateList.valueOf(getColor(R.color.deco_primary))
            setTextColor(Color.WHITE)
            setOnClickListener {
                // A failed request may have been POST; retry is always a fresh GET.
                val url = failedUrl?.takeIf(policy::isTrusted) ?: policy.homeUrl
                if (isPopup) webView.loadUrl(url) else loadMainUrl(url)
            }
        }
        var dialog: Dialog? = null
        private val errorMessage = TextView(this@AppActivity).apply {
            setText(R.string.connection_error_message)
            setTextColor(getColor(R.color.deco_ink))
            textSize = 16f
            gravity = Gravity.CENTER
        }
        var failedUrl: String? = null
            private set
        private var startedUrl: String? = null
        private var initializingBlank = isPopup

        init {
            ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
                val safe = insets.getInsets(
                    WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime(),
                )
                view.setPadding(safe.left, safe.top, safe.right, safe.bottom)
                WindowInsetsCompat.CONSUMED
            }
            if (isPopup) {
                val header = LinearLayout(this@AppActivity).apply { gravity = Gravity.END }
                header.addView(Button(this@AppActivity).apply {
                    setText(R.string.close_window)
                    minHeight = dp(48)
                    setOnClickListener { closePopup(this@Page) }
                })
                root.addView(header, LinearLayout.LayoutParams(MATCH, WRAP))
            }
            root.addView(progress, LinearLayout.LayoutParams(MATCH, dp(3)))
            val content = FrameLayout(this@AppActivity)
            content.addView(webView, FrameLayout.LayoutParams(MATCH, MATCH))
            val errorContent = LinearLayout(this@AppActivity).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.CENTER
                setPadding(dp(28), dp(24), dp(28), dp(24))
            }
            errorContent.addView(errorTitle, LinearLayout.LayoutParams(MATCH, WRAP))
            errorContent.addView(errorMessage, LinearLayout.LayoutParams(MATCH, WRAP).apply { topMargin = dp(16) })
            errorContent.addView(retryButton, LinearLayout.LayoutParams(WRAP, WRAP).apply {
                topMargin = dp(24)
            })
            errorPanel.addView(errorContent, ViewGroup.LayoutParams(MATCH, WRAP))
            content.addView(errorPanel, FrameLayout.LayoutParams(MATCH, MATCH))
            root.addView(content, LinearLayout.LayoutParams(MATCH, 0, 1f))
            configureWebView(webView)
            downloads.attach(webView)
            webView.webViewClient = object : WebViewClient() {
                override fun shouldInterceptRequest(
                    view: WebView, request: WebResourceRequest,
                ): WebResourceResponse? {
                    // POST navigation skips shouldOverrideUrlLoading; block its network request too.
                    if (request.isForMainFrame && !isAllowed(request.url.toString())) {
                        return WebResourceResponse("text/plain", "UTF-8", ByteArrayInputStream(ByteArray(0)))
                    }
                    return null
                }

                override fun shouldOverrideUrlLoading(
                    view: WebView, request: WebResourceRequest,
                ): Boolean = handleNavigation(request.url.toString(), request.isForMainFrame)

                @Suppress("DEPRECATION")
                override fun shouldOverrideUrlLoading(view: WebView, url: String): Boolean =
                    handleNavigation(url, isMainFrame = true)

                override fun onPageStarted(view: WebView, url: String, favicon: android.graphics.Bitmap?) {
                    if (!isAllowed(url)) {
                        view.stopLoading()
                        handleNavigation(url, isMainFrame = true)
                        return
                    }
                    if (policy.isTrusted(url)) initializingBlank = false
                    startedUrl = url
                    failedUrl = null
                    errorPanel.visibility = View.GONE
                    webView.visibility = View.VISIBLE
                    progress.progress = 0
                    progress.visibility = View.VISIBLE
                }

                override fun onPageFinished(view: WebView, url: String) {
                    progress.visibility = View.GONE
                    if (failedUrl == null && policy.isTrusted(url)) downloads.onPageFinished(view)
                }

                override fun onReceivedError(
                    view: WebView, request: WebResourceRequest, error: WebResourceError,
                ) {
                    val url = request.url.toString()
                    if (request.isForMainFrame && policy.isTrusted(url) &&
                        error.errorCode in CONNECTION_ERRORS
                    ) showConnectionError(url)
                }

                override fun onReceivedSslError(view: WebView, handler: SslErrorHandler, error: SslError) {
                    handler.cancel()
                    if (error.url == startedUrl && policy.isTrusted(error.url)) {
                        showConnectionError(error.url)
                    }
                }
                // HTTP errors and form validation remain visible in the original webpage.
            }
            webView.webChromeClient = object : WebChromeClient() {
                override fun onProgressChanged(view: WebView, newProgress: Int) {
                    progress.progress = newProgress
                    progress.visibility = if (failedUrl == null && newProgress < 100) {
                        View.VISIBLE
                    } else View.GONE
                }

                override fun onShowFileChooser(
                    view: WebView, callback: ValueCallback<Array<Uri>>, params: FileChooserParams,
                ): Boolean {
                    cancelFileCallback()
                    if (destroyed || !policy.isTrusted(view.url.orEmpty())) {
                        callback.onReceiveValue(null)
                        return true
                    }
                    if (fileChooserActive) {
                        callback.onReceiveValue(null)
                        showError(getString(R.string.file_chooser_busy))
                        return true
                    }
                    fileCallback = callback
                    fileChooserView = view
                    try {
                        val intent = params.createIntent().apply {
                            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, params.mode == FileChooserParams.MODE_OPEN_MULTIPLE)
                        }
                        fileChooserActive = true
                        fileChooser.launch(intent)
                    } catch (_: ActivityNotFoundException) {
                        failFileChooser()
                    } catch (_: SecurityException) {
                        failFileChooser()
                    }
                    return true
                }

                override fun onCreateWindow(
                    view: WebView, isDialog: Boolean, isUserGesture: Boolean, resultMsg: Message,
                ): Boolean {
                    if (destroyed || !isUserGesture || !policy.isTrusted(view.url.orEmpty())) return false
                    val transport = resultMsg.obj as? WebView.WebViewTransport ?: return false
                    val child = createPopup()
                    transport.webView = child.webView
                    resultMsg.sendToTarget()
                    return true
                }

                override fun onCloseWindow(window: WebView) {
                    popups.firstOrNull { it.webView === window }?.let(::closePopup)
                }
            }
        }

        private fun isAllowed(url: String): Boolean = policy.isTrusted(url) ||
            (isPopup && initializingBlank && url == "about:blank")

        private fun handleNavigation(url: String, isMainFrame: Boolean): Boolean {
            if (isAllowed(url)) return false
            if (!isMainFrame) return true
            val uri = Uri.parse(url)
            when (uri.scheme?.lowercase(Locale.ROOT)) {
                "tel" -> openExternal(Intent(Intent.ACTION_DIAL, uri), R.string.no_dialer)
                "http", "https" -> openExternal(
                    Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE),
                    R.string.no_browser,
                )
                else -> showError(getString(R.string.unsupported_link))
            }
            if (isPopup && initializingBlank) closePopup(this)
            return true
        }

        fun showConnectionError(url: String, needsPermission: Boolean = false) {
            failedUrl = url
            errorTitle.setText(if (needsPermission) R.string.local_network_title else R.string.connection_error_title)
            errorMessage.setText(if (needsPermission) R.string.local_network_message else R.string.connection_error_message)
            progress.visibility = View.GONE
            webView.visibility = View.INVISIBLE
            errorPanel.visibility = View.VISIBLE
            retryButton.requestFocus()
            errorTitle.announceForAccessibility(getString(R.string.connection_error_title))
        }

        fun destroy() {
            if (fileChooserView === webView) cancelFileCallback()
            webView.stopLoading()
            webView.webChromeClient = null
            webView.webViewClient = WebViewClient()
            (webView.parent as? ViewGroup)?.removeView(webView)
            webView.destroy()
        }
    }

    private fun loadMainUrl(url: String) {
        if (BuildConfig.DEBUG && Build.VERSION.SDK_INT >= 37 && Uri.parse(policy.homeUrl).host == "10.0.2.2" &&
            checkSelfPermission(Manifest.permission.ACCESS_LOCAL_NETWORK) != PackageManager.PERMISSION_GRANTED) {
            localNetworkUrl = url
            mainPage.showConnectionError(url, needsPermission = true)
            if (!localNetworkPending) {
                localNetworkPending = true
                localNetworkPermission.launch(Manifest.permission.ACCESS_LOCAL_NETWORK)
            }
        } else mainPage.webView.loadUrl(url)
    }

    @Suppress("DEPRECATION", "SetJavaScriptEnabled")
    private fun configureWebView(webView: WebView) {
        webView.setBackgroundColor(getColor(R.color.deco_background))
        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            setSupportMultipleWindows(true)
            javaScriptCanOpenWindowsAutomatically = false
            allowFileAccess = false
            allowContentAccess = false
            allowFileAccessFromFileURLs = false
            allowUniversalAccessFromFileURLs = false
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            safeBrowsingEnabled = true
            builtInZoomControls = true
            displayZoomControls = false
            textZoom = (resources.configuration.fontScale * 100).roundToInt()
        }
        CookieManager.getInstance().setAcceptThirdPartyCookies(webView, false)
    }

    private fun createPopup(): Page {
        val page = Page(isPopup = true)
        val popup = Dialog(this)
        page.dialog = popup
        popups.add(page)
        popup.setContentView(page.root)
        popup.setOnDismissListener {
            if (popups.remove(page)) page.destroy()
        }
        popup.setOnCancelListener { closePopup(page) }
        popup.show()
        popup.window?.let { window ->
            window.setLayout(MATCH, MATCH)
            window.setBackgroundDrawableResource(R.color.deco_background)
            window.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE)
            WindowCompat.setDecorFitsSystemWindows(window, false)
            WindowCompat.getInsetsController(window, page.root).apply {
                isAppearanceLightStatusBars = true
                isAppearanceLightNavigationBars = true
            }
        }
        ViewCompat.requestApplyInsets(page.root)
        return page
    }

    private fun closePopup(page: Page) {
        page.dialog?.dismiss()
    }

    private fun cancelFileCallback() {
        val callback = fileCallback
        fileCallback = null
        fileChooserView = null
        callback?.onReceiveValue(null)
    }

    private fun canUpload(uri: Uri): Boolean {
        // Picker results are untrusted: accept only readable, granted content from other providers.
        if (uri.scheme != "content" || uri.authority.isNullOrBlank() ||
            uri.authority == packageName || uri.authority!!.startsWith("$packageName.")) return false
        if (checkUriPermission(uri, android.os.Process.myPid(), android.os.Process.myUid(),
                Intent.FLAG_GRANT_READ_URI_PERMISSION) != PackageManager.PERMISSION_GRANTED) return false
        return runCatching {
            contentResolver.openAssetFileDescriptor(uri, "r")?.use { true } ?: false
        }.getOrDefault(false)
    }

    private fun failFileChooser() {
        fileChooserActive = false
        cancelFileCallback()
        showError(getString(R.string.no_file_chooser))
    }

    private fun openExternal(intent: Intent, missingMessage: Int) {
        try {
            startActivity(intent)
        } catch (_: ActivityNotFoundException) {
            showError(getString(missingMessage))
        } catch (_: SecurityException) {
            showError(getString(missingMessage))
        } catch (_: IllegalArgumentException) {
            showError(getString(R.string.unsupported_link))
        }
    }

    private fun showError(message: String) {
        if (!destroyed) Toast.makeText(this, message, Toast.LENGTH_LONG).show()
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        val webState = Bundle()
        mainPage.webView.saveState(webState)
        outState.putBundle(STATE_WEBVIEW, webState)
        outState.putString(STATE_URL, mainPage.webView.url?.takeIf(policy::isTrusted))
        outState.putString(STATE_FAILED_URL, mainPage.failedUrl)
        downloads.saveState(outState)
        outState.putBoolean(STATE_NETWORK_PENDING, localNetworkPending)
        outState.putString(STATE_NETWORK_URL, localNetworkUrl)
    }

    override fun onResume() {
        super.onResume()
        mainPage.webView.onResume()
        popups.forEach { it.webView.onResume() }
    }

    override fun onPause() {
        mainPage.webView.onPause()
        popups.forEach { it.webView.onPause() }
        super.onPause()
    }

    override fun onStop() {
        CookieManager.getInstance().flush()
        super.onStop()
    }

    override fun onDestroy() {
        destroyed = true
        cancelFileCallback()
        downloads.close()
        popups.toList().forEach(::closePopup)
        mainPage.destroy()
        super.onDestroy()
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).roundToInt()

    private companion object {
        const val MATCH = ViewGroup.LayoutParams.MATCH_PARENT
        const val WRAP = ViewGroup.LayoutParams.WRAP_CONTENT
        const val STATE_WEBVIEW = "deco.webview"
        const val STATE_URL = "deco.url"
        const val STATE_FAILED_URL = "deco.failedUrl"
        const val STATE_NETWORK_PENDING = "deco.networkPending"
        const val STATE_NETWORK_URL = "deco.networkUrl"
        val CONNECTION_ERRORS = setOf(
            WebViewClient.ERROR_HOST_LOOKUP,
            WebViewClient.ERROR_CONNECT,
            WebViewClient.ERROR_TIMEOUT,
            WebViewClient.ERROR_IO,
            WebViewClient.ERROR_FAILED_SSL_HANDSHAKE,
            WebViewClient.ERROR_PROXY_AUTHENTICATION,
            WebViewClient.ERROR_UNKNOWN,
        )
    }
}
