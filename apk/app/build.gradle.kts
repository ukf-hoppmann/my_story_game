plugins {
    id("com.android.application")
}

// The domain is not part of this public repository; every build passes it in.
val storyGameHost: String = providers.gradleProperty("storyGameHost").orNull?.trim().orEmpty()
if (!Regex("[a-z0-9-]+(\\.[a-z0-9-]+)+").matches(storyGameHost)) {
    throw GradleException(
        "storyGameHost is missing or not a host name. Build with " +
            "-PstoryGameHost=<frontend domain> (without https:// and without a path).",
    )
}

val apkVersion: String = providers.gradleProperty("apkVersion").get()
val (major, minor, patch) = apkVersion.split(".").map(String::toInt)

// The signing key and its passwords never enter the repository.
val keystorePath: String? = System.getenv("STORY_GAME_KEYSTORE")

android {
    namespace = "io.github.ukf_hoppmann.storygame"
    compileSdk = 36
    buildToolsVersion = "36.0.0"

    defaultConfig {
        // Fixed for good once the first APK is handed out; also in
        // Frontend-Web/public/.well-known/assetlinks.json.
        applicationId = "io.github.ukf_hoppmann.storygame"
        minSdk = 24
        targetSdk = 36
        // Android only installs an update with a higher number.
        versionCode = major * 10000 + minor * 100 + patch
        versionName = apkVersion

        manifestPlaceholders["hostName"] = storyGameHost
        resValue("string", "launch_url", "https://$storyGameHost/")
        resValue(
            "string",
            "asset_statements",
            """[{\"relation\":[\"delegate_permission/common.handle_all_urls\"],""" +
                """\"target\":{\"namespace\":\"web\",\"site\":\"https://$storyGameHost\"}}]""",
        )
    }

    signingConfigs {
        if (keystorePath != null) {
            create("release") {
                storeFile = file(keystorePath)
                storePassword = System.getenv("STORY_GAME_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("STORY_GAME_KEY_ALIAS")
                keyPassword = System.getenv("STORY_GAME_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            // Without a keystore the result is "…-release-unsigned.apk".
            signingConfig = signingConfigs.findByName("release")
        }
    }
}

base {
    archivesName.set("story-game-$apkVersion")
}

dependencies {
    implementation("com.google.androidbrowserhelper:androidbrowserhelper:2.8.0")
}
