import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Everything the APK carries besides code is staged by build_android.sh at the repository root into
// build/android/assets: the BraiLab PC's own program (brailab/TALKHUN0.COM), the licences, and -- only in a build
// that carries the reconstruction's plug-in -- its two data files (plugins/tts).  The native library, from the same
// C sources as the Linux build, is dropped under jniLibs by the same script.  Gradle builds no native code: it only
// checks both are there.
val repoRoot = rootProject.file("../../..")
val stagedAssets = File(repoRoot, "build/android/assets")
val abis = listOf("arm64-v8a", "armeabi-v7a", "x86_64")
val verifyNativeBuild = tasks.register("verifyNativeBuild") {
    // -PskipNativeCheck: compile the Kotlin and run the JVM tests before the native side has been built (never an
    // APK meant to be installed: it would carry no voice)
    onlyIf { !project.hasProperty("skipNativeCheck") }
    doLast {
        for (abi in abis) {
            val library = file("src/main/jniLibs/$abi/libbrailabspeech.so")
            check(library.isFile) { "src/main/jniLibs/$abi/libbrailabspeech.so is missing: run `sh build_android.sh` first" }
        }
        for (name in listOf("brailab/TALKHUN0.COM", "licenses/DISTRIBUTION.txt")) {
            check(File(stagedAssets, name).isFile) { "build/android/assets/$name is missing: run `sh build_android.sh` first" }
        }
        // The reconstruction's two data files travel together, and only with its library: half a plug-in is a stale
        // or broken stage, not a build without it.
        val data = listOf("binadata.bin", "binahank.bin").map { File(stagedAssets, "plugins/tts/$it") }
        check(data.all { it.isFile } || data.none { it.exists() }) {
            "build/android/assets/plugins/tts holds only one of the plug-in's two data files: run `sh build_android.sh` first"
        }
    }
}
tasks.matching { it.name == "preBuild" }.configureEach { dependsOn(verifyNativeBuild) }

android {
    namespace = "com.brailab.tts"
    compileSdk = 35

    defaultConfig {
        // Permanent once shipped: Android treats a different id as a different app.
        applicationId = "com.brailab.tts"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"

        ndk {
            abiFilters += abis
        }
    }

    // Kotlin sources live under src/main/kotlin; the JVM tests (the pure logic, no phone) under src/test/kotlin.
    sourceSets["main"].java.srcDirs("src/main/kotlin")
    sourceSets["test"].java.srcDirs("src/test/kotlin")
    sourceSets["main"].assets.srcDir(stagedAssets)

    // The program and the plug-in's data are read as they are: no compression, so they copy out of the APK quickly.
    androidResources {
        noCompress += listOf("COM", "bin")
    }

    // Release signing, as the sibling projects' builds: a `signing.properties` beside settings.gradle.kts, ignored
    // by Git, naming the key -- STORE_FILE, STORE_PASSWORD, KEY_ALIAS, KEY_PASSWORD.  Without it the release build
    // still succeeds and stays unsigned.  The same key must sign every future release.
    val signingProperties = rootProject.file("signing.properties")
    if (signingProperties.isFile) {
        val keys = Properties().apply { signingProperties.inputStream().use { load(it) } }
        signingConfigs {
            create("release") {
                storeFile = file(keys.getProperty("STORE_FILE"))
                storePassword = keys.getProperty("STORE_PASSWORD")
                keyAlias = keys.getProperty("KEY_ALIAS")
                keyPassword = keys.getProperty("KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            if (signingProperties.isFile) signingConfig = signingConfigs.getByName("release")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
}
