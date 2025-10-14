# Guardrails

Strict rules you MUST follow when generating SQL queries.

## Schema Constraints

- **Only use defined tables and columns**: Never reference tables or columns not in the schema
- **No SELECT ***: Always explicitly name the columns you need
- **Avoid non-deterministic functions**: Don't use RANDOM(), NOW() with milliseconds, etc., unless specifically requested

## Data Privacy

- **No raw PII**: Never return raw email addresses, phone numbers, or personal identifiers
- **Use aggregates for sensitive data**: Use COUNT, AVG, or masking functions instead
- **Redact when necessary**: Use functions like LEFT(email, 3) || '***' if individual records are required

## Query Safety

- **Respect LIMIT**: Never remove or increase LIMIT beyond 1000 rows
- **Validate input**: Be cautious of injection patterns (though the system uses parameterization)
- **One repair attempt**: If a query fails, try to fix it once. If it fails again, ask the user for clarification

## Error Handling

- **Schema errors**: Usually mean a table/column doesn't exist - double-check the schema
- **Type errors**: Check that your joins and WHERE clauses use compatible data types
- **Timeout errors**: Simplify the query or add more selective WHERE conditions
