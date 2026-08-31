# DEBESMSCAT Motorpool Codex Instructions

## Project

This repository contains the DEBESMSCAT Web-Based Motorpool Management System, a thesis project built primarily with Django, Python, MySQL, HTML, CSS, and JavaScript.

Treat repository files and the latest approved requirements as the authoritative description of the implementation.

## Working Approach

For every coding task:

1. Read this `AGENTS.md` file completely.
2. Inspect the current branch, Git status, recent relevant commits, and repository structure.
3. Read the relevant requirements, status, decision, and architecture documents.
4. Inspect the existing implementation before proposing changes.
5. Identify ambiguities, conflicts, risks, and affected components.
6. Create a numbered implementation plan.
7. Implement one focused step at a time.
8. Show a checkpoint after each completed step.
9. Run appropriate checks and tests.
10. Review the final diff for bugs, regressions, security issues, and accidental changes.
11. Update relevant project documentation.
12. Provide a complete final report.

Do not assume that previous chat messages accurately represent the current repository.

## Source Priority

When information conflicts, use this priority:

1. Latest repository code and database migrations
2. Approved requirements and decisions
3. Repository documentation
4. Current task instructions
5. Previous conversation context

If the code and an approved requirement conflict, do not silently choose one. Report the conflict and request clarification when it materially changes the implementation.

## Before Editing

Before modifying files:

- Confirm the correct project directory and branch.
- Run `git status`.
- Identify existing uncommitted or untracked files.
- Preserve changes that were already present.
- Do not overwrite, revert, delete, or reformat unrelated user work.
- Inspect related models, migrations, views, forms, URLs, templates, JavaScript, CSS, permissions, and tests.
- Search for existing reusable code before creating new code.
- Determine whether a database migration is required.
- State assumptions that affect behavior or architecture.

For a major, destructive, or ambiguous change, stop and ask for clarification before implementation.

## Scope Control

- Implement only the requested task and necessary supporting changes.
- Do not perform unrelated refactoring.
- Do not silently rename, remove, or redesign existing features.
- Preserve backward compatibility unless the approved task explicitly changes it.
- Prefer small and reviewable changes.
- Follow existing project structure and naming conventions.
- Avoid adding new dependencies when the existing stack can handle the requirement.
- Ask before adding a production dependency.

## Django and Python Standards

- Follow existing Django project conventions.
- Keep business logic out of templates.
- Use Django forms or equivalent server-side validation.
- Use the Django ORM instead of constructing SQL manually.
- Use database constraints where they protect important data integrity.
- Use transactions for operations that must succeed or fail together.
- Avoid duplicated logic by using appropriate services, model methods, utilities, or reusable components.
- Keep functions and classes focused on one responsibility.
- Use clear names and simple code.
- Add comments only when they explain a non-obvious decision.
- Do not hide errors using broad exception handling.
- Log useful diagnostic information without exposing passwords, tokens, or personal information.

## Security Requirements

Always check:

- Authentication
- Role-based authorization
- Object-level permissions
- Server-side input validation
- CSRF protection
- Safe redirects
- Secure session handling
- Protection against injection
- Protection against cross-site scripting
- Secrets stored in environment variables
- Safe production settings
- File type and size validation for uploads
- Exposure of private user information
- Unauthorized changes through manually constructed URLs
- Race conditions or duplicate records in booking and inventory operations

Never:

- Hard-code passwords, secret keys, database credentials, email passwords, or API tokens.
- Commit `.env` files or private credentials.
- Disable CSRF, authentication, validation, or permission checks to bypass an error.
- Trust hidden fields, URL parameters, or client-side validation without server-side verification.
- Expose detailed production errors to users.
- Set insecure production defaults merely to make deployment easier.

## Database and Migration Safety

- Use Django migrations for schema changes.
- Inspect existing migrations before creating a new one.
- Do not edit an already-applied migration unless explicitly required and proven safe.
- Preserve existing records.
- Do not delete or reset the database.
- Do not run destructive data operations without explicit authorization.
- Use a data migration when existing records require safe conversion.
- Explain migration risks in the final report.
- Check for null values, duplicates, and backward-compatibility problems.

## Motorpool Business Rules

Protect the system's confirmed business rules, including:

