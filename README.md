# docker-scope

`docker-scope` is a FastAPI service that renders Docker topology diagrams from collected scope data.

It exposes endpoints for:
- network diagrams (`/networks/png`, `/networks/svg`, `/networks/puml`)
- component diagrams (`/components/png`, `/components/svg`, `/components/puml`)
- health checks (`/alive`)

The API docs are available at `/docs`.

## Example Output

The service can render network and component topology diagrams like these:

### Components Diagram

![Components diagram](docs/images/components.png)

### Networks Diagram

![Networks diagram](docs/images/networks.png)

## Version

- Current version: `0.1.0`

## Author

- Name: dc1rp (Philip Ridder)
- Email: phil@dc1rp.de
- Project URL: https://github.com/dc1rp/docker-scope

## Requirements

- Docker
- Docker Compose

## Run with Docker Compose

```bash
docker compose up -d --build
```

To use the version from [VERSION](VERSION) for Compose image tags and build args:

```bash
docker compose --env-file VERSION up -d --build
```

Optional (if exposing a port):

```bash
curl http://localhost/alive -i
```

## Build Pipeline

The repository includes a GitHub Actions workflow at [.github/workflows/build.yml](.github/workflows/build.yml).

It automatically collects Docker build arguments from:
- [VERSION](VERSION) for `VERSION`
- GitHub commit SHA for `VCS_REF`
- the workflow timestamp for `BUILD_DATE`
- the repository URL for `SOURCE_URL`

The workflow then builds the Docker image with those arguments and verifies the resulting image labels.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file.

## Citation

If you use this project in research or published work, please cite it.

Preferred citation metadata is available in [CITATION.cff](CITATION.cff).

Example BibTeX:

```bibtex
@software{ridder_docker_scope_2026,
  author       = {Ridder, Philip},
  title        = {docker-scope},
  year         = {2026},
  version      = {0.1.0},
  url          = {https://github.com/dc1rp/docker-scope},
  license      = {MIT}
}
```