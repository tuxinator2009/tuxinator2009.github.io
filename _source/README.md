# Website source authoring

Edit HTML documents here, not generated pages at the repository root. Each source path maps directly to the same output path without the `_source/` prefix. Root HTML files define primary categories; matching directories contain secondary pages. Only two navigation levels are supported.

Use root-relative URLs for shared resources and published content links. Preview source pages through a local HTTP server at `/_source/...`. Source navigation placeholders may link to other source pages for convenient previewing; content links normally point to generated pages and may require a build before they work. Templates are reserved in `_templates/`.

## Page conventions

Each page starts with the exact `<!DOCTYPE html>` followed by an LF newline, has a head/title, and contains exactly one ordered pair of navigation comments:

```html
<!-- BEGIN NAVIGATION -->
<nav class="primary-navigation" aria-label="Navigation placeholder"></nav>
<!-- END NAVIGATION -->
```

Placeholder navigation can contain real preview links. The builder replaces the entire region between the markers, not the surrounding document content.

Optional head metadata:

| Name | Meaning |
| --- | --- |
| nav-title | Navigation label; defaults to document title |
| nav-section-title | Category landing page's secondary label; defaults to navigation title |
| nav-order | Integer order; explicit values precede unspecified entries |
| nav-hidden | true or false; defaults to false |

Category landing pages appear first in their secondary bar. Hidden categories cannot contain children. Unspecified ordering and ties are resolved by case-insensitive title and path. Primary active state identifies the category; aria-current identifies the exact page.

## Builder commands

Run from the repository root with Python 3.11 or later.

| Command | Purpose |
| --- | --- |
| python3 build.py | Generate missing or stale pages |
| python3 build.py --check | Read-only consistency report |
| python3 build.py --list | Display discovered hierarchy |
| python3 build.py --check --verbose | Include unmanaged public files |
| python3 build.py --prune | Generate and remove verified orphaned output |
| python3 build.py academic.html | Generate only the specified output page |

Use a full build after navigation changes. Existing unmanaged output is never overwritten; migrate it explicitly after reviewing and preserving its content. Conflicts prevent all planned writes. Pruning deletes only output with the exact ownership header and absent source. Combining --check and --prune remains read-only.

The check exit status is 0 for synchronized output, 1 for stale, missing or orphaned pages, and 2 for errors or conflicts. Generated pages are committed alongside sources.

## Verification

```sh
python3 build.py --check
python3 check_links.py
python3 -m unittest discover -s _tests -v
```

The link checker validates local HTML href/src references and HTML anchors, including downloadable resources. Hidden and underscore-prefixed files and directories are excluded from public discovery. External URLs are skipped. CSS URLs, srcset, JavaScript-generated references, base URL overrides, and external availability are not checked. Exit codes are 0 for success, 1 for broken references, and 2 for operational errors.

Review source and generated pages in a browser, including responsive layouts, before committing. Regression tests use temporary fixtures rather than modifying the real website.