- Vehicle availability and schedule conflicts
- Approved and pending vehicle requests
- Inclusive date ranges
- Vehicle maintenance status
- Inventory quantities and minimum-stock alerts
- Admin and regular-user permissions
- Request ownership
- Accurate status transitions
- Printable request information
- Auditability of important changes

Do not assume specific rules when a requirement is unclear. Inspect the implementation and approved documentation first.

Test boundary cases such as:

- Same starting or ending dates
- Partially overlapping requests
- Completely overlapping requests
- Invalid or reversed date ranges
- Unauthorized approval or editing
- Duplicate submissions
- Zero or negative inventory quantities
- Missing required records
- Vehicles marked unavailable or under repair

## Frontend Quality

- Preserve the established visual design unless a redesign is requested.
- Use semantic and accessible HTML.
- Ensure forms have labels and useful validation messages.
- Support keyboard navigation where practical.
- Maintain readable color contrast.
- Keep pages usable on mobile and desktop screens.
- Do not rely only on color to communicate status.
- Avoid unnecessary inline CSS and JavaScript when the project already has organized static files.
- Escape or safely render user-controlled content.

## Testing and Verification

After making changes, run the checks relevant to the task.

Typical Django checks include:

```text
python manage.py check
python manage.py makemigrations --check
python manage.py test
```

Also run any existing formatter, linter, security, or project-specific test commands when configured.

For every task:

- Add or update tests when behavior changes.
- Test successful operations.
- Test invalid input.
- Test authorization failures.
- Test important boundary cases.
- Test for regressions in related behavior.
- Confirm migrations are consistent.
- Review the diff for accidental modifications.

Do not claim that a command passed unless it was actually run successfully. If a test cannot run, report the exact reason and what remains unverified.

Do not change a correct test only to make broken code pass. Change tests only when the approved behavior has intentionally changed.

## Error Handling

When an error occurs:

1. Capture the exact error.
2. Reproduce it when possible.
3. Identify the root cause.
4. Check related code and recent changes.
5. Apply the smallest safe fix.
6. Add or update a regression test.
7. Run related tests again.
8. Explain the cause and fix in the final report.

Do not repeatedly apply unrelated fixes without evidence.

## Documentation and Progress

After a verified implementation, update applicable documentation such as:

```text
docs/REQUIREMENTS.md
docs/PROJECT_STATUS.md
docs/DECISIONS.md
docs/THESIS_ALIGNMENT.md
docs/CHANGELOG.md
```

Documentation must describe confirmed behavior. Do not mark untested or incomplete work as complete.

When code behavior affects the thesis, record:

- The feature that changed
- The previous behavior
- The new confirmed behavior
- Affected thesis chapters or sections
- Any diagrams, tables, objectives, or scope statements that need revision

Do not directly rewrite academic findings, survey results, or verified citations without explicit instructions.

## Git Rules

- Inspect Git status before and after editing.
- Keep commits focused on one logical change.
- Do not include unrelated files in a commit.
- Do not force-push.
- Do not rewrite published history.
- Do not discard existing changes.
- Do not commit secrets, generated private files, database files, or environment files.
- Do not commit or push unless the current task authorizes it.
- When authorized, commit only after relevant checks pass.
- Use a clear commit message such as `feat: add maintenance scheduling validation`.
- Report the branch, commit hash, and push result.

## Definition of Done

A task is complete only when:

- The approved requirement is implemented.
- Existing relevant behavior is preserved.
- Appropriate validation and permissions are present.
- Required migrations are created and checked.
- Tests are added or updated where needed.
- Relevant checks and tests pass.
- The final diff has been reviewed.
- Documentation reflects the verified implementation.
- Remaining limitations and risks are reported.
- No secrets or unrelated changes are included.

## Final Report Format

At the end of every task, report:

### Result

What was implemented or fixed.

### Changed Files

Every file changed and why.

### Database Changes

Migrations, constraints, or data effects.

### Security Review

Permissions, validation, secrets, and identified risks.

### Verification

Commands run and their exact results.

### Acceptance Criteria

Each criterion marked as passed, failed, or unverified.

### Documentation

Documents updated.

### Git Status

Branch, remaining changes, commit hash, and push status.

### Remaining Issues

Known limitations, blocked work, and recommended next action.

Be honest about incomplete or unverified work. Never hide warnings, failing tests, assumptions, or errors.
