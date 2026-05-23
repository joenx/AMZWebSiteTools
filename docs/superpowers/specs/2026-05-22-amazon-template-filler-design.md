# Amazon Template Filler Design

**Date:** 2026-05-22  
**Status:** Drafted from confirmed conversation requirements  
**Scope:** Local web tool for Amazon flat-file filling, validation, and export

## Goal

Build a local web tool for Amazon template operations with three primary workflows:

1. Fill selected Amazon template attributes in a browser.
2. Export and re-import a simplified Excel information sheet for offline filling.
3. Reuse a site-level prohibited-term library both for listing validation and standalone keyword cleaning.

The tool must preserve the uploaded Amazon workbook structure and only replace cell values according to configured rules.

## Product Shape

The product is a **local web tool** running on an operator's computer.

It supports:

- Site-specific template configuration
- Reusable fill schemes for selected attributes
- Browser-based row-by-row filling
- Excel information-sheet round trip
- Length validation
- Prohibited-term validation
- Standalone keyword cleaning

It does **not** attempt to redesign Amazon's workbook structure. The uploaded workbook remains the source of truth for structure.

## Core Principles

### One row equals one link

The base filling model is always:

- one data row in the operator-facing form equals one Amazon link row
- one parent row is one link
- one child row is one link

Parent-child relationships exist in the workbook structure, but they do not change the one-row-per-link filling model.

### Preserve workbook structure

The tool must:

- preserve workbook sheets
- preserve header rows
- preserve row ordering
- preserve parent-child ordering
- preserve formatting and workbook structure as much as possible
- write into a copy of the uploaded workbook instead of overwriting the source file

### Site-first configuration

Each site is treated as having one long-term template structure.

Each site is configured once with:

- target worksheet name
- SKU column
- parent/child marker column
- parent SKU column
- title column
- color column
- size column
- length rules
- prohibited-term library

If the template changes later, the site configuration can be updated rather than supporting multiple active structures per site.

## Workbook Understanding

For the configured listing worksheet:

- workbook row 2 is the localized display header
- workbook row 3 is the system field name row
- workbook row 4 onward contains listing rows

The UI should display both row 2 and row 3 when presenting selectable columns.

Each saved mapped column stores:

- Excel column position
- row-2 display name
- row-3 field name
- assigned system role

When a newly uploaded template differs from saved mapping metadata, the tool must highlight the changed column and allow the user to resave the mapping.

## Parent and Child Semantics

The worksheet is assumed to follow the common order:

- parent row
- child rows belonging to that parent
- next parent row
- next child rows

Parent/child identity is read from the configured parent-child marker column.

Exact child ownership is read from the configured parent SKU column, whose child-row value points to the parent row's SKU value.

These relationships are used for:

- title-processing rules
- validation
- reporting and counts

They are **not** used to change the operator-facing fill model into a nested structure.

## Supported Workflows

### Workflow 1: Browser filling

1. User selects site.
2. User uploads a template workbook.
3. System loads the configured worksheet for that site.
4. User selects a saved scheme or manually chooses columns.
5. System calculates listing count from worksheet row 4 onward.
6. System opens browser filling pages with fixed link-row count.
7. User fills values by field.
8. System validates.
9. System exports a copied workbook with replaced values.

### Workflow 2: Excel information-sheet round trip

1. User selects site.
2. User uploads a template workbook.
3. User selects a saved scheme or manually chooses columns.
4. System exports a simplified information sheet.
5. User fills the sheet offline.
6. User uploads the filled sheet.
7. System validates and pauses on errors.
8. System exports a copied workbook with replaced values.

### Workflow 3: Keyword cleaner

1. User selects site.
2. User pastes keywords, one line per keyword.
3. System detects prohibited terms.
4. User can temporarily ignore specific matched terms for the current run.
5. User confirms deletion of rows containing matched terms.
6. System returns cleaned keywords and supports copy/export.

