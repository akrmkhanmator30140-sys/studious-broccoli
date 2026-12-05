# AKRAM AI COMEDY STUDIO

Online comedy video creation Studio. Web and Android clients use the same Render service and Supabase account/project data.

## Current Studio modules
- Supabase sign-in, Gmail verification, and Owner Approval.
- Project creation and saved script editor (load, edit, add/remove scenes, save).
- Per-project Character Management (name, role, appearance notes, voice selection, optional image URL).
- Video export with selectable Edge TTS voice, optional background music, and downloadable SRT subtitles.
- MP4 output and project media currently use the Render service filesystem.

## One-time Supabase setup for Character Management
Run the SQL in `supabase/migrations/20261205_comedy_characters.sql` in the Supabase SQL Editor. It creates the character table and user-scoped Row Level Security policies. Existing login and project tables are not changed.

## Android APK
The Android Studio project is in `android/`. Open that folder in Android Studio and build using **Build → Build Bundle(s) / APK(s) → Build APK(s)**. The Android client is an HTTPS WebView wrapper around the same online Studio, not a separate offline editor.

## Important free-hosting limitations
- Render Free services can sleep while idle.
- Render Free files are ephemeral. Uploaded background music and rendered MP4 files can be lost after a restart, redeploy, or spin-down.
- This repository does not claim built-in AI lip-sync or cinematic AI video generation. Those capabilities require a separate supported media engine.
- The Android project source is included; an APK binary is not committed or built by this repository.
