# Pilot area outlines: Ilam and Jhapa

**Status: Proposed (25 Nov 2026).** Krishak Sathi works only in Ilam and Jhapa (the student's decision).

`ilam_jhapa_districts.geojson`: the two district borders from OpenStreetMap (relation 4589476 Ilam, 7522458 Jhapa),
fetched through Nominatim on 25 Nov 2026 and simplified to about 200 m. Data © OpenStreetMap contributors, ODbL 1.0.

Used by:
- the backend (`app/listing_rules.py`, `district_at`): a farm, shop, harvest or input-shop location outside the two
  districts is refused; a pin up to 0.5 km outside the line still counts (the line is simplified);
- the Flutter app (`lib/features/map/pilot_area.g.dart`, made by `cd 2_mobile_app_flutter && python3 tool/export_pilot_area.py`):
  checks pins and draws the yellow border on every map.

If the file is changed, run the export script again so the backend and the app use the same border.
