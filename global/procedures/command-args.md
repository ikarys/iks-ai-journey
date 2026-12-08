# Command arguments

Every command parses its raw arguments the same way.

## Parsing

- `$ARGUMENTS` holds `key=value` pairs.
- A value containing spaces is quoted.
- Bare text with no `key=` fills the first required text field.
- A slug is lowercase kebab-case; it names the branch and files.

## Fields

- The `fields` frontmatter lists each field, its type, whether required, and its default.
- Optional fields carry a default; apply it silently.

## Asking

- Ask only for missing required fields, in a single question round.
- Use the structured question tool when the client has one.
- Never ask about optional fields.
- When every required field is given, ask nothing and start.
- An invalid value, such as a bad slug or a disallowed enum entry, re-asks for that field only.
