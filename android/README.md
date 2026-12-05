# AKRAM AI COMEDY STUDIO — Android App

This is the Android WebView client for the online Studio. It loads the same HTTPS service used by the PC/web version, so sign-in, Gmail verification, Owner Approval, and project data remain on the online backend.

## Build an APK with Android Studio

1. Install Android Studio and the Android SDK Platform 35.
2. Open this `android` folder in Android Studio.
3. Allow Gradle sync to finish.
4. Choose **Build → Build Bundle(s) / APK(s) → Build APK(s)**.
5. Android Studio writes the debug APK under `app/build/outputs/apk/debug/`.

The app requires internet access. The online Render Free service may sleep when idle, so its first launch can take time. This project is an online WebView client, not an offline video-rendering engine.
