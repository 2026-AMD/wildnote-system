# Wildnote backend services

## Species catalogue photos from Wikimedia Commons

With PostgreSQL running, use `service_biodiversity/scripts/import_commons_images.py`
from the `service_biodiversity` directory. Preview matches first:

```powershell
.venv\Scripts\python.exe scripts\import_commons_images.py --limit 20
```

To process all species without an existing image:

```powershell
.venv\Scripts\python.exe scripts\import_commons_images.py --apply
```

The importer only processes catalogue entries with a binomial scientific name and
normally requires the Commons filename to begin with that name. A few manually
reviewed files are explicitly approved in the script. Every image must report a
free license. It saves
the artist, license and Commons source in `biodiversity.species_media`. Existing
images remain untouched. Species without a reliable match appear as `SKIP` and
can be completed by uploading a photo in Admin → Species Catalogue.

The reviewed local catalogue currently has 236 of 249 species images. The
image files are in `service_biodiversity/uploads/species/`, and their database
metadata is backed up in `service_biodiversity/data/commons_species_media.json`.
After creating a fresh database and seeding the 249 species, restore the reviewed
images with:

```powershell
cd backend_services/service_biodiversity
.venv\Scripts\python.exe scripts\seed_commons_media.py --check
.venv\Scripts\python.exe scripts\seed_commons_media.py --apply
```

The restore skips species that already have an image. To refresh the manifest
after reviewing or adding Commons images in the local database, run
`scripts\seed_commons_media.py --export`. Thirteen catalogue entries still need
a verified representative photo, mostly local breeds or ambiguous group names;
the Admin **Missing images** filter lists them.

## Services and ports (single public port)

Since the gateway rewrite everything is exposed through **one public port**:

| Process | Public? | Port | OpenAPI docs |
| --- | --- | ---: | --- |
| **Gateway** (routes every path) | **Yes — 0.0.0.0** | **8000** | `http://localhost:8000/docs` |
| Authentication and RBAC | No — 127.0.0.1 only | 8010 | — |
| AI vision | No — 127.0.0.1 only | 8012 | — |
| Biodiversity catalog and observations | No — 127.0.0.1 only | 8013 | — |
| Community and moderation | No — 127.0.0.1 only | 8014 | — |
| Chatbot / OpenRouter | No — 127.0.0.1 only | 8015 | — |

Mobile app and admin web only need `http://<host>:8000`. The gateway namespaces colliding admin paths: `/admin/science/*` → biodiversity `/admin/*`, `/admin/community/*` → community `/admin/*`; everything else passes through unchanged (`/auth`, `/identify`, `/species`, `/xp`, `/chat`, …). `GET /health` on the gateway fans out to all upstream services.

## Local setup

1. Keep the real PostgreSQL and Gmail settings in `service_auth/.env`; never commit it. Copy each service's `.env.example` only if that service must run outside the shared local configuration.
2. The local Super Admin can sign in with username `admin`; its database email is `admin@wildnote.local`. These bootstrap credentials live only in `service_auth/.env`, which is gitignored. Set a private password there before sharing/deploying this machine; the sample `admin123` is for local development only. The account is verified at bootstrap and does not use signup OTP. Other users and invited administrators still verify through Gmail OTP.
3. Configure `OPENROUTER_API_KEY` in `service_chatbot/.env` if online chat is needed. The frontend never receives this key.
4. From PowerShell run `./setup-local.ps1` once. If `python` is not on PATH, set `$env:WILDNOTE_PYTHON` to the full Python executable path first. The AI service installs PyTorch and will take longer.
5. Run `./run-local.ps1` to start the five services (internal, 127.0.0.1) plus the gateway (public :8000) in hidden background processes. Logs and process IDs go under `.run/`. Run `./stop-local.ps1` to stop only those recorded processes.
6. Start the client separately from `frontend_app` with `npm run web`.

## Database

The imported baseline has the `auth`, `biodiversity`, `ai_vision`, `community`, and `chatbot` schemas, 249 species, and the four system roles. Apply SQL files in the documented order through `05_auth_otp_codes.sql`; then apply `infrastructure/postgres/sql/06_admin_workflows.sql` as the database owner. Migration 06 adds post/comment moderation metadata, content reports, species proposals, and admin audit records; the new schema contains 36 tables total. Its grants are least privilege on only those new workflow tables for the local `wildnote_dev` app role.

`infrastructure/postgres/sql/06_admin_workflows.sql` is additive and idempotent. On this machine it was applied in pgAdmin as `postgres`, and app access to the new records was granted to `wildnote_dev`. Apply `infrastructure/postgres/sql/08_species_color_hex.sql` to add the shared species color swatch used by the admin catalogue and client Explore views.

## Admin APIs

- Super Admin: `/admin/dashboard`, `/admin/users`, and `PUT /admin/users/{userId}/role`; creates verified-by-OTP Science Moderator and Community Manager accounts.
- Science Moderator (via gateway): `/admin/science/dashboard`, `/admin/science/observations`, `/admin/science/species-proposals`, and `/admin/science/species`.
- Community Manager (via gateway): `/admin/community/dashboard`, `/admin/community/posts`, `/admin/community/comments`, `/admin/community/reports`, `/admin/community/events`, and `/admin/community/challenges` (support stays at `/support`).
- The web client routes authenticated admin roles to the matching admin workspace.

The Postman collection and local environment are in `postman/`. Import both files; protected requests require a Bearer access token.

## AI readiness

`service_ai_vision` exposes `/catalog` and uses `service_ai_vision/data/species_data.json` for detail enrichment. The bundled vector index currently has 4,627 image vectors covering all 249 catalog species; `/identify` and `/identify/base64` use ViT plus cosine matching, with an optional remote HTTP provider configured through `VISION_PROVIDER_URL` (e.g. a Kaggle model served over ngrok; contract: multipart `file` in, `{speciesKey, confidence, predictions[]}` out, keys must exist in `species_data.json`). When the provider is set it is used exclusively — failures return 502 with no ViT fallback.

**On-device (offline) model:** `frontend_app/assets/models/offline.onnx` in this repo is only a 0.24 MB graph shell whose weights live in a missing external `offline.onnx.data` file, so it cannot run. To rebuild it, train on Kaggle then run `service_ai_vision/scripts/export_offline_model.py` — it exports a **self-contained** ONNX and auto-generates `class_map.json` (output index → `species_id`), which the app needs at `frontend_app/assets/models/class_map.json`. The app runs online first and falls back to on-device ONNX only when the class map is present (`frontend_app/src/api/ai/offlineVision.ts`).
