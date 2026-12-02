# Website source

Edit HTML documents here, not generated pages at the repository root.
Each source path maps directly to the same output path without the _source prefix.
Root HTML files define primary categories; matching directories contain secondary pages.
Use root-relative URLs for shared resources and links. Preview source pages through
the HTTP server at /_source/... . Templates are reserved in _templates/.

Each page starts with <!DOCTYPE html>, has a head/title, and contains exactly one
ordered pair of navigation comments:

```html
<!-- BEGIN NAVIGATION -->
<nav class="primary-navigation" aria-label="Navigation placeholder"></nav>
<!-- END NAVIGATION -->
```

Optional head metadata: nav-title (defaults to title), nav-section-title (landing
page's secondary label), nav-order (integer, ordered before unspecified entries),
nav-hidden (true or false). Category landing pages appear first in their secondary
bar. Hidden categories cannot contain children. Only two levels are supported.

Run python3 build.py from the repository root. --check is read-only and returns
1 for stale, missing or orphaned pages, 2 for errors, and 0 for synchronized output.
--verbose lists unmanaged visible files; --list displays the hierarchy.
--prune deletes only output with the exact ownership header and absent source.
--check --prune remains read-only. A positional output path builds only that page.
Use a full build after navigation changes. Existing unmanaged output is never
overwritten; migrate it explicitly after reviewing and preserving its content.

Generated pages are committed alongside sources. Local link checking is deferred.
Milestone 1A does not migrate existing pages.
