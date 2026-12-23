package com.deco.app

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class DownloadRulesTest {
    private val policy = WebNavigationPolicy("http://10.0.2.2:8000/")

    @Test
    fun messagesRequireTrustedSourceAndCurrentMainFrame() {
        val page = "http://10.0.2.2:8000/admin/catalog/inquiry/"
        assertTrue(DownloadRules.acceptsMessage(policy, policy.origin, page, true))
        assertFalse(DownloadRules.acceptsMessage(policy, policy.origin, page, false))
        assertFalse(DownloadRules.acceptsMessage(policy, "http://10.0.2.2.evil:8000", page, true))
        assertFalse(DownloadRules.acceptsMessage(policy, "http://10.0.2.2:8001", page, true))
        assertFalse(DownloadRules.acceptsMessage(policy, policy.origin, "https://example.com", true))
        assertFalse(DownloadRules.acceptsMessage(policy, policy.origin, null, true))
    }

    @Test
    fun onlyExcelMimeTypesAreAcceptedAndParametersAreNormalized() {
        assertEquals(DownloadRules.XLSX_MIME, DownloadRules.excelMime(" Application/Vnd.Openxmlformats-Officedocument.Spreadsheetml.Sheet; charset=utf-8 "))
        assertEquals(DownloadRules.XLS_MIME, DownloadRules.excelMime("application/vnd.ms-excel"))
        assertEquals(null, DownloadRules.excelMime("text/html"))
        assertEquals(null, DownloadRules.excelMime("application/octet-stream"))
    }

    @Test
    fun decodedLimitAllowsExactlyTwentyMiBAndRejectsEmptyOrLargerFiles() {
        assertTrue(DownloadRules.isDecodedSizeAllowed(20L * 1024 * 1024))
        assertFalse(DownloadRules.isDecodedSizeAllowed(20L * 1024 * 1024 + 1))
        assertFalse(DownloadRules.isDecodedSizeAllowed(0))
        assertFalse(DownloadRules.isDecodedSizeAllowed(-1))
    }

    @Test
    fun encodedLimitIsCheckedBeforeDecodingAndBase64MustBeCanonical() {
        assertEquals(27_962_028, DownloadRules.MAX_ENCODED_CHARS)
        assertTrue(DownloadRules.isEncodedLengthAllowed(DownloadRules.MAX_ENCODED_CHARS))
        assertFalse(DownloadRules.isEncodedLengthAllowed(DownloadRules.MAX_ENCODED_CHARS + 4))
        assertFalse(DownloadRules.isEncodedLengthAllowed(0))
        assertTrue(DownloadRules.isBase64Allowed("UEsDBA=="))
        assertFalse(DownloadRules.isBase64Allowed("UEsDBA==\n"))
        assertFalse(DownloadRules.isBase64Allowed("AA=A"))
        assertFalse(DownloadRules.isBase64Allowed("===="))
    }

    @Test
    fun filenamesLosePathsControlsAndUnsafeCharacters() {
        assertEquals("report.xlsx", DownloadRules.safeFilename("../../report.xlsx", DownloadRules.XLSX_MIME))
        assertEquals("report.xlsx", DownloadRules.safeFilename("C:\\fakepath\\re\u0000port\r\n.xlsx", DownloadRules.XLSX_MIME))
        assertEquals("sales.xlsx", DownloadRules.safeFilename("sa:les?.xlsx", DownloadRules.XLSX_MIME))
        assertEquals("询盘.xlsx", DownloadRules.safeFilename("询盘.xlsx", DownloadRules.XLSX_MIME))
        assertTrue(DownloadRules.safeFilename("x".repeat(500), DownloadRules.XLSX_MIME).length <= 200)
    }

    @Test
    fun missingOrNonExcelFilenamesHaveSafeExcelExtensions() {
        assertEquals("inquiries.xlsx", DownloadRules.safeFilename("../\u0000..", DownloadRules.XLSX_MIME))
        assertEquals("inquiries.xls", DownloadRules.safeFilename("  ", DownloadRules.XLS_MIME))
        assertEquals("report.html.xlsx", DownloadRules.safeFilename("report.html", DownloadRules.XLSX_MIME))
    }
}
