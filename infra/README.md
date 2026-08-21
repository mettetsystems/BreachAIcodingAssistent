# Infrastructure

OCI images and compose for the Phase 1 api/web slice. Prefer rootless Podman. Images are not `--privileged`. Volume labels use `:Z` for SELinux.

- `containers/Containerfile.api`
- `containers/Containerfile.web`
- `compose/compose.yaml`
- `profiles/*.yaml` — runtime mapping data, not domain logic

`breach test` does not build these images.
