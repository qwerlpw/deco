import java.net.URI

plugins { id("com.android.application") }

val baseUrl = providers.gradleProperty("decoBaseUrl").orElse("http://10.0.2.2:8000/").get()
val baseUri = URI(baseUrl)
require(baseUri.scheme in listOf("http", "https") && baseUri.host != null && baseUri.rawUserInfo == null &&
    baseUri.rawPath in listOf("", "/") && baseUri.rawQuery == null && baseUri.rawFragment == null &&
    (baseUri.port == -1 || baseUri.port in 1..65535)) { "decoBaseUrl must be an HTTP(S) root URL" }

android {
    namespace = "com.deco.app"
    compileSdk { version = release(37) { minorApiLevel = 0 } }
    defaultConfig {
        applicationId = "com.deco.app"
        minSdk = 26
        targetSdk = 37
        versionCode = 1
        versionName = "1.0"
        buildConfigField("String", "DECO_BASE_URL", "\"${baseUrl.replace("\\", "\\\\").replace("\"", "\\\"")}\"")
    }
    buildFeatures { buildConfig = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    buildTypes { release { isMinifyEnabled = false } }
}
kotlin { compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) } }
dependencies {
    implementation("androidx.activity:activity-ktx:1.13.1")
    implementation("androidx.webkit:webkit:1.18.0")
    testImplementation("junit:junit:4.13.2")
}
