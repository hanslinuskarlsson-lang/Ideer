plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "se.snigel"
    compileSdk = 35
    defaultConfig {
        applicationId = "se.snigel"
        minSdk = 29
        targetSdk = 34
        versionCode = (System.getenv("GITHUB_RUN_NUMBER") ?: "1").toInt()
        // Höj för att släppa en ny delningsversion
        versionName = "1.1"
    }
    // Fast debugnyckel, så att en ny APK kan installeras ovanpå den förra
    signingConfigs.getByName("debug") {
        storeFile = file("debug.keystore")
        storePassword = "android"
        keyAlias = "androiddebugkey"
        keyPassword = "android"
    }
    buildTypes.getByName("debug") { versionNameSuffix = "-test" }
    // Delningsversionen. Signeras här med debugnyckeln för testerna, och om med den hemliga nyckeln när den släpps
    buildTypes.getByName("release") {
        signingConfig = signingConfigs.getByName("debug")
        isMinifyEnabled = false
    }
    // Coachen är samma filer som webbversionen
    sourceSets["main"].assets.srcDirs("src/main/assets", "../../cft-coach")
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

// Eget paket-id, som inte går att ändra när appen har spridits. Testversionen heter som förut
androidComponents {
    onVariants(selector().withBuildType("release")) { it.applicationId.set("se.korren.app") }
}
