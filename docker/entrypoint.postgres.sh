#!/bin/sh
set -eu
python -m scripts.wait_for_postgres
python -m scripts.build_index_postgres
exec "$@"
