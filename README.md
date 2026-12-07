# FIRST NOTE — Badge Presentation Sprint v3

[![make.fun](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![rank](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/yappp4/badge-presentation-sprint-v3-yapp/rank.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)
[![reward](https://make.fun/badge/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52/yappp4/badge-presentation-sprint-v3-yapp/reward.svg)](https://make.fun/bounty/u-akun-cuan-first-note-badge-presentation-sprint-43a29b52)

A concert-stage presentation of the FIRST NOTE stamp: a big gold seal
under a spotlight, with the name, the Prelude Pass number and the
8-note melody on a wide cream ticket below — every detail large enough
to read at a glance, nothing buried in empty interface.

- **Name:** yapp-yapp
- **Prelude Pass:** #0042
- **Melody:** C4 E4 G4 A4 G4 E4 D4 C4 (on a full-width staff, labelled)
- **Badge:** FIRST NOTE — earned on Soundcheck, Symphony Prelude

## What changed vs v2 (rank 37/418, outside paid top 8)

The v2 frame was a plain white passport card: ~40% of the canvas was
dead white space, the seal sat small in the middle, the words FIRST /
NOTE were printed on gold rectangles that visibly cut across the seal's
inner ring, and the melody — one of the three judged details — was the
smallest element on the page, squeezed into a strip at the bottom. The
tiny gold triangle markers barely read as annotation at all.

v3 rebuilds the scene from zero to fix each of those defects:

1. **No dead space:** a deep-navy stage fills the whole canvas, with a
   spotlight cone and radiating sound-wave arcs around the seal.
2. **Seal words engraved, not pasted:** FIRST and NOTE are drawn straight
   onto the gold, sized to clear the inner ring — no rectangular patches.
3. **Melody promoted:** a full-width staff with big note heads, stems and
   bold labels under every note, on its own ticket row.
4. **A moment, not a form:** the first note itself — one large eighth
   note — is the centre of the seal, so the image reads as a performance.
5. **Annotation that serves:** the ticket's labelled rows (NAME, PRELUDE
   PASS, MELODY) replace the unreadable triangles.

## How it is built

`main.py` renders `entry.png` (1024×1024, well under 1 MiB) at run time
with the Python standard library only — the grader has no Pillow, so
the program carries its own 5×7 bitmap font, its own scanline shape
fills and its own hand-written PNG encoder (zlib + CRC32). No
pre-rendered image is shipped, no network is used, and the output is
fully deterministic: the same bytes on every run.

The entrypoint resolves its output directory from `MAKEFUN_OUTPUT_DIR`
(default `/output`), never hardcodes it, and never changes permissions
on the output directory itself — only the written `entry.png` is set to
mode 0644.

## Entry

- Competition: `u-akun-cuan-first-note-badge-presentation-sprint-43a29b52`
- Built for make.fun — see the bounty page linked from the badges above.
- License: MIT
