---
name: sentry-scraps-migration
description: Only for the getsentry/sentry repo. Convert legacy UI to Scraps in the files a change touches. Use during any frontend migration or refactor there, or when asked to convert something to Scraps there. Use alongside more specific skills such as `migrate-frontend-forms`.
---

# Sentry Scraps migration

The migration the user asked for is the main job. This skill adds one thing: each file it **touches** leaves on Scraps.

## 1. Set the scope

Touched files are the `.tsx` files in the branch diff against its base. Files outside that list stay as they are; mention any that look worth a follow-up.

## 2. Convert

Go through each touched file and convert what has an equivalent:

| Legacy | Scraps | How |
| --- | --- | --- |
| `styled()` used for layout, spacing, borders | `Flex`, `Stack`, `Grid`, `Container` | repo skill `design-system` |
| `styled()` used for type, raw headings | `Text`, `Heading` | repo skill `design-system` |
| `JsonForm`, `FormModel`, legacy fields | the Scraps form system | repo skill `migrate-frontend-forms` |
| Other legacy components | the matching `@sentry/scraps/*` export | look in `static/packages/scraps` |

Read the component's source for its real props before using it. Rendering and behaviour stay the same; if a conversion would change either, leave it and report it.

Done when every `styled()` call and legacy component in every touched file is either converted or listed with the reason it stayed.

## 3. House rules

- **Scraps gaps are solved in the feature's own directory**, for example `field.Base` around a primitive. If Scraps itself needs to change, propose a separate PR and ask first.
- **Leave out `containerType="inline-size"`.** `OrganizationLayout` already makes page content a query container, so responsive props work without it. Add it only when a component must respond to a space narrower than the page, or renders outside that layout (modals, drawers, isolated specs) with no query container above it.
- **Submit buttons stay enabled.** Validation on submit shows the error and focuses the field.
- **Lint errors are fixed by restructuring the code**, with no suppression comments.
- **Specs query what the user sees**: `getByRole` with a name first, then label or text. Don't add a `data-test-id` for a test. When a touched file has one, search for its uses; if only tests use it, switch them to a better query and remove it.
- **Don't call `useScrapsForm` in specs.** Render the real component that creates the form, and test its sections through that.

## 4. Verify

Run typecheck, lint and the affected specs as the repo's `AGENTS.md` describes. Done when all three pass and the user has the list of what was converted and what stayed.
