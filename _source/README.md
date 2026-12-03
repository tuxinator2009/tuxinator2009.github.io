# Website source authoring

Edit HTML documents here, not generated pages at the repository root. Each source path maps directly to the same output path without the `_source/` prefix. Root HTML files define primary categories; matching directories contain secondary pages. Only two navigation levels are supported.

Use root-relative URLs for shared resources and published content links. Preview source pages through a local HTTP server at `/_source/...`. Source navigation placeholders may link to other source pages for convenient previewing; content links normally point to generated pages and may require a build before they work. Templates are reserved in `_templates/`.

## Page conventions

### Document structure

Each page starts with the exact `<!DOCTYPE html>` followed by an LF newline, has a head/title, and uses `id="top"` on the opening body tag:

```html
<body id="top">
```

Each page also includes a Back to Top control immediately after the footer and before the closing body tag:

```html
<a href="#top" class="back-to-top" aria-label="Back to top" title="Back to top">↑</a>
```

The control provides convenient access to the beginning of the page regardless of scroll position or viewport dimensions. Its appearance and fixed positioning are managed by the shared stylesheet. The accessible label and tooltip should be retained because the visible control uses an arrow rather than descriptive text.

### Navigation

Each page contains exactly one ordered pair of navigation comments enclosed within a shared navigation container:

```html
<div class="nav-container">
    <!-- BEGIN NAVIGATION -->
    <nav class="primary-navigation" aria-label="Navigation placeholder"></nav>
    <!-- END NAVIGATION -->
</div>
```

The navigation container must remain outside the navigation comment markers so that it is preserved during generation. Placeholder navigation can contain real preview links, including both primary and secondary navigation bars where appropriate. The builder replaces the entire region between the markers, not the surrounding container or document content.

The shared stylesheet applies responsive sticky positioning to the navigation container, keeping the primary and secondary navigation bars together when scrolling. Sticky positioning is enabled only when sufficient viewport width and height are available. On smaller viewports, navigation remains in the normal document flow to avoid obstructing content. Scroll padding accommodates the sticky navigation when following links to section anchors.

### Navigation metadata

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

## Shared component reference

The permanent developer reference at `_preview/components.html` demonstrates existing academic and portfolio components as well as the shared project presentation components. Serve the repository root locally and open `/_source/_preview/components.html`. The reference uses the real shared stylesheet, non-linking navigation specimens, illustrative content, and self-contained media placeholders. It does not require a build or external services.

The builder and public link checker skip underscore-prefixed directories, including `_preview/`. Preview documents therefore do not require navigation markers or navigation metadata and are not generated as public pages. Verify their links and appearance manually.

Change shared colors in the `:root` design tokens in `style.css` and reload the reference to evaluate the effects. Avoid project-specific color overrides in shared components.

| Component | Markup and classes |
| --- | --- |
| Existing cards | article elements inside portfolio-links, enhancement-flow, architecture-comparison or artifact-links |
| Existing callouts and actions | artifact-note, document-link |
| Existing video | video-container with a titled iframe |
| Project metrics | project-metrics containing project-metric elements with metric-value and metric-label spans |
| Project profile | dl.project-profile with alternating dt and dd elements |
| Figures | figure.project-figure containing an image, optional full-resolution link and figcaption |
| Figure comparisons | figure-grid with figure-grid-two or figure-grid-three |
| Highlighted source | pre.syntax-code containing code and token spans |
| Wrapped source | Add syntax-wrap to the pre element |
| Expandable evidence | details.supporting-detail with summary |
| Timeline | ol.project-timeline with li, time, heading text and description |
| Data tables | table.project-table inside div.table-container |
| On-page contents | project-contents containing a list of anchor links |

Use descriptive alternative text for images and preserve original aspect ratios. Link figures to original images when useful. Store technical diagrams as standalone SVG files with meaningful accessible descriptions. Use native HTML controls for expandable content. Give horizontally scrolling code blocks and table containers tabindex="0" so keyboard users can scroll them; label table containers as regions and use captions and scoped table headers.

MML and XHTML use the same syntax classes: syntax-bracket, syntax-tag, syntax-attribute, syntax-operator and syntax-value. Escape source text before adding token spans, including literal ampersands in XHTML entities. Preserve the original source characters and whitespace; visual wrapping must not change copied source. The website builder does not perform highlighting. Prepare highlighted excerpts during authoring, with no runtime JavaScript dependency.

Review the component reference at desktop and narrow viewport widths, including keyboard focus, expanded details, image scaling, long source lines, and table overflow. The reference is illustrative and does not establish project statistics.
