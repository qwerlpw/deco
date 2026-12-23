package com.deco.app

internal object DownloadRules {
    const val XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    const val XLS_MIME = "application/vnd.ms-excel"
    const val MAX_BYTES = 20L * 1024 * 1024
    const val MAX_ENCODED_CHARS = ((MAX_BYTES + 2) / 3 * 4).toInt()
    private val base64Pattern = Regex("[A-Za-z0-9+/]+={0,2}")

    fun acceptsMessage(policy: WebNavigationPolicy, sourceOrigin: String, currentUrl: String?, isMainFrame: Boolean): Boolean =
        isMainFrame && policy.isTrusted(sourceOrigin) && currentUrl != null && policy.isTrusted(currentUrl)

    fun excelMime(value: String): String? = value.substringBefore(';').trim().lowercase().takeIf {
        it == XLSX_MIME || it == XLS_MIME
    }

    fun isDecodedSizeAllowed(size: Long): Boolean = size in 1..MAX_BYTES

    fun isEncodedLengthAllowed(length: Int): Boolean = length in 4..MAX_ENCODED_CHARS && length % 4 == 0

    fun isBase64Allowed(value: String): Boolean {
        if (!isEncodedLengthAllowed(value.length) || !base64Pattern.matches(value)) return false
        val padding = if (value.endsWith("==")) 2 else if (value.endsWith('=')) 1 else 0
        return isDecodedSizeAllowed(value.length.toLong() / 4 * 3 - padding)
    }

    fun safeFilename(value: String, mime: String): String {
        val extension = if (mime == XLS_MIME) ".xls" else ".xlsx"
        val name = value.replace('\\', '/').substringAfterLast('/').filter {
            !it.isISOControl() && it !in "<>:\"|?*"
        }.trim().trim('.').take(180)
        if (name.isBlank()) return "inquiries$extension"
        return if (name.endsWith(extension, ignoreCase = true)) name else name + extension
    }
}
