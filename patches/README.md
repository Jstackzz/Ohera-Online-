# Our changes to the pinned tools

`patches\zakuro\NNNN-*.patch` and `patches\3dsrecomp\NNNN-*.patch` are applied in order by
`python -I tools\build\build.py --step tools` (with `git am --3way`) on the commits pinned in that script, on
a local branch `opfg` in `external\<name>`. Why a series and not a fork: `docs\BUILD.md`.

**The series is empty**: the Phase 0 gate passed on unmodified Zakuro v0.2.33 and 3dsrecomp `730fbac`.

To add a change: commit it on `opfg` in `external\<name>`, then

    git -C external\<name> format-patch <pinned commit>..opfg -o ..\..\patches\<name>

and commit the patch files here. To check the series still applies: `build.py --repin`.

Zakuro and 3dsrecomp are MIT, by fearkov; a patch here is a change to their code under their licence.
