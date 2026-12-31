# TeleYear — handoff package

**Specification version:** 1.2

This package contains two complementary, self-contained specifications:

1. `TeleYear_Project_Spec.md` — Python/Flet application, Telethon integration, collection and analytics, platform behavior, HTML generation, and the complete JSON Schema + exact `theme.colors` contract.
2. `TeleYear_Landing_Spec.md` — standalone HTML/CSS/JS report design, responsive behavior, visual sections, and a duplicate of the same complete JSON Schema + exact `theme.colors` contract.

## Which document should be supplied to which coding assistant?

- For the Python application: supply `TeleYear_Project_Spec.md`.
- For the HTML report: supply `TeleYear_Landing_Spec.md`.
- For an agent implementing or integrating both parts: supply both documents.

The Python specification no longer requires the landing specification to understand or implement the JSON contract. The landing specification also contains the full contract, so its developer does not need the project specification to understand the data it receives.

## Integration invariants

- Output/template filename: `Year-Review.html`
- Embedded JSON marker: `__YEAR_REVIEW_DATA_JSON__`
- `schema_version`: `1.0`
- Contract: JSON Schema Draft 2020-12, copied identically into both specifications
- `theme.colors`: nine required HEX values — `background`, `surface`, `surface_raised`, `text`, `muted`, `primary`, `secondary`, `accent`, `border`

If the data contract changes, update both documents and the shared test fixture together.
