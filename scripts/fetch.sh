#!/bin/sh
# Downloads 2026 NYC 311 street and water reports by month (public data, no account needed).
# Three downloads at a time. Usage: sh scripts/fetch.sh
cd "$(dirname "$0")/.." && mkdir -p data-raw
one() {
  a="2026-$1-01T00:00:00"; b="$2"; f="data-raw/$1.csv"
  [ -s "$f" ] && exit 0
  curl -sS -m 170 --retry 2 -G "https://data.cityofnewyork.us/resource/erm2-nwe9.csv" -o "$f.part" --data-urlencode "\$query=SELECT unique_key, created_date, closed_date, agency, complaint_type, descriptor, incident_address, street_name, intersection_street_1, intersection_street_2, borough, latitude, longitude, resolution_description WHERE created_date >= '$a' AND created_date < '$b' AND latitude IS NOT NULL AND ((agency = 'DOT' AND complaint_type = 'Street Condition') OR (agency = 'DEP' AND complaint_type IN ('Water System', 'Water Maintenance', 'Sewer', 'Sewer Maintenance'))) ORDER BY created_date, unique_key LIMIT 60000" && mv "$f.part" "$f" && echo "$1 $(wc -l < "$f")"
}
[ "$1" = one ] && { one "$2" "$3"; exit; }
for m in 01 02 03 04 05 06 07 08 09 10 11; do n=$(printf %02d $((${m#0} + 1))); echo "$m 2026-$n-01T00:00:00"; done | xargs -P 3 -n 2 sh "$0" one
