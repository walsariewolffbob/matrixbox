# RevampedDepartures v1.2 development

An expanded and redesigned version of the official **MatrixBox Departures** app, with additional display layouts, more control over how departures are shown, an improved web interface and an integrated SkinStore for downloading custom display skins.

The app builds on the official MatrixBox Departures project and incorporates selected improvements from the official v1.029 app, while retaining its own skin architecture and additional functionality.

> **Development status:** Stages 1–4 have received simulator approval. Stage 5 Hotfix 4 is the approved baseline; 1.2.0.6 is the release candidate awaiting simulator and physical hardware testing. Target system: MatrixBox 1.034. Physical hardware and paired-phone testing are required before public release.

## What's new in the v1.2 development series

- Native MatrixBox CSS, navigation, themes, LED control and error notifications.
- Reduced fetching while the display is off, stale departure expiry, improved HTTP buffering and refresh scheduling.
- Optional List vehicle, crowding and right-aligned platform icons; periodic station-name splashes.
- Cooperative socket reading, animation-only hooks, bounded glyph caching and incremental JSON parsing.
- Shared validation for a subset of web and paired-phone settings, including List icons. The system phone interface can also expose station selection, compatible views and List font size; detailed skin options and SkinStore remain on the device's web page.
- Merged operator catalogue in `operators.json`; previous regional operators are retained. Optional Cyrillic and Japanese glyph loading in List only.

International fonts: Cyrillic uses the existing `/fonts/font_cyrillic.py` as data when available, or downloads and validates the official font and caches it as `/fonts/revamped_cyrillic.txt`. Japanese uses the official glyph helper for the Large and Small fonts, with a bounded in-memory cache. Neither path executes remote code. Missing glyphs or an unavailable helper do not prevent departure rendering. These additional requests can still interrupt animation briefly.

Development installation: merge the changed-file package with the previous approved build and remove the previous version marker. Preserve `settings.txt`, existing skin manifests/assets, and the SkinStore catalogue. Do not publish these incremental packages as complete app installers. The final public version must sort above 1.2.0.6 under the numeric version comparator.

## What's new in v1.1

- Integrated SkinStore with installation, updates, reinstallation, uninstallation and latest error reporting.
- Three additional display skins: U-Bahn Berlin, VBZ Zürich and DSA Westfrankenbahn.
- Improved List destination scrolling, including independent scrolling in combined station layouts.
- Continuous traffic disruption and custom text tickers in List.
- Optional staggered fetching of departures from multiple stations.
- Configurable departure data server and optional direct Danish Rejseplanen API access.
- Optional retention of the last known departures during connection errors, with red warning LEDs.
- Improved startup and station-selection splashes, reorganised settings and more robust font handling.
- Selected memory, rendering and networking optimisations.

---

# Features & Improvements

## Departure layouts

RevampedDepartures supports the following display styles. The available layouts and number of departures depend on the display size and installed skins.

| View | Description |
| --- | --- |
| **List** | Built-in general-purpose departure list, with configurable fonts, clock, colours, scrolling destinations and support for multiple stations. |
| **SL Classic** | Inspired by traditional Stockholm departure displays, with configurable scrolling messages. |
| **TfL DLR** | Inspired by London's Docklands Light Railway displays. The next departure is shown prominently above two smaller departures, with an optional clock. Departure order or line numbers can be displayed. |
| **BVG U-Bahn** | Amber departure display with enlarged line numbers and a choice of countdown formats. |
| **VBZ Zürich** | Zürich-inspired display with Classic and Color styles. Color supports Swiss line colours and SL transport colours when the necessary data is available. |
| **DSA Westfrankenbahn** | Railway-style departure board with Standard and Compact layouts, a footer clock and optional destination scrolling. Platform and delay information is displayed when provided by the shared data source. |

The international skins use the same station selection and departure data pipeline as the other skins. They are not restricted to their respective countries or to specific stations. DSA no longer requires its own separate departure API.

