package com.deco.app

import java.net.URI
import java.util.Locale

class WebNavigationPolicy(baseUrl: String) {
    private data class Origin(val scheme: String, val host: String, val port: Int)
    private val base = URI(baseUrl)
    private val trusted = parseOrigin(base) ?: throw IllegalArgumentException("Invalid service origin")
    val origin: String
    val homeUrl: String

    init {
        require(base.rawPath.isNullOrEmpty() || base.rawPath == "/") { "Service URL must use the root path" }
        require(base.rawQuery == null && base.rawFragment == null) { "Service URL cannot contain query or fragment" }
        val defaultPort = if (trusted.scheme == "https") 443 else 80
        origin = "${trusted.scheme}://${trusted.host}" + if (trusted.port == defaultPort) "" else ":${trusted.port}"
        homeUrl = "$origin/"
    }

    fun isTrusted(url: String): Boolean = runCatching { parseOrigin(URI(url)) == trusted }.getOrDefault(false)

    fun isInquiryList(url: String): Boolean = isTrusted(url) && runCatching {
        URI(url).rawPath == "/admin/catalog/inquiry/"
    }.getOrDefault(false)

    private fun parseOrigin(uri: URI): Origin? {
        val scheme = uri.scheme?.lowercase(Locale.ROOT) ?: return null
        val host = uri.host?.lowercase(Locale.ROOT) ?: return null
        if (scheme !in setOf("http", "https") || uri.rawUserInfo != null ||
            (uri.port != -1 && uri.port !in 1..65535)) return null
        return Origin(scheme, host, if (uri.port == -1) { if (scheme == "https") 443 else 80 } else uri.port)
    }
}
