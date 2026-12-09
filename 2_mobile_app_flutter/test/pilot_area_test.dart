import 'package:flutter_test/flutter_test.dart';
import 'package:krishak_sathi/features/map/map_picker.dart';
import 'package:latlong2/latlong.dart';

/// Ilam and Jhapa only (25 Nov 2026): the same places as 1_backend_server/tests/test_listings.py::test_district_at.
void main() {
  test('places are found in the right district, and places outside are refused', () {
    const cases = <(double, double, String?)>[
      (26.91, 87.93, 'Ilam'), (26.8952, 88.0662, 'Ilam'), (27.01, 87.93, 'Ilam'), // Ilam bazaar, Fikkal, Mai Pokhari
      (26.64, 87.99, 'Jhapa'), (26.65, 88.16, 'Jhapa'), (26.54, 88.09, 'Jhapa'), // Birtamod, Kakarbhitta, Bhadrapur
      (27.03958, 88.17746, null), (26.887, 88.187, null), // across the border in India (inside the box)
      (27.15, 87.76, null), (26.66, 87.62, null), (27.7, 85.3, null), // Panchthar, Morang, Kathmandu
    ];
    for (final (lat, lng, district) in cases) {
      expect(districtAt(LatLng(lat, lng)), district, reason: '$lat, $lng');
    }
  });
}
