# The Waterworks example's checks, sourced by scripts/e2e-check.sh with its check, count and
# named_query_rows helpers. An application made with `ignite init` adds its own file here.
# shellcheck shell=bash

# QUERY_FILE: the Assets page's named query, whose SQL must return rows from the seeded database
QUERY_FILE=${QUERY_FILE:-${root}/projects/project/src/ignition/named-query/assets/list/query.sql}

assets_query_rows() { named_query_rows "${QUERY_FILE}"; }
live_readings() { count "SELECT count(*) FROM asset_reading WHERE ts > now() - interval '7 minutes';"; }
historian_tags() { count "SELECT count(*) FROM sqlth_te;"; }

check "the Assets page's named query returns rows" assets_query_rows
check "the process timer logged readings in the last 7 minutes" live_readings
check "the SQL historian has registered the UDTs' tags" historian_tags
