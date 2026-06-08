# Easy Render Queue Bridge

Easy Render Queue Bridge is an independent Blender add-on for Render Queue. It sends the current saved `.blend` file to the local Render Queue desktop app through its local HTTP API.

It is not affiliated with or endorsed by Blender Foundation.
Blender is a trademark of Blender Foundation.

## Requirements

- Blender 4.5 or newer
- Render Queue Free or Render Queue Pro installed locally
- A saved `.blend` file before sending it to Render Queue

## Installation

1. Download the `easy-render-queue-bridge-<version>.zip` release.
2. Open Blender.
3. Go to Preferences > Get Extensions > Install from Disk.
4. Select the downloaded ZIP.
5. Enable Easy Render Queue Bridge if Blender does not enable it automatically.

After installation, the panel appears in the 3D View sidebar under Easy Render Queue.

## Usage

1. Open and save a `.blend` project.
2. Open the Easy Render Queue panel in Blender's 3D View sidebar.
3. Click Check Render Queue to verify that the desktop app API is available.
4. Choose Queue Only or Queue and Start.
5. Choose scene and camera options.
6. Click Send to Render Queue.

If Render Queue is not running, the add-on will try to launch Render Queue Pro first, then Render Queue Free.

## Render Queue API

The add-on discovers Render Queue from app-data files written by the desktop app:

- macOS: `~/Library/Application Support/Render Queue/api-status.json`
- macOS: `~/Library/Application Support/Render Queue/api-token.json`
- Windows: `%APPDATA%\Render Queue\api-status.json`
- Windows: `%APPDATA%\Render Queue\api-token.json`

Protected API calls use bearer-token authorization. The add-on does not display or log the token.

## Security and Privacy

Easy Render Queue Bridge communicates with the Render Queue desktop app through the local API published by that app. It does not contact external services.

The add-on reads only the local status and token files written by Render Queue, then sends the current `.blend` file path to the local API when you click Send to Render Queue. It does not upload project files itself and does not display or log bearer tokens.

Supported endpoints:

- `GET /v1/status`
- `POST /v1/queue/blend`
- `POST /v1/app/focus`

## Packaging

Package only the Blender extension files:

```bash
mkdir -p dist
rm -f dist/easy-render-queue-bridge-0.1.0.zip dist/easy-render-queue-bridge-0.1.0.zip.sha256
zip -X -q dist/easy-render-queue-bridge-0.1.0.zip __init__.py blender_manifest.toml LICENSE README.md
shasum -a 256 dist/easy-render-queue-bridge-0.1.0.zip > dist/easy-render-queue-bridge-0.1.0.zip.sha256
```

Update `0.1.0` to match `version` in `blender_manifest.toml` for each release.

Validate the ZIP layout before publishing:

```bash
unzip -l dist/easy-render-queue-bridge-0.1.0.zip
```

The archive root must contain `__init__.py` and `blender_manifest.toml` directly.

## License

Easy Render Queue Bridge is licensed under the GNU General Public License v3.0 or later. See `LICENSE`.
