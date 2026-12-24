# AKRAM AI COMEDY STUDIO

An open-source online studio for creating comedy-video projects, writing and editing scene-based scripts, managing characters, and exporting narrated videos with subtitles.

**Web app:** https://studious-broccoli-t16e.onrender.com  
**Repository:** https://github.com/akrmkhanmator30140-sys/studious-broccoli  
**License:** MIT — see [LICENSE](LICENSE).

> The project is under active development. This README distinguishes implemented modules from planned work; it does not claim that every planned AI video feature is already available.

## What the project currently includes

- Supabase sign-in, email verification, and Owner Approval.
- Project creation and a saved script editor (load, edit, add/remove scenes, and save).
- Per-project character management (name, role, appearance notes, voice selection, and optional image URL).
- Video export with selectable Edge TTS voice, optional background music, and downloadable SRT subtitles.
- Private Supabase Storage integration for project background music, rendered MP4, SRT subtitles, and generated character images. Render keeps only temporary working copies.
- Android Studio source for an HTTPS WebView client that uses the same online Studio and account/project backend.

## Architecture

- **Web/backend:** Python application served through the Render deployment.
- **Authentication and database:** Supabase.
- **Persistent media:** private Supabase Storage bucket named `comedy-media`.
- **Android:** native Android project containing a WebView wrapper for the hosted web app.

The Android client is not a separate offline editor. The hosted service must be available for the client to work.

## Setup

### 1. Configure environment variables

Create a local `.env` file using the variable names required by the application. At minimum, configure the Supabase URL/key and any optional AI provider key used by the feature you intend to run. Never commit real credentials.

Keep secrets in your hosting provider's environment-variable settings (for example, Render), not in source files or README examples.

### 2. Install and run the Python application

Use Python 3.13 or a compatible version supported by the dependencies and deployment image.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Start the application using the project's configured ASGI entry point. For the current FastAPI layout, that is typically:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

If your deployment environment uses a different start command, follow its service configuration.

### 3. Supabase database setup

Run the SQL migration files in the Supabase SQL Editor, in the order appropriate to your deployment:

- `supabase/migrations/20261205_comedy_characters.sql` — creates the character table and user-scoped Row Level Security policies.
- `supabase/migrations/20261205_comedy_media_storage.sql` — creates the private `comedy-media` bucket and authenticated, project-owner-only storage policies.

Review each migration and confirm it matches your Supabase project before applying it. These migrations are intended to add character/media functionality without replacing the existing authentication and project tables.

### 4. Character image generation

Character Image Generation uses the configured OpenAI Images API. It requires a valid `OPENAI_API_KEY` and a supported `OPENAI_IMAGE_MODEL`. API usage may incur charges; this is not a free image-generation service. Generated images are intended to be stored in the private Supabase bucket and can then be referenced in Character Management.

#### 5. Free-tier text AI providers

The project supports optional Groq and Gemini API keys for AI script generation. Free-tier access, eligible models, rate limits, and availability depend on each provider and may change. Create keys from [Groq Console](https://console.groq.com/keys) and [Google AI Studio](https://aistudio.google.com/app/apikey), then add them as server-side environment variables:

- `GROQ_API_KEY` (optional; default model `openai/gpt-oss-20b`)
- `GEMINI_API_KEY` (optional; default model `gemini-2.5-flash`)
- `GROQ_MODEL` and `GEMINI_MODEL` (optional overrides)

The Dashboard's Script Generator can choose Auto, Groq, Gemini, or Offline Draft. Auto uses a configured provider; if none is configured, the app asks the user to select Offline Draft or configure a key. Provider keys must remain in Render environment variables or local `.env`; never put them in browser code or commit them. ChatGPT Free is available as an external website link, not as a callable API. ChatGPT and OpenAI API billing are separate. This free-tier integration currently covers text script generation only; it does not make image generation, lip-sync, or cinematic video generation free.

### 6. Android app

The Android Studio project is in `android/`. Open that folder in Android Studio and build using **Build → Build Bundle(s) / APK(s) → Build APK(s)**.

The Android client is an HTTPS WebView wrapper around the hosted Studio, not an offline editor.

## Roadmap

The following are development goals, not claims of completed functionality:

- Improve automated setup and deployment documentation.
- Strengthen and document automated tests for authentication, project isolation, script editing, and media storage.
- Complete and validate the character-image workflow against supported API models.
- Investigate a supported lip-sync and cinematic video-generation engine.
- Build a timeline-based editor.
- Produce and validate a distributable Android APK.

## Known limitations

- Render Free services can sleep while idle.
- Render Free files are ephemeral. Project media is uploaded to private Supabase Storage; Supabase quotas and per-file limits still apply. The current bucket configuration uses a 50 MB per-file limit.
- Temporary render files on Render can disappear.
- This repository does not claim built-in AI lip-sync or cinematic AI video generation. Those capabilities require a separate supported media engine.
- Android project source is included; an APK binary is not currently committed or guaranteed to be built by this repository.

## Contributing

Contributions, bug reports, and practical documentation improvements are welcome.

1. Fork the repository.
2. Create a focused branch for your change.
3. Make the smallest clear change that addresses the issue.
4. Run the relevant checks and describe what you verified.
5. Open a pull request with a summary, motivation, and any setup or migration notes.

For bug reports, include steps to reproduce, expected behavior, actual behavior, and relevant redacted logs. **Never include passwords, API keys, access tokens, private user data, or production database contents.**

## Security and privacy

- Do not commit `.env` files, API keys, service-role keys, passwords, access tokens, or user data.
- Keep Supabase Row Level Security enabled and review policies before deploying schema changes.
- Report suspected security vulnerabilities privately to the repository maintainer rather than publishing exploitable details in a public issue.
- Do not use real user media or personal information in sample data without permission.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
