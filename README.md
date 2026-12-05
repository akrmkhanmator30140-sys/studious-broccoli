# AKRAM AI COMEDY STUDIO

Online comedy video creation Studio. Web and Android clients use the same Render service and Supabase account/project data.

## Current Studio modules
- Supabase sign-in, Gmail verification, and Owner Approval.
- Project creation and saved script editor (load, edit, add/remove scenes, save).
- Per-project Character Management (name, role, appearance notes, voice selection, optional image URL).
- Video export with selectable Edge TTS voice, optional background music, and downloadable SRT subtitles.
- Private Supabase Storage integration for project background music, rendered MP4, SRT subtitles, and generated character images. Render keeps only temporary working copies.

## One-time Supabase setup for Character Management
Run the SQL in `supabase/migrations/20261205_comedy_characters.sql` in the Supabase SQL Editor. It creates the character table and user-scoped Row Level Security policies. Existing login and project tables are not changed.

## One-time Supabase setup for permanent media storage
Run `supabase/migrations/20261205_comedy_media_storage.sql` in the Supabase SQL Editor. It creates a private `comedy-media` bucket and authenticated, project-owner-only storage policies. The object layout is `{user_id}/{project_id}/...`; media is not public. Existing authentication and project tables are not changed.

Character Image Generation uses the configured OpenAI Images API and therefore requires a valid `OPENAI_API_KEY` and a supported `OPENAI_IMAGE_MODEL`; API usage may be paid. Generated images are stored in the private Supabase bucket and the image URL can then be saved in Character Management. This is not a free image-generation service.

## Android APK
The Android Studio project is in `android/`. Open that folder in Android Studio and build using **Build → Build Bundle(s) / APK(s) → Build APK(s)**. The Android client is an HTTPS WebView wrapper around the same online Studio, not a separate offline editor.

## Important free-hosting limitations
- Render Free services can sleep while idle.
- Render Free files are ephemeral, but project music, MP4, SRT and generated character images are now uploaded to private Supabase Storage. Supabase Storage quota and per-file limits still apply (this bucket is configured for 50 MB per file). Temporary render files on Render can still disappear.
- This repository does not claim built-in AI lip-sync or cinematic AI video generation. Those capabilities require a separate supported media engine.
- The Android project source is included; an APK binary is not committed or built by this repository.
