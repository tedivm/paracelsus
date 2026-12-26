# Paracelsus

Paracelsus generates Entity Relationship Diagrams by reading your SQLAlchemy models.

- [Paracelsus](#paracelsus)
  - [Features](#features)
  - [Usage](#usage)
    - [Installation](#installation)
    - [Running with uvx](#running-with-uvx)
    - [Basic CLI Usage](#basic-cli-usage)
    - [Importing Models](#importing-models)
    - [Module Globbing](#module-globbing)
    - [SQLAlchemy Core](#sqlalchemy-core)
    - [Include or Exclude tables](#include-or-exclude-tables)
    - [Specify Column Sort Order](#specify-column-sort-order)
    - [Omit Comments](#omit-comments)
    - [Type Parameter Delimiter](#type-parameter-delimiter)
    - [Generate Mermaid Diagrams](#generate-mermaid-diagrams)
    - [Inject Mermaid Diagrams](#inject-mermaid-diagrams)
    - [Generate DBML](#generate-dbml)
    - [Creating Images](#creating-images)
    - [pyproject.toml](#pyprojecttoml)
    - [Alternative config files](#alternative-config-files)
    - [Programmatic API](#programmatic-api)
  - [Sponsorship](#sponsorship)

## Features

- ERDs can be injected into documentation as [Mermaid Diagrams](https://mermaid.js.org/).
- Paracelsus can be run in CICD to check that databases are up to date.
- ERDs can be created as files in [Dot](https://graphviz.org/doc/info/lang.html), [Mermaid](https://mermaid.js.org/), or [DBML](https://dbml.dbdiagram.io/) format.
- DOT files can be used to generate SVG or PNG files, or edited in [GraphViz](https://graphviz.org/) or other editors.
- SQLAlchemy Core `MetaData` objects and distributed model packages are supported.

## Usage

### Installation

The paracelsus package should be installed in the same environment as your code, as it will be reading your SQLAlchemy base class to generate the diagrams.

```bash
pip install paracelsus
```

### Running with uvx

If you have [uv](https://docs.astral.sh/uv/) installed, you can run paracelsus without installing it:

```bash
uvx paracelsus graph example_app.models.base:Base --import-module "example_app.models:*"
```

This installs paracelsus into a temporary, isolated environment and runs it.

### Basic CLI Usage

Paracelsus is primarily a CLI application.


```bash
paracelsus --help
```

It has three commands:

- `version` outputs the version of the currently installed `paracelsus` cli.
- `graph` generates a graph and outputs it to `stdout`.
- `inject` inserts the graph into a markdown file.

### Importing Models

SQLAlchemy models have to be imported before they are put into the model registry inside of the base class. This is similar to how [Alembic](https://alembic.sqlalchemy.org/en/latest/) needs models to be imported in order to generate migrations.

The `--import-module` flag can be used to import any python module, which presumably will include one or more SQLAlchemy models inside of it.

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models.users" \
  --import-module "example_app.models.posts" \
  --import-module "example_app.models.comments"
```

The `:*` modifier can be used to specify that a wild card import should be used. Make sure to wrap the module name in quotes when using this to prevent shell expansion.

```bash
paracelsus graph example_app.models.base:Base --import-module "example_app.models:*"
```

This is equivalent to running this style of python import:

```python
from example_app.models import *
```

### Module Globbing

The `--import-module` option also accepts shell-style glob patterns, making it possible to import models spread across multiple packages without listing every module. Patterns are resolved against the current directory and any `--python-dir` paths.

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "src.domains.*.models:*"
```

Supported wildcards include `*`, `?`, `[abc]`/`[a-z]`, and recursive `**` segments:

```bash
# Recursively import every models module under src/domains
paracelsus graph example_app.models.base:Base \
  --import-module "src.domains.**.models:*"
```

### SQLAlchemy Core

Paracelsus also works with SQLAlchemy Core, where tables are defined against a `MetaData` object instead of a declarative base. Point the target at the `MetaData` object directly and Paracelsus will use it as-is.

```python
# example_app/tables.py
import sqlalchemy as sa

metadata = sa.MetaData()

users = sa.Table(
    "users",
    metadata,
    sa.Column("id", sa.Uuid, primary_key=True),
    sa.Column("display_name", sa.String(100)),
)
```

Then point Paracelsus at the `MetaData` object:

```bash
paracelsus graph example_app.tables:metadata
```

Importing the module that defines the `MetaData` is enough to register its tables, so `--import-module` is only needed for tables defined elsewhere. The `base` setting in `pyproject.toml` accepts a `MetaData` target in the same way.

### Include or Exclude tables

After importing the models, it is possible to select a subset of those models by using the `--exclude-tables` and `--include-tables` options.
These are mutually exclusive options, the user can only provide inclusions or exclusions:

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models.*" \
  --exclude-tables "comments"
```

This is equivalent to:

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models.*" \
  --include-tables "users"
  --include-tables "posts"
```

You can also use regular expressions in the `include-tables` and `exclude-tables` options.

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models.*" \
  --exclude-tables "^com.*"
```

### Specify Column Sort Order

By default Paracelsus will sort the columns in all models such as primary keys are first, foreign keys are next and all other
columns are sorted alphabetically by name.

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models.users" \
```

produces the same results as:

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models.users" \
  --column-sort key-based
```

Pass the --column-sort option to change this behavior. To preserve the order of fields present in the models use "preserve-order":

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models.users" \
  --column-sort preserve-order
```

### Omit Comments

By default, SQLAlchemy column comments are included in the generated mermaid diagrams. You can omit these comments using the `--omit-comments` flag, which [might improve](https://github.com/tedivm/paracelsus/issues/32) legibility.

### Type Parameter Delimiter

Some SQLAlchemy column types include parameters with commas, such as `NUMERIC(10, 2)` or `DECIMAL(8, 3)`, or contain spaces, such as `DOUBLE PRECISION`. Since Mermaid's ER diagram parser uses commas, spaces, and attribute keys (PK, FK, UK) as structural separators, these characters can break diagram rendering.

Paracelsus automatically handles this by replacing commas in type parameters and whitespace with a delimiter. By default, it uses a hyphen (`-`), converting `NUMERIC(10, 2)` to `NUMERIC(10-2)` and `DOUBLE PRECISION` to `DOUBLE-PRECISION`.

You can customize this delimiter using the `--type-parameter-delimiter` option:

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models.users" \
  --type-parameter-delimiter "_"
```

This would convert `NUMERIC(10, 2)` to `NUMERIC(10_2)`.

**Note:** The delimiter cannot contain commas or spaces, as these characters would cause the same parsing issues in Mermaid diagrams.

### Generate Mermaid Diagrams


> paracelsus graph example_app.models.base:Base --import-module "example_app.models:*"

```text
erDiagram
 users {
  CHAR(32) id PK
  DATETIME created
  VARCHAR(100) display_name "nullable"
 }

 posts {
  CHAR(32) id PK
  CHAR(32) author FK
  TEXT content "nullable"
  DATETIME created
  BOOLEAN live "nullable"
 }

 comments {
  CHAR(32) id PK
  CHAR(32) author FK
  CHAR(32) post FK "nullable"
  TEXT content "nullable"
  DATETIME created
  BOOLEAN live "nullable"
 }

 users ||--o{ posts : author
 posts |o--o{ comments : post
 users ||--o{ comments : author
```

When run through a Mermaid viewer, such as the ones installed in the markdown viewers of many version control systems, this will turn into a graphic.

```mermaid
erDiagram
 users {
  CHAR(32) id PK
  DATETIME created
  VARCHAR(100) display_name "nullable"
 }

 posts {
  CHAR(32) id PK
  CHAR(32) author FK
  TEXT content "nullable"
  DATETIME created
  BOOLEAN live "nullable"
 }

 comments {
  CHAR(32) id PK
  CHAR(32) author FK
  CHAR(32) post FK "nullable"
  TEXT content "nullable"
  DATETIME created
  BOOLEAN live "nullable"
 }

 users ||--o{ posts : author
 posts |o--o{ comments : post
 users ||--o{ comments : author
```

### Inject Mermaid Diagrams

Mermaid Diagrams and Markdown work extremely well together, and it's common to place diagrams inside of project documentation. Paracelsus can be used to inject diagrams directly into markdown configuration. It does so by looking for specific tags and placing a code block inside of them, replacing any existing content between the tags.



```markdown
## Schema
<!-- BEGIN_SQLALCHEMY_DOCS -->

<!-- END_SQLALCHEMY_DOCS -->
```

> paracelsus inject db/README.md example_app.models.base:Base --import-module "example_app.models:*"


The `--check` flag can be used to see if the command would make any changes. If the file is already up to date then it will return a status code of `0`, otherwise it will return `1` if changes are needed. This is useful in CI/CD or precommit hook to enforce that documentation is always current.

> paracelsus inject db/README.md example_app.models.base:Base --import-module "example_app.models:*" --check

### Generate DBML

Pass `--format dbml` to produce [DBML](https://dbml.dbdiagram.io/docs/) for tools such as dbdiagram.io and dbdocs.io:

```bash
paracelsus graph example_app.models.base:Base \
  --import-module "example_app.models:*" \
  --format dbml
```

This outputs `Table` definitions with primary key, nullability, uniqueness, and note settings, `Enum` definitions for SQLAlchemy enum columns, and `Ref:` relationships:

```dbml
Table users {
  id CHAR(32) [pk]
  created DATETIME [not null]
  display_name VARCHAR(100)
}

Table posts {
  id CHAR(32) [pk]
  author CHAR(32) [not null]
  content TEXT
  created DATETIME [not null]
  live BOOLEAN [note: 'True if post is published']
}

Ref: posts.author > users.id
```

`--format dbml` also works with `inject` to embed DBML in a markdown code fence.

### Creating Images

GraphViz has a command line tool named [dot](https://graphviz.org/doc/info/command.html) that can be used to turn `dot` graphs into images.

To create an SVG file:

> paracelsus graph example_app.models.base:Base --import-module "example_app.models:*" --format dot | dot -Tsvg > output.svg

To create a PNG file:

> paracelsus graph example_app.models.base:Base --import-module "example_app.models:*" --format dot | dot -Tpng > output.png

![Alt text](./docs/example.png "a title")


### pyproject.toml

Some of the settings for your project can be saved directly in the `pyproject.toml` file of your project.

```toml
[tool.paracelsus]
base = "example.base:Base"
imports = [
  "example.models"
]
```

This also allows users to set excludes, includes, column sorting, and type parameter delimiter.

```toml
[tool.paracelsus]
base = "example.base:Base"
imports = [
  "example.models"
]
exclude_tables = [
  "comments"
]
column_sort = "preserve-order"
omit_comments = false
max_enum_members = 10
type_parameter_delimiter = "-"  # Default is hyphen, cannot contain commas or spaces
```

### Alternative config files

It is possible to use an alternative configuration file for both `graph` and `inject` by passing the `--config` flag to the CLI.

```bash
paracelsus graph --config path/to/alternative_pyproject.toml
```

This file does not need to be named `pyproject.toml`, as long as it is a valid TOML file and contains a `[tool.paracelsus]` section.

### Programmatic API

For use from Python code without Typer, import the functions from `paracelsus.api`:

```python
from pathlib import Path

from paracelsus.api import graph, inject

diagram = graph(
    "example_app.models.base:Base",
    import_module=["example_app.models:*"],
)

changed = inject(
    Path("docs/database.md"),
    "example_app.models.base:Base",
    import_module=["example_app.models:*"],
)
```

`graph()` returns the generated diagram string. `inject()` writes the updated markdown file and returns `True` when the content changed; pass `check=True` to perform a dry run without writing. Both functions default to the current directory's `pyproject.toml` when present and accept the same options as the CLI.

## Sponsorship

This project is developed by [Robert Hafner](https://blog.tedivm.com) If you find this project useful please consider sponsoring me using Github!

<center>

[![Github Sponsorship](https://raw.githubusercontent.com/mechPenSketch/mechPenSketch/master/img/github_sponsor_btn.svg)](https://github.com/sponsors/tedivm)

</center>
