---
description: Registers a user-supplied .typ, .tex, or .docx template inside workspace/custom_templates/ and updates ACTIVE-TEMPLATE.
argument-hint: "<template-path> [doc-type]"
---

# /add-template — Register Custom Presentation Template

## Steps
1. **Inspect User Template:**
   - Verify the provided file has extension `.typ`, `.tex`, or `.docx`.
   - Never modify built-in `templates/` files; copy/register the user's file inside `workspace/custom_templates/`.
   - Confirm how it expects data (`json(sys.inputs.at("data_file", default: "data.json"))` for `.typ`, `{{FULL_NAME}}`/`{{BODY}}` or `data.json` for `.tex`, Jinja2 tags for `.docx`). Explain any placeholder adjustments needed without touching built-in templates.
2. **Update `workspace/custom_templates/ACTIVE-TEMPLATE`:**
   - Maintain a clean YAML mapping in `workspace/custom_templates/ACTIVE-TEMPLATE`:
     ```yaml
     cv: my_custom_cv.typ
     # essay: my_custom_essay.typ
     # lor: my_custom_lor.docx
     ```
   - Ensure referenced filenames are strictly relative to `workspace/custom_templates/` (no `../` traversal).
3. **Dry-Run Verification:**
   - If an active program exists, test resolution and compilation via:
     ```bash
     uv run python tools/export_docs.py --program <program-slug> --doc <doc-type>
     ```
   - Confirm `is_custom_template: true` and passing `verify_pdf` + `verify_layout` audits.
