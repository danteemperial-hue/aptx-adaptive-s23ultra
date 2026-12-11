# Payload sources

Vendored copy of the Shizuka payload, so the build does not depend on an
archived repository. Source: <https://github.com/EmilyTsum/Shizuka> at commit
`c7d0cd9cf30337fb80f6532920197a61dc9a3357`, with
`patches/port-vs-shizuka.diff` applied (14 hunks, offset 0).

- License: GPL-2.0-only, see the repository root `LICENSE` and `NOTICE.md`.
- Only the files needed to build the payload are kept here; the upstream
  `docs/`, `tools/`, `tests/`, `profiles/` and `tools/android-app/` trees are
  not included.
- The only changes are the S23 address constants listed in the diff. If you
  want to review them against upstream, run:

  ```sh
  git clone https://github.com/EmilyTsum/Shizuka /tmp/Shizuka
  git -C /tmp/Shizuka checkout c7d0cd9cf30337fb80f6532920197a61dc9a3357
  git -C /tmp/Shizuka apply -p1 --stat "$PWD/patches/port-vs-shizuka.diff"
  ```

`tools/build_payload.py` uses this directory by default (`--src` overrides it).
