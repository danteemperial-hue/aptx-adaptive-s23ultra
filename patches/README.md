# Payload patch

The build uses the vendored tree in `payload/src`, which is Shizuka commit
`c7d0cd9cf30337fb80f6532920197a61dc9a3357` with this diff already applied. You
do **not** need to clone anything to build.

`port-vs-shizuka.diff` is kept as reviewable provenance: it shows exactly which
constants differ from upstream S25 and nothing else. All 14 hunks apply at
offset 0 against that commit.

If you want to reproduce the vendored tree from scratch:

```sh
git clone https://github.com/EmilyTsum/Shizuka Shizuka
git -C Shizuka checkout c7d0cd9cf30337fb80f6532920197a61dc9a3357
git -C Shizuka apply -p1 ../patches/port-vs-shizuka.diff
```

The repository is archived, so that commit is the last one the diff was checked
against. The addresses in `tools/inputs.py` are what actually matter for the S23
build; the diff only carries them into the payload sources.