## Fill Scheme Model

A fill scheme belongs to a site and stores:

- scheme name
- selected fill columns

The user can:

- use an existing saved scheme
- manually choose columns without saving
- manually choose columns and save as a new scheme

The first version does not need permissions or sharing controls.

## Fill Rules

### Selected attributes only

The tool only shows and validates the attributes selected for the current task.

### Title rules

Title is the only processed field.

For parent rows:

- title is always replaced with the filled title value

For child rows:

- title is replaced with `title(color,size)`

Where:

- `title` comes from the operator-filled value
- `color` comes from the configured color column in the uploaded template row
- `size` comes from the configured size column in the uploaded template row

If child color or size is missing, the system must flag the row and block export.

### Non-title selected attributes

For child rows:

- selected attribute values are replaced with the filled values

For parent rows:

- replacement eligibility is determined by whether the original workbook cell already has a value
- if the original parent cell has a value, the field participates in replacement and must be filled
- if the original parent cell is empty, the field does not need to be filled for that parent row

This rule is based on the **original workbook cell value**, not on whether the user typed something in the fill form.

### Empty operator input

If a selected field is left empty in the browser or information sheet where the row is expected to participate, the system must show an error and block execution until fixed.

## Browser Filling UX

Browser filling is the default workflow.

The browser UI should not show a giant multi-column table by default. It should use **field-based tabs**.

Example tabs:

- Title
- Bullet 1
- Bullet 2
- Bullet 3
- Bullet 4
- Bullet 5
- Product Description
- ST Keywords
- Overview

Each field tab displays a fixed number of rows:

- row count equals the uploaded template link count
- users do not add, delete, or sort rows

### Browser header summary

The page should show:

- selected site
- configured worksheet name
- template link count
- optional parent count
- optional child count
- current scheme name
- validation status

### Batch input

The browser must support batch entry for a single attribute across many links:

- one field page
- multiple input rows
- each input row corresponds to one link row

This keeps the model simple:

- one column attribute
- multiple values through multiple input rows

### Parent-row disabled behavior

For non-title fields on parent rows where the original workbook cell is empty:

- show the row as disabled or not required
- show a hint such as `Original parent value is empty; this field does not participate in replacement`

### Title preview behavior

For child rows on the title tab:

- show final-length feedback based on `title(color,size)`
- show errors if final length exceeds the site rule

## Excel Information Sheet Design

The information sheet is intentionally minimal.

It contains only the selected attributes.

Sheet structure:

- row 1: workbook row-2 display header
- row 2: workbook row-3 field name
- row 3 onward: link rows

It intentionally does **not** show:

- SKU
- parent/child marker
- parent SKU
- color
- size
- other helper metadata

Excel operators fill values according to row order.

### Excel upload rules

After uploading a filled information sheet, the system must immediately perform a validation pass and show a result page before export.

If the tool detects a middle blank row:

- show a warning
- pause execution
- require the operator to fix and re-upload

If effective filled rows are fewer than template links:

- block continuation

If rows exceed template links:

- ignore trailing extra rows
- show a warning

## Validation Rules

Validation must run in both workflows.

### Length validation

Each site stores manual length rules for:

- title
- bullet points
- product description
- ST keywords

Title supports different limits for:

- parent rows
- child rows

Child title length must be calculated using the **final processed title**, not the base title.

If a field exceeds its limit:

- block export
- show which link row and field failed

### Prohibited-term validation

Validation only checks the fields selected for the current task.

It runs:

- immediately during browser entry
- again before final export

The first release does not need Japanese-specific tokenization. Assume space-separated language behavior only.

Matching rules:

- case-insensitive
- exact prohibited phrase match
- do not treat `-`, `/`, `,` as spaces
- if a punctuation variant should be blocked, it must be added explicitly to the term library

Example:

- prohibited term: `A B`
- `A B` matches
- `A BB` does not match
- `A-B` does not match
- `A/B` does not match
- `A,B` does not match

