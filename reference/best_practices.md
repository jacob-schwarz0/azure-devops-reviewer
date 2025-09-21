# Logic App Best-Practice Principles

This document outlines **actionable** rules for designing, implementing, and reviewing Logic Apps.
Rules are classified as:
- **MUST** – strict requirement
- **MUST NOT** – strict prohibition
- **SHOULD** – recommended best practice
- **SHOULD NOT** – recommended to avoid

---

## 1. General Rules

**BP-1.1** – Action names **SHOULD** be concise (ideally 45 characters or less) while remaining descriptive. Action descriptions should be used to explain complex logic.
**BP-1.2** – Action names **MUST** be descriptive and meaningful.
**BP-1.3** – Action names **MUST NOT** contain `"copy"` (indicates an un-renamed duplicate).
**BP-1.4** – Underscores in action names are **ALLOWED**; they are replaced with spaces in the Logic Apps Designer UI.
**BP-1.5** – Sensitive data **MUST** be referenced from secure storage (environment variables, Key Vault, or similar), never hardcoded.

---

## 2. Maintain Designer Readability

**BP-2.1** – All actions **MUST** be renamed from default names.
**BP-2.2** – Condition names **MUST** reflect their purpose (e.g., `"Is API Enabled?"`).
**BP-2.3** – **SHOULD** prefer Compose actions over variables for simple transformations.
**BP-2.4** – **SHOULD** group related actions in Scopes.
**BP-2.5** – **SHOULD** include Try/Catch scopes for error handling.
**BP-2.6** – **SHOULD NOT** chain multiple inline expressions; break into multiple Compose actions.

---

## 3. Optimise Logic Apps

**BP-3.1** – Variables **MUST NOT** be set within ForEach loops to avoid race conditions due to concurrent execution.
**BP-3.2** – **SHOULD** use built-in connectors instead of custom connectors where possible for better performance and reliability.

---

## 4. Exception Handling

**BP-4.1** – Error handling **MUST** use Scopes.
**BP-4.2** – A Catch scope with error reporting **MUST** be included.
**BP-4.3** – Custom error codes and messages **MUST** be consistent and follow an organizational standard.
**BP-4.4** – Error codes **SHOULD** follow a hierarchical pattern such as:
- `<Component>_<ErrorType>_<SpecificReason>`
- Examples: `DataProcessor_ValidationFailed_MissingField`, `APICall_ConnectionFailed_Timeout`, `Transform_ProcessingFailed_InvalidFormat`

---

## 5. Configuration Management

**BP-5.1** – Parameter files **MUST** be used for shared configuration data and reusable values.
**BP-5.2** – Environment-specific values **MUST** be stored in secure configuration stores (App Settings, Key Vault, or equivalent).
**BP-5.3** – Environment-specific values **MUST NOT** be stored in parameter files that may be shared across environments.
**BP-5.4** – Secrets **MUST NOT** be hardcoded in workflow definitions.

---

## 6. Naming Conventions

### Secret Names
**BP-6.1** – Secret names **SHOULD** follow a consistent pattern that includes source, target, and secret type using clear delimiters.
**BP-6.2** – Use lowercase with consistent delimiter (hyphens recommended) unless organizational standards require different casing.

### Azure Resource Names
**BP-6.3** – Follow organizational naming conventions that typically include resource type, business context, environment, and region.
**SUGGESTED** format: `<resourceType>-<businessUnit>-<application>-<environment>-<region>-<instance>`
Examples:
- `logic-finance-invoicing-dev-eastus-01`
- `func-hr-timetracking-prod-westeu-02`

---

## 7. Tracing & Observability

**BP-7.1** – Correlation IDs **MUST** be used for tracking requests across system boundaries.
**BP-7.2** – Key business metadata **SHOULD** be logged using tracked properties or equivalent.
**BP-7.3** – Inputs and outputs of actions processing sensitive data **MUST** be secured in logs.

---

## 8. Additional Recommendations

**BP-8.1** – **SHOULD** orchestrate Azure Functions with Logic Apps for consistent observability.
**BP-8.2** – **SHOULD** validate workflows against rules during code reviews.
**BP-8.3** – **SHOULD** add test cases for edge scenarios & error handling.
**BP-8.4** – **SHOULD** remove unused or redundant actions.

---

## 9. Static Review Checklist

When reviewing, confirm:
- All **MUST** and **MUST NOT** rules are followed.
- **SHOULD** and **SHOULD NOT** rules are considered for improvement.

---