## Skin architecture and SkinStore

Display styles are separated from the application core. Each external skin owns its rendering, layout behaviour and view-specific options.

Installed skins are stored in `skins/<id>/`, with a `manifest.json`, `renderer.py` and any required assets such as fonts. `skinloader.py` discovers compatible installed skins and loads their renderer hooks. Shared departure data and display primitives live in `functions.py`.

**List is built into the app** and does not require an installed skin. It serves as the fallback if another skin cannot be loaded or encounters a rendering error. List and SL Classic are protected against uninstallation through SkinStore.

To obtain additional skins, open **Advanced → Download skins** in the web interface. SkinStore supports:

- Installing, updating, reinstalling and uninstalling skins.
- Checking skin versions and minimum required app versions.
- Staged downloads, package validation, backups and rollback if installation fails.
- Discovering manually installed skins, including skins not listed in the repository.
- Configuring a custom repository and refreshing the catalog and inspecting the latest error.

The downloadable skin catalog is maintained in the repository's `catalog.json`. The bundled `skinstore-catalog.json` can be used as an offline fallback. Installed skins are discovered independently through their manifests.

Additional skins are available through the [matrixboxSkins repository](https://github.com/walsariewolffbob/matrixboxSkins), subject to the current catalog contents.

## Dynamic departure times

Stockholm departure displays switch between countdowns and clock times depending on how far away the departure is. This behaviour is mirrored in the app: departures more than 30 minutes away are shown as clock times rather than countdowns. You can also force departures to use countdowns or clock times instead.

When a departure is less than one minute away, the display can show `Nu` instead of a numeric countdown. Both this text and the minutes abbreviation can be edited in the web interface.

## Night bus highlighting

Night buses can optionally be highlighted in red, making the transition between daytime and night traffic easier to spot. This is particularly useful with the DLR layout, where departure order numbers can be shown instead of normal line numbers.

Highlighting can be turned **On**, **Off**, or set to **Mixed Traffic**, where highlighting is only used when daytime services and night buses are visible at the same time.

The night bus highlighting in List and TfL DLR is for now restricted to SL stations, pending a more reliable nightbus-finding logic. 
For other operators, highlighting is set to Off and the control is disabled. The previous preference is retained when switching back to SL.

## Long destinations and scrolling messages

The **Long destinations** setting allows you to choose between **Scroll** and **Abbreviate**, where supported by the selected skin. Built-in and user-defined destination abbreviations are available. U-Bahn and VBZ use abbreviations rather than destination scrolling.

In List, long names scroll back and forth within their own destination area without overlapping line numbers, departure times or neighbouring columns. Scrolling positions are retained across departure refreshes when the destination remains unchanged.

Several skins also support additional scrolling messages:

- **List:** Continuous bottom-row ticker displaying traffic disruptions or custom text. The normal departure layout returns when there is no message to display.
- **SL Classic:** Messages can appear before or after the departure list, or in a ticker beneath the first departure.
- **TfL DLR:** The lower two departure rows temporarily move away while the message scrolls across the screen. The interval between messages can be configured.

Traffic disruption information is available for supported operators (SL and Västtrafik); custom messages do not depend on the operator.

## Multiple stations and staggered fetching

List supports displaying departures from multiple stations, including combined column layouts and merged departures on XS.

Optional staggered fetching in combined List mode reduces network traffic by refreshing one station per update cycle after the initial fetch of all stations. The remaining stations use their cached departure data, with countdowns recalculated against the current time.

With a 20-second update interval, two stations are each refreshed approximately every 40 seconds, and three stations approximately every 60 seconds. This reduces departure requests by approximately 50% and 67%, respectively, but newly announced delays and cancellations may take longer to appear.

Staggered fetching is disabled by default and is not used in XS merged mode.

## Data connections and connection errors

The departure data server can be configured under **Advanced → Developer**. The default remains `data.t-skylt.se:90`.

Danish stations can optionally use a personal Rejseplanen API key for direct station searches and departure fetching. Without a key, the normal shared data server is used.

When a departure request fails, the app normally displays a connection error. Enabling **Keep last departures on connection error** instead retains the last successfully loaded departure information and adds two red warning LEDs in the bottom-right corner. Retained data expires after five minutes, evaluated at refresh.

The displayed times are frozen during an actual connection failure to distinguish stale information from live updates. The warning disappears once fresh data is received. In combined List mode, other stations can continue updating independently. If no previous data is available, the normal connection error is shown.

This option is disabled by default. It applies to failed departure requests; complete Wi-Fi disconnections still use the existing Wi-Fi recovery mechanism.

## Improved web interface

Settings are grouped according to what they affect, with skin-specific options shown only when relevant. Unsupported combinations are hidden or disabled.

The interface provides control over:

- Station, transport type, direction and line filtering.
- Departure layouts, time formats and clock display.
- Line and time colours, night bus highlighting and scrolling text.
- List font size (except XS), within the view's Display settings card.
- Physical button behaviour and screen control.
- Screen and destination formatting options in expandable Advanced subcards.
- Data server, staggered fetching and connection-error behaviour.

SkinStore uses the same visual styling as the main settings interface. Changes to persistent settings are saved using the Save button.

## Configurable physical button

The MatrixBox button no longer has to use the standard short-press/long-press behaviour. Both actions can be configured from the web interface, with options to toggle the screen, switch views or (for a long press) exit the app.

This is primarily useful for boxes dedicated to Departures, where the normal long-press exit behaviour may not always be needed.

## Remote screen control

The physical display can also be controlled over the network while the app is running. This makes it possible to control the MatrixBox from another system, such as Home Assistant. Replace `YOUR-IP` with the IP address of your MatrixBox:

| Address | Action |
| --- | --- |
| `http://YOUR-IP/?screen_power=off` | Turn the display off |
| `http://YOUR-IP/?screen_power=on` | Turn the display on |
| `http://YOUR-IP/?screen_power=toggle` | Toggle the display |
| `http://YOUR-IP/?screen_state=1` | Return the current display state as JSON |

The physical button and the button in the web interface continue to work normally. Routine departure requests pause while manually switched off or disabled by the weekly timer. No-departures sleep checks every five minutes; waking triggers a refresh.

> Remote screen control is implemented inside the app rather than the MatrixBox core, so these endpoints are only available while this app is running.

---

# Status

RevampedDepartures is still under active development. v1.1 brings together the modular skin architecture, integrated SkinStore, additional international layouts and a series of improvements to the shared departure pipeline and web interface.

The app has been tested in the simulator throughout development. Physical MatrixBox testing remains important, especially for memory consumption, animation performance and repeated skin changes. Direct Rejseplanen API access has not yet been validated with a live personal API key during development.

Some more aggressive HTTP parser changes were deliberately deferred to preserve reliable departure fetching. SkinStore remains catalog-based rather than automatically discovering downloadable skins from GitHub.

The earlier `v0.1.5.1` release was retained as `RevampedDepartures_Legacy`; it does not include all of the features described for v1.1.

***If you try the app and find a bug, graphical issue or behaviour that doesn't seem right, feel free to get in touch or open an issue.***

## Planned

Further development will focus on physical hardware validation, improvements to existing skins, compatibility with new MatrixBox firmware and continued development of the skin ecosystem.

> **Disclaimer:** RevampedDepartures is an unofficial modification of MatrixBox and is not part of the official MatrixBox project. It is distributed under the applicable open-source licence; see the licence in the repository root.

### Release candidate web settings

Advanced contains Screen (including timer, rotation and sleep), Formatting (including time format and departure count), Connections (retained departures and staggered fetching), and Developer (data server, Danish API key and latest app error). Wi-Fi, LED controls and theme belong to the native MatrixBox navbar. SkinStore uses native notifications and a Latest error section; the system error log is managed by MatrixBox.
