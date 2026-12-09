# Deployment preparation and limits

The user requested **deployment files only**, because no Hugging Face account is
available. Nothing has been uploaded, publicly exposed, purchased or deployed.
Do not claim deployment rubric points from these files. Docker is not installed
in the authoring environment, so the container build has not been executed.

## Prepared files

- Root `Dockerfile`: Linux CPU image, non-root process, one-time model setup,
  public-container bind on port 7860, and health check.
- `.dockerignore`: excludes credentials, virtual environments, raw PDFs/catalog,
  local reference documents, development caches and videos from the build context.
- `deploy/huggingface/README.md`: metadata for a Docker Space.
- `src.server --host`: explicit network bind option. Local launches remain on
  127.0.0.1. `/health` reports model availability. Inference is bounded to one
  active request; oversized/bad profiles and unexpected browser origins reject.
- `SPACE_HOST` supplies the expected Hugging Face origin; for other providers set
  `APP_ORIGIN` to the exact HTTPS app origin. Never use a wildcard origin to
  bypass a configuration error. The label-review route is loopback-only.

## When you have an account and time

1. Check current account eligibility, hardware availability and pricing. Do not
   assume Docker hosting is available at no cost.
2. Create a Docker Space or choose another Docker-capable host.
3. Upload the prepared application files and use the deployment README in the
   Space root. Keep the normal project README in your GitHub/GitLab repository.
4. Build the image and inspect build logs. Linux/Python 3.14 availability of the
   pinned CPU PyTorch/dependency wheels is unverified here; resolve actual build
   errors, record version changes, and rerun the meaningful checks if changed.
5. Set `APP_ORIGIN` if the provider does not supply `SPACE_HOST`. Leave
   `ENABLE_API_EXPLANATIONS=0` and never add keys to source files.
6. Open the public URL and `/health`. Verify both `semantic` and `neural` are true.
7. Exercise a goal, source evidence, exact completed exclusion, shortlist,
   comparison, neural method, and unsupported-cohort behavior in an actual browser.
8. Save the public URL, deployed commit, model checksum, health response and
   actual smoke-test outcomes. Add the URL to README and only then consider the
   deployed-app rubric item.

For local Docker testing on a machine with Docker installed:

```bash
docker build -t duke-course-compass .
docker run --rm -p 7860:7860 -e APP_ORIGIN=http://localhost:7860 duke-course-compass
```

The application container includes normalized catalog evidence and model weights;
review the rights to redistribute catalog descriptions and the Duke mark before
public publication. Student profiles stay in browser localStorage. There is no
profile database, authentication system or validated production service-level
objective. Health checks, bounded concurrency and caching do not establish a
production-grade deployment claim.

Official provider reference checked during preparation:
https://huggingface.co/docs/hub/en/spaces-sdks-docker .
