# Render deployment

The checked-in Blueprint defines distinct demo web and database names. It pins the authorized research branch and disables automatic deployment. The Docker web service uses the default standalone target, Render's injected `PORT` and `/ready`. The database connection is linked through its internal URL. The build takes no secret-valued build arguments. [Docker](https://render.com/docs/docker) · [Web services](https://render.com/docs/web-services) · [Blueprint](https://render.com/docs/blueprint-spec) · [Health checks](https://render.com/docs/health-checks) · [PostgreSQL](https://render.com/docs/postgresql)

1. In the authorized Render workspace, validate with `render blueprints validate render.yaml`. The official JSON Schema already passed locally. The CLI can check actual account choices and resource name conflicts.
2. Create a new Blueprint linked to the research branch. Review the distinct names, region and plan before applying. Keep automatic deployment off.
3. Enter a valid Gemini key in Render's secret prompt. Review account quota and data handling. Keep the generated JWT secret and linked database URL private.
4. Trigger a manual deployment of the verified research commit. Record the revision and public HTTPS URL from Render after it succeeds.
5. Verify both health endpoints, registration and login, an English–Hindi translation, private history across service restart, and Research Lab. Check logs and process memory under bounded requests before increasing traffic.

The Free web plan advertises 512 MB of RAM, can spin down, and has an ephemeral filesystem. The Free PostgreSQL database expires after 30 days. Use the Free profile only for a short-lived portfolio demo. The measured Marian process exceeded 1 GiB, so leave it outside this profile. For production, test the Gemini-only image under representative load before selecting compute. Budgeting a 2 GiB profile is a starting point for a separately authorized capacity trial. A paid persistent database with backups is required for production operation. [Free limits](https://render.com/docs/free) · [Pricing](https://render.com/pricing)

No Render credentials or hosted deployment were available in this session. There is no verified deployment URL.
