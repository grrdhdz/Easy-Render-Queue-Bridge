# Easy Render Queue Bridge Agent Instructions

Easy Render Queue Bridge is the Blender add-on that connects Blender to the Render Queue desktop app. Maintain this repo as a standalone GPL project, separate from the commercial Render Queue app.

## Licensing Rules

- The add-on must stay licensed as `GPL-3.0-or-later`.
- Keep `blender_manifest.toml` with:

```toml
license = ["SPDX:GPL-3.0-or-later"]
```

- Add a repository `LICENSE` file containing the GNU GPL v3 text before any public release.
- Do not copy proprietary Render Queue app code into this repo.
- Do not vendor closed-source code, proprietary assets, or code with licenses incompatible with GPL-3.0-or-later.
- It is fine for this GPL add-on to communicate with the separate Render Queue app over the local HTTP API.
- Blender and Blender Foundation names must only be used descriptively. Do not imply affiliation, endorsement, or official status.
- Recommended README disclaimer:

```text
Easy Render Queue Bridge is an independent Blender add-on for Render Queue.
It is not affiliated with or endorsed by Blender Foundation.
Blender is a trademark of Blender Foundation.
```

## Repository Boundary

This repo owns only:

- `__init__.py`
- `blender_manifest.toml`
- GPL license/readme/docs for the add-on
- packaging and validation scripts for the add-on ZIP

The commercial app lives separately at:

```text
/Users/grrdhdz/Documents/DESARROLLO/Blender-Batcher
```

Do not move this add-on code back into the app repo.

## API Contract With Render Queue

The add-on discovers the app through user app-data files written by Render Queue:

- Windows status: `%APPDATA%\Render Queue\api-status.json`
- Windows token: `%APPDATA%\Render Queue\api-token.json`
- macOS status: `~/Library/Application Support/Render Queue/api-status.json`
- macOS token: `~/Library/Application Support/Render Queue/api-token.json`

Expected status shape:

```json
{
  "host": "127.0.0.1",
  "port": 47745,
  "edition": "pro",
  "queueLength": 0
}
```

Expected token shape:

```json
{
  "token": "opaque-token"
}
```

Endpoints:

```text
GET  /v1/status
POST /v1/queue/blend
POST /v1/app/focus
```

`POST` endpoints must send:

```text
Authorization: Bearer <token>
Content-Type: application/json
```

Minimal queue payload:

```json
{
  "blendPath": "/absolute/path/to/project.blend",
  "mode": "enqueueOnly"
}
```

Supported `mode` values:

- `enqueueOnly`
- `enqueueAndStart`

Optional Pro fields:

- `sceneMode`: `savedActiveScene`, `selectedScenes`, or `allScenes`
- `cameraMode`: `sceneActiveCamera`, `selectedCameras`, or `allCameras`
- `selectedScenes`: array of scene names
- `selectedCameras`: map of scene name to camera-name arrays

## App Launch Contract

When the local API is unavailable, the add-on may try to launch Render Queue.

Search order:

1. Render Queue Pro
2. Render Queue Free

macOS install roots:

```text
~/Applications
/Applications
```

Expected macOS app names:

```text
Render Queue Pro.app
Render Queue Free.app
```

Windows install root:

```text
%USERPROFILE%\.render-queue\apps\<edition>\current
```

Expected Windows executable names:

```text
Render Queue Pro.exe
Render Queue Free.exe
Render Queue.exe
```

## Manual Verification Checklist

Before publishing a ZIP, verify these flows in Blender 4.5+:

1. Install the ZIP from Blender Preferences > Get Extensions > Install from Disk.
2. Confirm the sidebar panel appears in View 3D under `Render Queue`.
3. Open an unsaved `.blend`, click send, and confirm the add-on asks the user to save first.
4. Open a saved `.blend`.
5. Start Render Queue Free, then click `Check Render Queue`.
6. Confirm Blender reports the app edition and queue length.
7. Click `Send to Render Queue` with `Queue Only`.
8. Confirm the project appears in the Render Queue app.
9. Enable `Queue and Start`, send again, and confirm rendering starts when the app supports it.
10. With Render Queue Pro installed, verify `allScenes`, `allCameras`, and selected scene/camera modes.
11. Quit Render Queue, click send from Blender, and confirm the add-on launches the app and waits for the API.
12. Delete or corrupt `api-token.json`, then confirm protected API calls fail with a clear error.
13. Confirm all HTTP calls remain loopback-only via `127.0.0.1` or the host published by the app status file.

## Packaging The ZIP

Package only the add-on files required by Blender:

```text
__init__.py
blender_manifest.toml
LICENSE
README.md
```

Do not include:

- `.git`
- `__pycache__`
- `.pyc`
- screenshots unless intentionally documented
- local test data
- Render Queue app code

Recommended macOS/Linux packaging command from this repo root:

```bash
mkdir -p dist
rm -f dist/easy-render-queue-bridge-0.1.0.zip dist/easy-render-queue-bridge-0.1.0.zip.sha256
zip -X -q dist/easy-render-queue-bridge-0.1.0.zip __init__.py blender_manifest.toml LICENSE README.md
shasum -a 256 dist/easy-render-queue-bridge-0.1.0.zip > dist/easy-render-queue-bridge-0.1.0.zip.sha256
```

Recommended Windows PowerShell packaging command from this repo root:

```powershell
New-Item -ItemType Directory -Force dist | Out-Null
Remove-Item -Force dist/easy-render-queue-bridge-0.1.0.zip, dist/easy-render-queue-bridge-0.1.0.zip.sha256 -ErrorAction SilentlyContinue
Compress-Archive -Path __init__.py, blender_manifest.toml, LICENSE, README.md -DestinationPath dist/easy-render-queue-bridge-0.1.0.zip -Force
Get-FileHash dist/easy-render-queue-bridge-0.1.0.zip -Algorithm SHA256 | ForEach-Object { "$($_.Hash.ToLower())  easy-render-queue-bridge-0.1.0.zip" } | Set-Content dist/easy-render-queue-bridge-0.1.0.zip.sha256
```

Update `0.1.0` to match `blender_manifest.toml` for every release.

## Packaging Validation

After generating the ZIP:

```bash
unzip -l dist/easy-render-queue-bridge-0.1.0.zip
```

Confirm the archive root contains `blender_manifest.toml` and `__init__.py` directly. They must not be nested inside another folder unless Blender's current extension installer explicitly requires that packaging layout.

Then install that exact ZIP into Blender and complete the manual verification checklist.

## Code Maintenance Rules

- Keep the code compatible with Blender 4.5+ unless `blender_version_min` is intentionally changed.
- Use only Python standard library plus Blender's `bpy`; avoid third-party Python dependencies.
- Keep the API timeout short enough for Blender UI responsiveness.
- Preserve token-based authorization for all protected `POST` calls.
- Do not log or display the bearer token.
- Report user-facing errors through Blender `self.report`.
- Do not use Blender's name as the product brand. The add-on name should remain `Easy Render Queue Bridge`.

## Release Checklist

1. Update `version` in `blender_manifest.toml`.
2. Ensure `license = ["SPDX:GPL-3.0-or-later"]`.
3. Ensure `LICENSE` contains GPL v3.
4. Ensure README has install instructions and Blender Foundation disclaimer.
5. Generate ZIP and SHA-256 checksum.
6. Install the ZIP in Blender 4.5+.
7. Verify API discovery, token auth, queue send, app focus, and app auto-launch.
8. Publish the ZIP, checksum, source code, and tag from this repo.
