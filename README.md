# Foil Preview for Krita — Documentation

Beta plugin · written for Krita 5.2.3 on Windows

## Overview

Foil Preview adds a docker to Krita that shows your canvas as a card you can tilt in 3D. Everything painted on a layer named `Foil` shines like stamped foil, with a movable light, sparkle dots and an optional holographic effect.

The effect exists only in the preview docker. The plugin does not change your document, and it has no export. This is an unofficial plugin, inspired by Procreate and not affiliated with its developers.

## Requirements

- Krita 5.2.3 (the version it was built for). It uses PyQt5, so it will not load unchanged in Krita 6.
- A document in RGB/Alpha, 8-bit.
- No extra Python packages and no OpenGL code: all drawing uses Qt.

## Installation

1. In Krita, open **Tools → Scripts → Import Python Plugin from File**.
2. Select `foil_preview.zip` without unpacking it, and agree to enable the plugin.
3. Restart Krita.
4. Open **Settings → Dockers → Foil Preview (beta)**.

If the docker is missing, check that the plugin is enabled in **Settings → Configure Krita → Python Plugin Manager**, then restart.

To update, import the new zip, agree to overwrite the files and restart.

## Quick start

1. Create or open an RGB 8-bit document.
2. Add a layer named exactly `Foil` and keep it at the top of the layer stack.
3. Paint on it with any brush. The paint color becomes the foil color, for example `#D7AA3C` for gold or `#B8BCC4` for silver.
4. Drag the card in the docker to tilt it.

## Mouse controls

| Action | Result |
| --- | --- |
| Left drag | Tilt the card, up to 40° on each axis |
| Right drag | Move the light |
| Middle drag | Pan the view |
| Mouse wheel | Zoom toward the cursor (25% to 800%) |
| Left double-click | Reset tilt, zoom and pan |

## Settings

The **Hide settings** button hides the tabs and status messages to give the picture more room. **Show settings** brings them back.

### View tab

| Control | What it does |
| --- | --- |
| Auto refresh | Re-reads the document about every 1.5 seconds. It waits while a mouse button is held down. On by default. |
| Refresh | Re-reads the document now |
| Sway | Tilts the card automatically |
| Holographic | Adds a rainbow that spreads around the light source |
| Zoom - / Zoom + | Zooms out or in |
| Reset view | Resets tilt, zoom and pan |

### Light tab

| Control | Range | Default |
| --- | --- | --- |
| Position X | 0–100% | 35% |
| Position Y | 0–100% | 30% |
| Brightness | 0–100% | 70% |
| Light size | 0–100% | 60% |
| Light color | Any color | `#FFF4D6` (warm white) |

The light affects only the foil. The reflection also slides as you tilt the card.

### Texture tab

| Control | Range | Default |
| --- | --- | --- |
| Dot size | 1–16 px, measured on the preview image | 3 px |
| Dot density | 0–100% (0% removes the dots) | 26% |
| Dot opacity | 0–100% | 100% |

The dots stay white whatever the light color is. They twinkle as the card tilts.

## Limitations

- Foil is drawn over all other layers, so artwork above the `Foil` layer is covered by it.
- The `Foil` layer’s opacity and blending mode are not applied to the foil effect.
- Transparent areas of the document appear white.
- The preview is limited to 1400 px on its longer side.
- Settings are not saved between Krita sessions.
- There is no export of images, video or 3D files.

## Troubleshooting

| Problem | Solution |
| --- | --- |
| “No open document” | Open a document, then press **Refresh** |
| “Create a layer named Foil and paint on it.” | Check the layer name, including the capital F |
| “An 8-bit RGB/Alpha document is required.” | Convert the image to RGB/Alpha, 8-bit |
| Changes do not appear | Turn on **Auto refresh** or press **Refresh** |
| Krita or the preview feels slow | Turn off **Sway** and **Auto refresh**, or lower `MAX_SIDE` |
| Old version after an update | Restart Krita |

## For developers

On Windows the plugin is usually installed in `%APPDATA%\krita\pykrita`.

| File | Purpose |
| --- | --- |
| `foil_preview.desktop` | Plugin metadata for Krita |
| `foil_preview/__init__.py` | Registers the docker |
| `foil_preview/docker.py` | Rendering and user interface |

Constants at the top of `docker.py`:

- `LAYER_NAME` (`"Foil"`): the layer treated as foil.
- `MAX_SIDE` (`1400`): preview size in pixels. Higher is sharper and slower.
- `MAX_TILT` (`40`): maximum tilt in degrees.

Main parts of the code: `make_grain` creates the dot texture, `Card.compose` builds the foil effect, `Card.view` applies the 3D transform, and `FoilDocker.refresh` reads the document.

To uninstall, close Krita and delete the `foil_preview` folder and `foil_preview.desktop` from the `pykrita` folder.
