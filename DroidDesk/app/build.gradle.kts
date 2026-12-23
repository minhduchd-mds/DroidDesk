plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
android {
    namespace = "com.droiddesk.workspace"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.droiddesk.workspace"
        minSdk = 29
        targetSdk = 35
        versionCode = 35
        versionName = "0.23.7"
    }
    // Ký bản phát hành bằng khoá riêng của DroidDesk. Khoá và mật khẩu KHÔNG nằm trong mã nguồn:
    // scripts/build-release.ps1 hỏi mật khẩu rồi truyền qua biến môi trường cho lần build đó.
    val keystore = System.getenv("DROIDDESK_KEYSTORE")?.let { file(it) }
    val storePass = System.getenv("DROIDDESK_STORE_PASSWORD")
    signingConfigs {
        if (keystore != null && keystore.isFile && !storePass.isNullOrEmpty()) create("release") {
            storeFile = keystore
            storePassword = storePass
            keyAlias = System.getenv("DROIDDESK_KEY_ALIAS") ?: "droiddesk"
            keyPassword = System.getenv("DROIDDESK_KEY_PASSWORD") ?: storePass
            enableV2Signing = true
            enableV3Signing = true
        }
    }
    buildTypes {
        getByName("release") {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release")
        }
    }
    testOptions { unitTests { isIncludeAndroidResources = true; all { it.maxHeapSize = "2g" } } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.15.1")   // dựng giao diện thật trong test, không vào APK
}
