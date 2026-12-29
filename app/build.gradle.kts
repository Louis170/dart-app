import java.util.Properties
plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
val key = Properties().apply { val f = rootProject.file("key/key.properties"); if (f.exists()) f.inputStream().use { load(it) } }
android {
    namespace = "de.louis.bullseye"; compileSdk = 35
    defaultConfig { applicationId = "de.louis.bullseye"; minSdk = 28; targetSdk = 35; versionCode = 3; versionName = "1.2.0"; ndk { abiFilters += (project.findProperty("abi") as String? ?: "arm64-v8a") }; buildConfigField("String", "REPO", "\"Louis170/dart-app\"") }
    buildFeatures { buildConfig = true }
    signingConfigs { if (key.isNotEmpty()) create("fest") { storeFile = rootProject.file(key.getProperty("storeFile")); storePassword = key.getProperty("storePassword"); keyAlias = key.getProperty("keyAlias"); keyPassword = key.getProperty("keyPassword") } }
    buildTypes { release { isMinifyEnabled = false; if (key.isNotEmpty()) signingConfig = signingConfigs.getByName("fest") } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
    androidResources { noCompress += "onnx" }
    packaging { jniLibs { useLegacyPackaging = true } }
    lint { checkReleaseBuilds = false; abortOnError = false }
}
dependencies {
    implementation(project(":vision")); implementation(files(project.findProperty("sherpa") as String? ?: "libs/sherpa-onnx.aar")); implementation("androidx.activity:activity-ktx:1.9.3"); implementation("androidx.core:core-ktx:1.15.0")
    val cam = "1.4.1"; implementation("androidx.camera:camera-core:$cam"); implementation("androidx.camera:camera-camera2:$cam"); implementation("androidx.camera:camera-lifecycle:$cam")
    implementation("com.microsoft.onnxruntime:onnxruntime-android:1.20.0")
}
