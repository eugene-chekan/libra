# syntax=docker/dockerfile:1
#
# NOT USED. This is the "before" in the size and build-time table of
# docs/containers.md: the image as a first, plain Dockerfile would build it.
# One stage, the full Python base, Node copied in to build the client, and every
# build tool left in the image. The real image is backend/Dockerfile.
#
#   docker build -f docs/containers/baseline.Dockerfile -t libra:baseline .

FROM python:3.12 AS app
COPY --from=node:22 /usr/local/bin/node /usr/local/bin/node
COPY --from=node:22 /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm
WORKDIR /src
COPY . .
RUN cd web && npm ci && npm run build && cp -r dist ../backend/app/web
RUN pip install ./backend
WORKDIR /src/backend
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
