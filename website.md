# Website

A one-page showcase for a finished board: a film of the board rendered from the `.kicad_pcb` loops behind the
page, with the specs on top. Build it only when the user asks for one. The rules come from corrections on
the first one and from profiling it; the rest is marked **Default**.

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
