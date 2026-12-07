# Icons

Every SVG here is Font Awesome **Free 6.7.2**, under CC BY 4.0 (see
`font-awesome-license.md`). Deliberately not the whole of Font Awesome: the full Free
set is 2,060 files and 8.3 MB, and the app bundlers copy this whole directory into
every build, so it holds what the apps actually reference and nothing else.

## Adding one

Icons come from the `@fortawesome/fontawesome-free` npm package, not from
fontawesome.com (which is not reachable from the build environment):

```bash
curl -sO https://registry.npmjs.org/@fortawesome/fontawesome-free/-/fontawesome-free-6.7.2.tgz
tar xzf fontawesome-free-6.7.2.tgz
cp package/svgs/<style>/<name>.svg hygu/resources/icons/<name>-<style>.svg
```

A file is named `<name>-<style>.svg` for the icon Font Awesome calls `<name>` in
`svgs/<style>/`, so any file here maps back to its source without a lookup. Use Font
Awesome's canonical name rather than one of its aliases — `floppy-disk`, not `save`.

QML refers to an icon by that filename minus the extension, e.g.
`IconButton { img: 'trash-solid' }`.

Two rules for the set as a whole. Keep it to one Font Awesome version, and keep it
**Free**: nothing commercially licensed may ship in a distributed app. Font Awesome 7
redraws a number of glyphs, so moving to it is a visual change across both apps rather
than a version bump.

`spinner.svg` does not follow the naming convention and is referenced by neither app.
