# Goal-first deployment preparation

No hosting, Docker build or clean Linux installation has been performed.
From the root, build with `docker build -f deploy/v2/Dockerfile -t compass-v2 .`,
then run with `docker run --rm -p 7860:7860 compass-v2`. Inspect dependency/CPU
wheel compatibility during that first build. These are proposed commands.

The image needs network access to obtain the pinned pretrained encoder at build
time. Inference uses local files. The server runs as a non-root user, limits
request bodies, permits one inference at a time and disables review tools on the
public bind address. It has no authentication or durable hosted user accounts;
profiles remain browser-local and feedback storage is ephemeral without a
volume. Use HTTPS and a deliberate same-origin proxy before exposing a service.
There is no active rebuild trained model until review, training, one-time final
evaluation and explicit promotion have actually happened.

The source PDFs are user-supplied academic snapshots; review redistribution
rights before any public image or repository. Do not copy handouts, credentials,
runtime feedback or private reviewer data into a public deployment.
