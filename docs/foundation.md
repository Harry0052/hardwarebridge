# Foundation

The part under test is a pure callback: given one sample and the previous monitor state, compute acceptance and the degraded flag. That function is C11 in `src/monitor.c`, with a small host in `src/host.c` that reads lines on stdin and writes JSON lines. Python parses the Intel Lab log, checks an independent copy of the same transition rules, and builds the static page.

Renode would be a reasonable next step for CPU and radio emulation, and ESP-IDF would be the path for an ESP32 adapter. Neither is compiled or claimed here. The log is a recording from Mica2Dot motes running TinyDB on TinyOS. This repository does not build TinyOS and does not speak to a radio.

The page is static files. Relative URLs are what makes the same `dist/` directory work from `python3 -m http.server` and from GitHub Pages at `/hardwarebridge/`.
