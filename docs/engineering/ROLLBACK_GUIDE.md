# Rollback

For a release regression, disable `ENABLE_EXPERIMENTAL_ROUTING` and `QUALITY_ENABLED` first, then restore the last validated application commit and matching configuration. Keep the database volume and connection. Versioned migrations add schema objects without deleting existing records. An older application may leave the extra revocation table unused and can change session behavior, so rotate the signing key if older code must serve traffic.

Take a logical PostgreSQL backup before migrations. Verify recovery into a separate disposable database before replacing a production connection. Never restore over a live database without an approved incident procedure. The previous research revision was `75a76ca9415b493b5498eac0bad3468d6ce3710c`. It is not a hosted Render rollback point because no release was deployed there.

Rollback a model by disabling scoring, restoring the prior read-only artifact and pin, validating its scope, and then explicitly enabling it again.
