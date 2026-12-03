# Justin M. Davis | Professional Portfolio

Professional portfolio of a computer science graduate and independent software developer, covering academic work, software projects, embedded development, and achievements.

Live website: https://tuxinator2009.github.io/

## Architecture

The website uses static HTML and shared CSS. Editable documents in `_source/` are independently renderable HTML; a Python builder replaces only the marked navigation region and inserts a generated-file ownership comment. Navigation is derived from the source hierarchy and page metadata rather than a separate configuration manifest. Generated HTML is committed for static hosting.

- `_source/`: editable pages and navigation templates
- `style.css`: shared styling and design tokens
- `build.py`: deterministic navigation generation and consistency checking
- `check_links.py`: read-only local HTML reference validation
- `_tests/`: isolated automated regression tests
- `academic/`, `artifacts/`, `documents/`: academic pages and supporting material

See [source authoring instructions](_source/README.md) for conventions and commands.

## Development and verification

Python 3.11 or later is required for the development utilities. No third-party Python packages are required. The deployed website does not require Python.

From the repository root:

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

Open http://127.0.0.1:8765/ for generated pages or http://127.0.0.1:8765/_source/index.html for source previews.

After editing source documents:

```sh
python3 build.py
python3 build.py --check
python3 check_links.py
python3 -m unittest discover -s _tests -v
git status --short
```

Review the generated output in a browser and inspect the Git diff before committing source and generated changes. Use feature branches for development; integrate into the production branch only after review and verification.

## AI-Assisted Software Engineering

This portfolio and its supporting build infrastructure were developed using an AI-assisted software engineering workflow.

Generative AI was utilized as a collaborative development tool for architectural discussion, implementation, documentation, and automated test development. Project requirements, architectural decisions, design constraints, and acceptance criteria were established under my direction through iterative evaluation and refinement.

Development is isolated from the live website through Git feature branches, with generated implementations subject to review, local execution, regression testing, and verification before production integration.

This approach demonstrates the practical application of generative AI within a controlled software engineering environment, emphasizing correctness, maintainability, transparency, and human accountability rather than relying on generated output without evaluation.

## Academic origins

The website originated as the CS 499 Computer Science Capstone ePortfolio at Southern New Hampshire University. The academic narrative and supporting artifacts have been retained in the Academic Portfolio category; the original submission is preserved in repository history.
