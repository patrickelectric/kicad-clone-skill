# Website

A one-page showcase for a finished board: a film of the board rendered from the `.kicad_pcb` loops behind the
page, with the specs on top and the schematic and layout to explore at the bottom. Build it only when the user asks
for one. The rules come from corrections on the first one and from profiling it; the rest is marked
**Default**.

Never touch the KiCad files while building the site: `git diff` in the hardware repository stays empty.

## Film

Render with [silk reel](https://github.com/hridaya423/silkreel) (`npx silk-reel`), straight from the board file.

- Two 16:9 renders of 12 s each (360 frames at 30 fps): `--style trace`, then `--style plot`. Skip `montage` for a
  background loop.
- Pass `--title " "`, a single space. The film keeps its full 12 s and the end card stays blank, so the loop
  restarts without a name popping up.
- Render on Linux with the GPU through Vulkan. On NixOS:

  ```sh
  SILK_REEL_GL=vulkan LD_LIBRARY_PATH=/run/opengl-driver/lib \
      npx silk-reel <board>.kicad_pcb --style trace --aspect 16:9 --title " "
  ```

  A 1080p clip takes about 38 to 110 s there against about 17 min on the CPU. Don't render on macOS 13: the
  bundled Chrome crashes.
- Join the two with `ffmpeg`: `trace`, a 0.4 s fade through black, `plot`, and a 0.3 s fade in and out at the ends
  so the loop restarts clean.
- Encode for the page: H.264, 1280 x 720, 30 fps, `yuv420p`, `-movflags +faststart`, no audio track. Write
  `media/reel.mp4`, a poster frame `media/reel.jpg` and an Open Graph image `media/og.jpg`.
- The film is nearly all of the download: a 24 s clip at that size is about 8 MB. When the budget is tight, lower
  the bitrate, drop to 960 x 540 or add a VP9 or AV1 `<source>` before the H.264 one.

## Page

Plain HTML, CSS and JS in three files, no build step and no framework. Dark HUD look: cyan outlines, mono labels,
little else.

- A full-screen preloader (`INITIALIZING 000%`, the buffered share of the film) holds the page until the video
  has enough data and is playing, with a 7 s fallback so a stalled network or a blocked autoplay never traps the
  page. After its fade it goes to `display: none`, which stops its animations.
- The film is one fixed `<video autoplay muted loop playsinline preload="auto">` with the poster set. It is sharp
  behind the hero and sits under a dark scrim (about 0.90 opacity) behind the specs. A blocked autoplay starts on
  the first pointer or touch.
- Hero: eyebrow `by: <author>`, the board slug in bold, one short tagline. If an italic or display font
  clips the last glyph of the slug, give the heading some right padding.
- No top navbar, no stats bar (board size, track count, part count), no footer of disclaimers or render notes.
  Leave all of them out.
- Specs in a bento grid of short cards: the MCU with its package and the interfaces it gives (USB-C device,
  Ethernet, serial, CAN, flash drive), the board size and finish, the main buses or outputs, `SENSORS X <n>` with
  one pill per chip, and the connectors as pills. A card says what the board does, not how it was routed:
  no layer count, no thickness, no routing card, no power-path chip card.
- **Default:** a small `<canvas>` visual where it helps a card, drawn with no library: for the sensors, an
  outlined 3-axis gyroscope, nested gimbal rings that each turn on their own axis with a spinning flywheel inside,
  cyan rings and ice-white flywheel on a transparent background, sized for `devicePixelRatio` (cap it at 2).
- `<meta name="description">`, `og:title`, `og:description`, `og:image` and `theme-color` set.

## Design viewer

The last section, `#viewer`: the schematic and the PCB in two linked panes. Click a part or a net in one and the
other shows it.

- Self-host [KiCad WebView](https://github.com/wayri/kicad-webview), the unmodified lite build from npm
  (`@wayrisignals/kicad-webview`, `dist/lite`), in `vendor/kicad-webview/` with its `LICENSE` (MPL-2.0) and the
  MIT notices of Three.js and fzstd. Dark theme. No CDN.
- Copy the design into `design/`: the `.kicad_sch` sheets, the `.kicad_pcb`, the `.kicad_pro` and a
  `project.json` that lists them (`entry` is the board, `files` holds `path` and `url` for each). These are
  read-only copies for the page; the KiCad files in the hardware repository stay as they are.
- Strip the `(filled_polygon ...)` blocks from the board copy in `design/`, never from the board in the hardware
  repository. They are the zone fills KiCad saves, about half of the file. Cut them with a pass that counts
  balanced parentheses and skips quoted strings, not a regex. The viewer still draws the zone outlines, tracks,
  vias and pads, cross-probing doesn't change, the download is about half, and the traces and pads read better on
  the dark background without the fill.
- Load nothing until the reader gets close. An `IntersectionObserver` on `#viewer` with `rootMargin: '400px 0px'`
  imports the viewer module and loads `design/` the first time it fires, then disconnects. Until then the panes
  show a `LOADING DESIGN` status, and on failure a message to reload.
- When `#viewer` reaches the middle of the screen, the film fades to `opacity: 0` (1 s transition) and the video
  pauses once the fade is over. Scrolling back up brings it back and plays it again.
- Show the sheet that holds the circuit, not a front page with only sheet symbols.

### Layout

- The section spans the full width of the page: no `max-width`, and side padding of 12 to 16 px
  (`clamp(12px, 1.2vw, 16px)`), so the schematic and the layout get as much horizontal space as possible.
- Centre the section's eyebrow, heading and subtitle above the panes (`text-align: center`), not against the left edge.
- The page ends with the viewer: no production files, BOM or Gerber downloads under it, and no `production/` folder
  copied into the website repository.
- 900 px and wider: two panes side by side, schematic on the left, layout on the right.
- Below 900 px: one pane, the schematic first, with a button in the pane header's top right corner that flips to
  the layout and back. Stack both panes in the same grid cell and hide the inactive one with `visibility: hidden`
  and `pointer-events: none`, never `display: none`: both viewers keep their size, camera and selection, so the
  flip shows the part that was picked in the other pane.
- A one-line readout under the panes names the selection: the reference with its value or pin, or the net.
  `NOTHING SELECTED` when there is none.

### Cross-probing

Link the two viewers in the page, not with the library's `linkViewers()`. That helper selects the footprint but
leaves the camera on the whole board, where a 0402 is a few dimmed pixels, worst on a phone, and it never forwards
nets.

- Turn off the properties drawer that opens on select (`setInspectOnSelect(false)`): it covers the drawing, and
  the readout under the panes already names the part.
- Parts and pins: map a footprint to its symbol through the symbol UUID the board saves in the footprint path,
  both ways. Select the part, or the pin or pad by number, with `locate: false`, then centre the camera on the
  selection and zoom to a fixed span: about 14 mm of board or 70 mm of sheet across the smaller side of the pane.
- Nets: a net drawn in a sub-sheet is `/<Sheet>/<NET>` on the board and `<NET>` on the sheet. A board net matches
  when it equals the sheet name or ends in `/<NET>`; forward it only when exactly one board net matches. Going
  from the board to the sheet, take the longest sheet net the board name ends with. Select the net and fit the
  whole drawing, since a net spans the board.
- Clicking empty space in one pane clears the selection in both. Guard the forwarding with a flag so the select
  event of the other viewer doesn't bounce back.
- Dispose both viewers on `pagehide`.

## Performance

Measured in headless Chrome with software rendering: with the two blurs below the specs section ran at 16 fps,
without them at about 60.

- Zero external requests: system font stacks, no Google Fonts, no CDN, the favicon inline as an SVG data URI.
  HTML, CSS and JS together stay around 25 KB, under 10 KB gzipped.
- Never put `filter: blur()` on the full-screen video or `backdrop-filter: blur()` on cards over the video. Both
  re-blur every video frame. Use the dark scrim and near-opaque card fills instead (`rgba(8, 13, 22, 0.86)` to
  `0.90`), with a crisp cyan border and an inset highlight.
- A canvas animation draws at 20 Hz: skip `requestAnimationFrame` callbacks until 50 ms have passed (a few ms of
  slack so a 60 Hz display lands on every third frame) and advance the angles by the elapsed time, so the speed
  does not depend on the frame rate.
- Pause what nobody can see:
  - the preloader goes to `display: none` once it has faded;
  - an `IntersectionObserver` pauses the hero's CSS animations and each canvas loop when they leave the screen;
  - `visibilitychange` pauses the video and the canvas loops while the tab is hidden, and resumes the video only
    if it was playing;
  - `prefers-reduced-motion: reduce` stops the CSS animations and leaves each canvas on a still frame.

## Checks

- Headless Chrome at 1440 x 900 and at 390 x 844: 0 console errors, 0 failed requests. Look at the screenshots of
  the hero and of the specs at both sizes.
- Profile the specs section with the film playing and a hidden tab. The tab hidden should draw nothing.
- The viewer, at both sizes:
  - the first load makes no request to `vendor/kicad-webview/` or `design/`; they start only near `#viewer`;
  - the section runs the full width with its heading centred, and the page has no horizontal overflow;
  - nothing below the viewer, and no `production/` in the site folder;
  - the film is at opacity 0 and paused while the viewer is on screen, and plays again above it;
  - selecting a small passive in the schematic centres the layout on its footprint, close enough to see it;
  - on the phone size, the flip button shows the same part selected in the other pane, and back;
  - a net from a sub-sheet selects the board net with its sheet prefix, and the other way;
  - the board copy in `design/` has balanced parentheses and no `(filled_polygon` left;
  - 0 console errors after loading and clicking through.
- `git diff` in the hardware repository is empty.

## Publishing

- The site goes in the user's own static site repository (for example their GitHub Pages repository), under
  `<board-slug>/`, on `master`. It is served at `<your-site>/<board-slug>/`.
- One commit, `<board-slug>: Add first version`, authored with the user's own git identity and their
  `Signed-off-by`. Push only when asked.
- If SSH is refused with `publickey`, push over HTTPS with `gh` as the credential helper:
  `git -c credential.helper='!gh auth git-credential' push https://github.com/<user>/<site-repo>.git master`.
- Wait for the Pages build, then check the live page returns HTTP 200 and `media/reel.mp4` answers a range
  request with HTTP 206 (`curl -sI -r 0-1023 <url>/media/reel.mp4`). Without range support the film won't seek or
  loop in Safari.