### Prohibited-term engine

The system should compile a site-level matcher from the site's prohibited terms.

Expected engine properties:

- supports tens of thousands of terms
- case-insensitive
- efficient per-cell scanning
- suitable for browser-time validation and export-time full checks

## Error and Warning Design

The product should distinguish:

- **errors**: must be fixed before continuing
- **warnings**: user-facing issues that explain paused or ignored behavior

### Browser errors

Show:

- inline cell highlighting
- field-tab error count
- summary panel of current-page issues

Examples:

- `Link 12 > Title: final title length 214 exceeds limit 200`
- `Link 7 > Bullet 3: prohibited term "harry potter" detected`
- `Link 5 > Product Description: required value is empty`

### Excel upload result page

Show a complete result list after upload.

Examples:

- `Excel information sheet: middle blank row detected. Filling paused; please fix and re-upload.`
- `Link 18 > ST Keywords: prohibited term "nike" detected`
- `Link 22 > Title: color or size is missing for child title processing`

## Site Settings Page

Each site has a dedicated settings page with four sections.

### 1. Template mapping

Fields:

- worksheet name
- SKU column
- parent/child column
- parent SKU column
- title column
- color column
- size column

Each mapped entry displays:

- Excel column
- row-2 display name
- row-3 field name
- role

If uploaded workbook metadata differs from the saved record, the system must show:

- old mapping
- new detected column metadata
- control to confirm and resave

### 2. Title processing

Display fixed processing behavior:

- parent title: direct replacement
- child title: `title(color,size)`

This does not need flexible per-site formatting in the first version.

### 3. Length rules

Editable fields:

- parent title max length
- child title max length
- bullet point max length
- product description max length
- ST keyword max length

These are manually entered per site and can be changed later.

### 4. Prohibited-term library

Each term stores:

- site
- term text

The UI should support:

- single add
- multiline paste add
- import from txt/csv/xlsx
- delete term

No category system is needed.

## Keyword Cleaner Design

The keyword cleaner is a standalone page reusing the same prohibited-term library and matcher.

### Input

- select site
- paste keywords into a large textbox
- one line equals one keyword

### Actions

- Detect
- Deduplicate before detect
- Confirm delete prohibited rows
- Deduplicate after delete
- Copy results

### Deduplication

Manual only.

Rules:

- compare full line text
- trim leading/trailing spaces
- case-insensitive
- keep first occurrence order
- do not normalize punctuation
- `A-B` and `A B` are not duplicates

### Detection results

Show two result areas:

1. matched prohibited terms
2. matched keyword rows

If one keyword row matches multiple terms:

- show the row once
- list all matched terms for that row

The user can temporarily ignore selected matched terms for the current run without modifying the site library.

On confirmation:

- delete the entire keyword row if it still contains any active matched term
- show only remaining keywords

## Data Persistence

The first version can persist locally on disk.

Suggested persisted objects:

- site settings
- fill schemes
- prohibited-term libraries
- optional recent-task metadata

The first version does not need:

- user accounts
- permissions
- cloud sync
- multi-user collaboration

## Non-Goals for MVP

- Japanese tokenization rules
- multiple concurrent template structures per site
- user/role management
- cloud deployment
- automatic Amazon rule discovery
- nested parent-group editing model

## Recommended Technical Direction

Use a local Python-backed web app with:

- server-side workbook parsing and writing
- local persistent config storage
- lightweight browser UI for field-by-field editing

Workbook export must preserve the uploaded workbook as closely as possible while writing to a copied output file.

## Open Implementation Notes

- The workbook writer must prioritize preserving `.xlsm` structure and workbook content fidelity.
- Browser and Excel workflows should share the same validation engine.
- Site-level prohibited-term matchers should be compiled once and reused during the active session.
- Export should always run a final validation pass even if browser-time validation already passed.
