package com.deco.app

import org.junit.Assert.*
import org.junit.Test

class WebNavigationPolicyTest {
    private val policy = WebNavigationPolicy("http://10.0.2.2:8000/")

    @Test fun acceptsSameOriginPages() {
        assertEquals("http://10.0.2.2:8000", policy.origin)
        assertTrue(policy.isTrusted("http://10.0.2.2:8000/products/curtain/?color=green#details"))
        assertTrue(policy.isTrusted("http://10.0.2.2:8000/admin/"))
    }

    @Test fun rejectsOtherOriginsAndUnsafeUrls() {
        listOf("http://10.0.2.2:8001/", "https://10.0.2.2:8000/", "http://10.0.2.2.evil:8000/",
            "http://user@10.0.2.2:8000/", "file:///admin/", "javascript:alert(1)", "//10.0.2.2:8000/",
            "http://10.0.2.2:8000/invalid path").forEach { assertFalse(it, policy.isTrusted(it)) }
    }

    @Test fun normalizesDefaultPortsAndHostCase() {
        val https = WebNavigationPolicy("https://DECO.example:443/")
        assertEquals("https://deco.example", https.origin)
        assertTrue(https.isTrusted("https://deco.EXAMPLE/admin/"))
        assertTrue(WebNavigationPolicy("http://deco.example/").isTrusted("http://deco.example:80/"))
    }

    @Test fun recognizesOnlyInquiryList() {
        assertTrue(policy.isInquiryList("http://10.0.2.2:8000/admin/catalog/inquiry/?status=new"))
        listOf("/admin/catalog/inquiry/1/change/", "/admin/catalog/inquiry/add/", "/admin/catalog/product/",
            "/admin/catalog/inquiry", "/admin/catalog/%69nquiry/").forEach {
            assertFalse(it, policy.isInquiryList(policy.origin + it))
        }
        assertFalse(policy.isInquiryList("http://evil.example/admin/catalog/inquiry/"))
    }

    @Test fun rejectsInvalidBaseConfiguration() {
        listOf("http://user@deco.example/", "http://deco.example/path/", "http://deco.example/?x=1",
            "http://deco.example/#x", "file:///", "http://deco.example:99999/").forEach {
            try { WebNavigationPolicy(it); fail(it) } catch (_: IllegalArgumentException) { }
        }
    }
}
