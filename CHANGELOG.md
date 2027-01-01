# Changelog

## [0.16.3] - 2027-01-01

### Fixed

- Fix `max_enum_members` handling in Mermaid diagrams so enum values honor the option and the documented default of `3`, including clean truncation at `1`; set `max_enum_members = 0` to omit them ([#72](https://github.com/tedivm/paracelsus/pull/72)) (otavioturatti)

## [0.16.2] - 2026-12-30

### Fixed

- Fix Mermaid ER diagrams breaking on double quotes, line breaks, and literal entity codes in comments and enum values, and on quoted collations in types ([#70](https://github.com/tedivm/paracelsus/pull/70)) (Barış Ceyhun, Robert Hafner)

[0.16.3]: https://github.com/tedivm/paracelsus/releases/tag/v0.16.3
[0.16.2]: https://github.com/tedivm/paracelsus/releases/tag/v0.16.2
