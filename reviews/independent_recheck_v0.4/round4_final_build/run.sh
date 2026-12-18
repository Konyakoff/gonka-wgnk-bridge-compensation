#!/bin/sh
# run one script of the re-check in a container without network; the package is mounted read-only
exec docker run --rm --network none -e PYTHONDONTWRITEBYTECODE=1 -e WORKDIR=/repo \
  -v <package-dir>:/repo:ro \
  -v <recheck-dir>:/out \
  -v <work-root>:/vz:ro \
  <python-image> python "/out/$1"
