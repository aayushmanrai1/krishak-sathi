import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../api/api_client.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/ui.dart';
import 'pilot_area.g.dart';

/// Full-screen place picker used by My farm, My shop, a new harvest and the "near me" searches:
/// search a place name, "My location" (GPS), zoom buttons, tap to drop the pin, then "Use this place".
/// Status: Proposed, Implemented 25 Nov 2026 (asked for by the student: "the map is not responsive, add current location").
///
/// Location on a phone: the installed app asks for permission. In a phone *browser* the location works only on a
/// secure (https) link or on localhost; phone_test.sh gives the phones an https link for this (25 Nov 2026).
/// Only Ilam and Jhapa (the pilot area): the map cannot be moved far away, and a pin outside is refused.
/// Satellite photos (Esri Clarity, and Esri World Imagery when zoomed in closest, with place names on top) or the
/// OpenStreetMap street map. On phones the photos are drawn at the screen's real sharpness (26 Nov 2026).

const ilamCentre = LatLng(26.91, 87.93);
const osmTiles = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
const osmAgent = 'np.krishaksathi.krishak_sathi';

/// Satellite photos from Esri, free to use with the credit shown on the map. "Clarity" is sharper and covers all of
/// Ilam and Jhapa down to zoom 17 (checked 26 Nov 2026); World Imagery adds zoom 18, the closest photos there are.
/// For a real launch use your own key (ArcGIS Location Platform, free tier) with --dart-define=KRISHAK_SATELLITE_TILES=...
const _customSatellite = String.fromEnvironment('KRISHAK_SATELLITE_TILES');
const _clarityTiles =
    'https://clarity.maptiles.arcgis.com/arcgis/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const _worldTiles = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const _namesOnTop =
    'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}';

/// Ilam and Jhapa: same box and outlines as 1_backend_server/app/listing_rules.py (district_at). The box is a quick first
/// check; the district outlines (OpenStreetMap) decide, because the box also takes in strips of India and of the
/// neighbouring districts.
final pilotBounds = LatLngBounds(const LatLng(26.33, 87.57), const LatLng(27.14, 88.22));
final pilotPolygons = {
  for (final e in pilotOutlines.entries) e.key: [for (final p in e.value) LatLng(p[0], p[1])],
};

/// Outlines are simplified to about 200 m, so a pin this close outside the line still counts (river banks).
const _edgeKm = 0.5;

bool _inside(LatLng p, List<LatLng> ring) {
  var inside = false;
  for (var i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    final a = ring[i], b = ring[j];
    if ((a.latitude > p.latitude) != (b.latitude > p.latitude) &&
        p.longitude <
            (b.longitude - a.longitude) * (p.latitude - a.latitude) / (b.latitude - a.latitude) + a.longitude) {
      inside = !inside;
    }
  }
  return inside;
}

double _kmToLine(LatLng p, List<LatLng> ring) {
  final kx = 111.32 * math.cos(p.latitude * math.pi / 180), ky = 110.57;
  var best = double.infinity;
  for (var i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    final ax = (ring[j].longitude - p.longitude) * kx, ay = (ring[j].latitude - p.latitude) * ky;
    final bx = (ring[i].longitude - p.longitude) * kx, by = (ring[i].latitude - p.latitude) * ky;
    final dx = bx - ax, dy = by - ay;
    final len = dx * dx + dy * dy;
    final t = len == 0 ? 0.0 : (-(ax * dx + ay * dy) / len).clamp(0.0, 1.0);
    best = math.min(best, math.sqrt(math.pow(ax + t * dx, 2) + math.pow(ay + t * dy, 2)));
  }
  return best;
}

/// 'Ilam', 'Jhapa', or null when the place is outside both districts.
String? districtAt(LatLng p) {
  if (!pilotBounds.contains(p)) return null;
  for (final e in pilotPolygons.entries) {
    if (_inside(p, e.value)) return e.key;
  }
  for (final e in pilotPolygons.entries) {
    if (_kmToLine(p, e.value) <= _edgeKm) return e.key;
  }
  return null;
}

bool inPilotArea(LatLng p) => districtAt(p) != null;

/// The two district borders drawn on every map, so people see where the app works.
Widget pilotOutlineLayer() => PolylineLayer(
  polylines: [
    for (final ring in pilotPolygons.values)
      Polyline(points: [...ring, ring.first], color: const Color(0xFFFFC107), strokeWidth: 2.5),
  ],
);

/// The whole of one district, or of both (for "show Ilam / Jhapa" and the first view of a map).
LatLngBounds districtBounds(String? district) => LatLngBounds.fromPoints(
  district != null && pilotPolygons.containsKey(district)
      ? pilotPolygons[district]!
      : [for (final ring in pilotPolygons.values) ...ring],
);

/// Where each district's name is written on the map (inside the district, checked against the outlines).
const _labelPoints = {'Ilam': LatLng(26.99, 87.83), 'Jhapa': LatLng(26.55, 87.85)}; // away from the bazaars
LatLng districtLabelPoint(String district) => _labelPoints[district] ?? ilamCentre;

/// "ILAM" and "JHAPA" written across each district when the map is zoomed out, so Jhapa is easy to find.
class DistrictLabels extends StatelessWidget {
  const DistrictLabels({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    if (MapCamera.of(context).zoom > 11.5) return const SizedBox.shrink();
    return MarkerLayer(
      markers: [
        for (final d in pilotPolygons.keys)
          Marker(
            point: districtLabelPoint(d),
            width: 140,
            height: 34,
            child: IgnorePointer(
              child: Center(
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                  decoration: BoxDecoration(color: const Color(0xAA000000), borderRadius: BorderRadius.circular(8)),
                  child: Text(
                    s.t('dist_${d.toLowerCase()}').toUpperCase(),
                    style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w800, letterSpacing: 1.5),
                  ),
                ),
              ),
            ),
          ),
      ],
    );
  }
}

/// "Ilam" and "Jhapa" buttons: one tap shows the whole district.
class DistrictJumpBar extends StatelessWidget {
  const DistrictJumpBar({super.key, required this.onJump});

  final void Function(String district) onJump;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Wrap(
      spacing: 6,
      children: [
        for (final d in pilotPolygons.keys)
          ActionChip(
            avatar: const Icon(Icons.crop_free_rounded, size: 18, color: KsColors.ink),
            label: Text(s.t('dist_${d.toLowerCase()}')),
            labelStyle: const TextStyle(color: KsColors.ink, fontWeight: FontWeight.w700),
            backgroundColor: Colors.white,
            elevation: 2,
            onPressed: () => onJump(d),
          ),
      ],
    );
  }
}

/// Keeps the middle of the map inside Ilam and Jhapa (with a small margin), so it cannot be moved to other districts.
final pilotCamera = CameraConstraint.containCenter(
  bounds: LatLngBounds(const LatLng(26.25, 87.50), const LatLng(27.23, 88.30)),
);
const pilotMinZoom = 9.0;

/// The base map: satellite photos with place names on top, or the street map.
List<Widget> baseLayers(BuildContext context, bool satellite) {
  if (!satellite) return [TileLayer(urlTemplate: osmTiles, userAgentPackageName: osmAgent)];
  // On a phone screen (2-3 screen dots per point) photos are fetched one zoom level deeper and drawn at half size,
  // so they look sharp instead of stretched. The map library then also lowers a layer's maxZoom by 1 by itself.
  final sharp = RetinaMode.isHighDensity(context);
  const fast = TileDisplay.instantaneous();
  if (_customSatellite.isNotEmpty) {
    return [
      TileLayer(
        urlTemplate: _customSatellite,
        userAgentPackageName: osmAgent,
        maxNativeZoom: 18,
        retinaMode: sharp,
        tileDisplay: fast,
      ),
      TileLayer(urlTemplate: _namesOnTop, userAgentPackageName: osmAgent, maxNativeZoom: 18),
    ];
  }
  return [
    // Clarity until it runs out of detail, then World Imagery for the closest zoom (only one photo layer loads at a time).
    TileLayer(
      urlTemplate: _clarityTiles,
      userAgentPackageName: osmAgent,
      maxNativeZoom: 17,
      maxZoom: 17.5,
      retinaMode: sharp,
      tileDisplay: fast,
    ),
    TileLayer(
      urlTemplate: _worldTiles,
      userAgentPackageName: osmAgent,
      maxNativeZoom: 18,
      minZoom: sharp ? 16.5 : 17.5,
      retinaMode: sharp,
      tileDisplay: fast,
    ),
    TileLayer(urlTemplate: _namesOnTop, userAgentPackageName: osmAgent, maxNativeZoom: 18),
  ];
}

/// Who made the map, as the map's terms ask.
String mapCredit(AppState s) => s.t(s.mapSatellite ? 'map_credit_satellite' : 'map_points_note');

/// Round button that switches between satellite and street map (remembered on this device).
class MapStyleButton extends StatelessWidget {
  const MapStyleButton({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final sat = s.mapSatellite;
    return MapRoundButton(
      icon: sat ? Icons.map_rounded : Icons.satellite_alt_rounded,
      tooltip: s.t(sat ? 'pk_streets' : 'pk_satellite'),
      onPressed: () => s.setMapSatellite(!sat),
    );
  }
}

/// A problem finding the device's location; [key] is a text id (pk_loc_*).
class LocateProblem implements Exception {
  const LocateProblem(this.key, [this.detail]) : shown = false;

  /// The same problem after the help box was shown and closed, so no second message is needed.
  const LocateProblem.shown(this.key, this.detail) : shown = true;

  final String key;
  final bool shown;

  /// What the phone or browser itself said (shown small under the message, to help find the cause).
  final String? detail;

  /// The message for people, plus the phone's own reason when there is one.
  String text(AppState s) => detail == null || detail!.isEmpty ? s.t(key) : '${s.t(key)}\n(${detail!})';
}

/// True when this browser page may ask for the location (https or localhost). Always true in the installed app.
bool get locationAllowedHere {
  if (!kIsWeb) return true;
  final base = Uri.base;
  return base.scheme == 'https' || base.host == 'localhost' || base.host == '127.0.0.1';
}

/// On the plain Wi-Fi test link (http://(Mac):5050) the same app is also at https://(Mac):5443 (phone_test.sh), where
/// phone browsers allow "My location". Null when the page is already allowed.
Uri? get secureLink => locationAllowedHere ? null : Uri(scheme: 'https', host: Uri.base.host, port: 5443, path: '/');

Future<void> openSecureLink() async {
  final link = secureLink;
  if (link != null) await launchUrl(link, webOnlyWindowName: '_self');
}

/// Shows why the location could not be found, with "Open the secure link" when that is the fix.
void showLocateProblem(BuildContext context, LocateProblem problem) {
  if (problem.shown) return; // the help box already said it
  final s = context.read<AppState>();
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(
      SnackBar(
        content: Text(problem.text(s)),
        behavior: SnackBarBehavior.floating,
        duration: const Duration(seconds: 8),
        action: problem.key == 'pk_loc_https' && secureLink != null
            ? SnackBarAction(label: s.t('pk_open_secure'), onPressed: openSecureLink)
            : null,
      ),
    );
}

/// Problems the person can fix (location off, not allowed, not found, plain-http link). For these "My location"
/// shows a box with a button that goes straight to the fix, and "Try again". Status: Implemented (3 Dec 2026).
const _fixableLocateProblems = {
  'pk_loc_off',
  'pk_loc_denied',
  'pk_loc_denied_web',
  'pk_loc_blocked',
  'pk_loc_failed',
  'pk_loc_https',
};

/// Open the phone's Location settings / this app's settings (installed app only). Tests replace these.
Future<bool> Function() openLocationSettings = Geolocator.openLocationSettings;
Future<bool> Function() openAppSettings = Geolocator.openAppSettings;

/// "My location" on every screen. It asks for the location straight away, so the phone or browser shows its own
/// "Allow location?" question. When location is off or not allowed, a box says so with a button to turn it on
/// (or to allow it) and "Try again". Throws [LocateProblem] when the place still cannot be found.
/// [onBox] is told when the box opens (true) and closes (false), so the screen can stop its "Finding..." spinner.
Future<({LatLng point, double accuracy})> locateWithHelp(
  BuildContext context, {
  void Function(bool open)? onBox,
}) async {
  while (true) {
    try {
      return await locateInPilotArea();
    } on LocateProblem catch (e) {
      if (!_fixableLocateProblems.contains(e.key) || !context.mounted) rethrow;
      onBox?.call(true);
      final again = await showLocationHelp(context, e);
      if (context.mounted) onBox?.call(false);
      if (!again) throw LocateProblem.shown(e.key, e.detail);
    }
  }
}

/// The box for a location problem. Returns true when the person wants to try again.
Future<bool> showLocationHelp(BuildContext context, LocateProblem problem) async {
  final s = context.read<AppState>();
  final key = problem.key;
  final app = !kIsWeb; // the installed app can open the phone's settings; a browser page cannot
  final https = key == 'pk_loc_https';
  final again = await showDialog<bool>(
    context: context,
    builder: (ctx) {
      void close(bool tryAgain) => Navigator.of(ctx).pop(tryAgain);
      final settingsButton = app && key == 'pk_loc_off'
          ? FilledButton.icon(
              icon: const Icon(Icons.location_on_rounded),
              label: Text(s.t('loc_turn_on')),
              onPressed: () => openLocationSettings(),
            )
          : app && key == 'pk_loc_blocked'
          ? FilledButton.icon(
              icon: const Icon(Icons.settings_rounded),
              label: Text(s.t('loc_open_settings')),
              onPressed: () => openAppSettings(),
            )
          : null;
      return AlertDialog(
        icon: Icon(https ? Icons.lock_outline_rounded : Icons.location_off_rounded, color: KsColors.gold, size: 36),
        title: Text(s.t(https ? 'loc_https_title' : 'loc_help_title')),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(problem.text(s), style: const TextStyle(height: 1.4)),
              if (settingsButton != null) ...[
                const SizedBox(height: 10),
                Text(s.t('loc_after_settings'), style: const TextStyle(color: KsColors.muted, height: 1.4)),
              ],
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => close(false), child: Text(s.t('loc_not_now'))),
          if (https && secureLink != null)
            FilledButton(
              onPressed: () {
                close(false);
                openSecureLink();
              },
              child: Text(s.t('pk_open_secure')),
            )
          else if (settingsButton != null) ...[
            OutlinedButton(onPressed: () => close(true), child: Text(s.t('retry'))),
            settingsButton,
          ] else if (app && key == 'pk_loc_denied')
            // Asking again shows the phone's own "Allow location?" question.
            FilledButton.icon(
              icon: const Icon(Icons.my_location_rounded),
              label: Text(s.t('loc_allow')),
              onPressed: () => close(true),
            )
          else if (!https)
            FilledButton(onPressed: () => close(true), child: Text(s.t('retry'))),
        ],
      );
    },
  );
  return again ?? false;
}

/// Finds the device's location. Tests replace this.
Future<({LatLng point, double accuracy})> Function() locateDevice = _locateWithGeolocator;

/// Set once by the app so a failed "My location" can be reported to the server log (no location is sent).
void Function(String key, String? detail)? reportLocateProblem;

/// The device's location, refused when it is outside Ilam and Jhapa.
Future<({LatLng point, double accuracy})> locateInPilotArea() async {
  final ({LatLng point, double accuracy}) found;
  try {
    found = await locateDevice();
  } on LocateProblem catch (e) {
    reportLocateProblem?.call(e.key, e.detail);
    rethrow;
  }
  if (!inPilotArea(found.point)) throw const LocateProblem('pk_outside_me');
  return found;
}

Future<({LatLng point, double accuracy})> _locateWithGeolocator() async {
  if (!locationAllowedHere) throw const LocateProblem('pk_loc_https');
  try {
    // In a browser, asking for the position is what shows the browser's own permission question, so the
    // separate permission check (not supported by every phone browser) is only used in the installed app.
    if (!kIsWeb) {
      if (!await Geolocator.isLocationServiceEnabled()) throw const LocateProblem('pk_loc_off');
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) permission = await Geolocator.requestPermission();
      if (permission == LocationPermission.deniedForever) throw const LocateProblem('pk_loc_blocked');
      if (permission == LocationPermission.denied) throw const LocateProblem('pk_loc_denied');
    }
    // 1. The quick position from Wi-Fi and mobile towers (works indoors; a position up to 10 minutes old is fine).
    // 2. If that fails, precise GPS (needs open sky, can take half a minute).
    // "Position unavailable" or a timeout on the first try is common on phones, so both are always tried.
    final tries = <LocationSettings>[
      kIsWeb
          ? WebSettings(
              accuracy: LocationAccuracy.low,
              timeLimit: const Duration(seconds: 20),
              maximumAge: const Duration(minutes: 10),
            )
          : const LocationSettings(accuracy: LocationAccuracy.low, timeLimit: Duration(seconds: 20)),
      kIsWeb
          ? WebSettings(accuracy: LocationAccuracy.high, timeLimit: const Duration(seconds: 30))
          : const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 30)),
    ];
    Position? p;
    Object? lastError;
    for (final settings in tries) {
      try {
        p = await Geolocator.getCurrentPosition(locationSettings: settings);
        break;
      } on PermissionDeniedException {
        rethrow;
      } catch (e) {
        lastError = e;
      }
    }
    if (p == null) throw LocateProblem('pk_loc_failed', _reason(lastError));
    return (point: LatLng(p.latitude, p.longitude), accuracy: p.accuracy);
  } on LocateProblem {
    rethrow;
  } on PermissionDeniedException {
    throw LocateProblem(kIsWeb ? 'pk_loc_denied_web' : 'pk_loc_denied');
  } on LocationServiceDisabledException {
    throw const LocateProblem('pk_loc_off');
  } catch (e) {
    throw LocateProblem('pk_loc_failed', _reason(e));
  }
}

/// The browser's or phone's own words for what went wrong, short.
String? _reason(Object? e) {
  if (e == null) return null;
  final text = e is TimeoutException
      ? 'timeout'
      : e is PositionUpdateException
      ? 'position unavailable: ${e.message}'
      : e.toString();
  return text.length > 120 ? text.substring(0, 120) : text;
}

/// Opens the picker full screen. Returns the chosen place, or null when closed.
/// It covers the whole screen (also the bottom menu). With no place yet it starts on [district], or on both districts.
Future<LatLng?> pickPlace(BuildContext context, {LatLng? start, String? title, String? district}) {
  return Navigator.of(context, rootNavigator: true).push<LatLng>(
    MaterialPageRoute(
      fullscreenDialog: true,
      builder: (_) => MapPickerScreen(start: start, title: title, district: district),
    ),
  );
}

class MapPickerScreen extends StatefulWidget {
  const MapPickerScreen({super.key, this.start, this.title, this.district});

  final LatLng? start;
  final String? title;
  final String? district;

  @override
  State<MapPickerScreen> createState() => _MapPickerScreenState();
}

class _MapPickerScreenState extends State<MapPickerScreen> {
  final _map = MapController();
  final _search = TextEditingController();
  LatLng? _pin;
  double? _accuracy;
  String? _message;
  String? _problem; // the last location problem (pk_loc_*), to offer the secure link
  bool _locating = false;
  bool _searching = false;
  List<Map<String, dynamic>> _results = const [];

  @override
  void initState() {
    super.initState();
    _pin = widget.start;
  }

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  void _zoom(double by) {
    final camera = _map.camera;
    _map.move(camera.center, (camera.zoom + by).clamp(pilotMinZoom, 18).toDouble());
  }

  Future<void> _locate() async {
    final s = context.read<AppState>();
    setState(() {
      _locating = true;
      _message = s.t('pk_locating');
    });
    try {
      final found = await locateWithHelp(context, onBox: (open) => setState(() => _locating = !open));
      if (!mounted) return;
      setState(() {
        _problem = null;
        _pin = found.point;
        _accuracy = found.accuracy;
        _message = s.t('pk_loc_found', {'m': found.accuracy.round()});
      });
      _map.move(found.point, 16);
    } on LocateProblem catch (e) {
      if (mounted) {
        setState(() {
          _message = e.text(s);
          _problem = e.key;
        });
      }
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  Future<void> _find() async {
    final s = context.read<AppState>();
    final q = _search.text.trim();
    if (q.length < 2) return;
    FocusScope.of(context).unfocus();
    setState(() => _searching = true);
    try {
      final out = await s.api.getMap('/api/places/search', query: {'q': q});
      final items = (out['items'] as List).cast<Map<String, dynamic>>();
      if (!mounted) return;
      setState(() {
        _results = items;
        _message = items.isEmpty ? s.t('pk_search_none') : null;
      });
    } on ApiException {
      if (mounted) setState(() => _message = s.t('pk_search_off'));
    } finally {
      if (mounted) setState(() => _searching = false);
    }
  }

  void _jump(String district) {
    setState(() => _results = const []);
    _map.fitCamera(
      CameraFit.bounds(bounds: districtBounds(district), padding: const EdgeInsets.fromLTRB(24, 140, 24, 200)),
    );
  }

  void _choose(Map<String, dynamic> place) {
    final point = LatLng((place['latitude'] as num).toDouble(), (place['longitude'] as num).toDouble());
    setState(() {
      _results = const [];
      _pin = point;
      _accuracy = null;
      _message = null;
    });
    _map.move(point, 15);
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final pin = _pin;
    return Scaffold(
      appBar: AppBar(title: Text(widget.title ?? s.t('pk_title'))),
      body: Stack(
        children: [
          Positioned.fill(
            child: FlutterMap(
              mapController: _map,
              options: MapOptions(
                initialCenter: widget.start != null && inPilotArea(widget.start!) ? widget.start! : ilamCentre,
                initialZoom: 15,
                // No place yet: show the chosen district, or both districts.
                initialCameraFit: widget.start != null && inPilotArea(widget.start!)
                    ? null
                    : CameraFit.bounds(
                        bounds: districtBounds(widget.district),
                        padding: const EdgeInsets.fromLTRB(24, 140, 24, 200),
                      ),
                minZoom: pilotMinZoom,
                maxZoom: 18,
                cameraConstraint: pilotCamera,
                interactionOptions: const InteractionOptions(flags: InteractiveFlag.all & ~InteractiveFlag.rotate),
                onTap: (_, point) => setState(() {
                  _results = const [];
                  if (!inPilotArea(point)) {
                    _message = s.t('pk_outside');
                    return;
                  }
                  _pin = point;
                  _accuracy = null;
                  _message = null;
                }),
              ),
              children: [
                ...baseLayers(context, s.mapSatellite),
                pilotOutlineLayer(),
                const DistrictLabels(),
                if (pin != null && _accuracy != null)
                  CircleLayer(
                    circles: [
                      CircleMarker(
                        point: pin,
                        radius: _accuracy!,
                        useRadiusInMeter: true,
                        color: KsColors.blue.withValues(alpha: 0.15),
                        borderColor: KsColors.blue,
                        borderStrokeWidth: 1.5,
                      ),
                    ],
                  ),
                if (pin != null)
                  MarkerLayer(
                    markers: [
                      Marker(
                        point: pin,
                        width: 48,
                        height: 48,
                        alignment: Alignment.topCenter,
                        child: const Icon(
                          Icons.location_on,
                          color: KsColors.red,
                          size: 48,
                          shadows: [Shadow(color: Color(0x55000000), blurRadius: 6, offset: Offset(0, 2))],
                        ),
                      ),
                    ],
                  ),
              ],
            ),
          ),
          // search box and results, at the top
          Positioned(
            top: 12,
            left: 12,
            right: 12,
            child: Center(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 560),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Material(
                      elevation: 3,
                      borderRadius: BorderRadius.circular(14),
                      child: TextField(
                        controller: _search,
                        textInputAction: TextInputAction.search,
                        onSubmitted: (_) => _find(),
                        decoration: InputDecoration(
                          hintText: s.t('pk_search'),
                          prefixIcon: const Icon(Icons.search_rounded),
                          suffixIcon: _searching
                              ? const Padding(
                                  padding: EdgeInsets.all(12),
                                  child: SizedBox(
                                    width: 20,
                                    height: 20,
                                    child: CircularProgressIndicator(strokeWidth: 2),
                                  ),
                                )
                              : IconButton(icon: const Icon(Icons.arrow_forward_rounded), onPressed: _find),
                          filled: true,
                          fillColor: Colors.white,
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(14),
                            borderSide: BorderSide.none,
                          ),
                        ),
                      ),
                    ),
                    if (_results.isEmpty)
                      Padding(
                        padding: const EdgeInsets.only(top: 8),
                        child: DistrictJumpBar(onJump: _jump),
                      ),
                    if (_results.isNotEmpty)
                      Card(
                        margin: const EdgeInsets.only(top: 6),
                        child: ConstrainedBox(
                          constraints: BoxConstraints(maxHeight: MediaQuery.sizeOf(context).height * 0.4),
                          child: ListView(
                            shrinkWrap: true,
                            padding: EdgeInsets.zero,
                            children: [
                              for (final r in _results)
                                ListTile(
                                  leading: const Icon(Icons.place_outlined),
                                  title: Text('${r['name']}', maxLines: 2, overflow: TextOverflow.ellipsis),
                                  onTap: () => _choose(r),
                                ),
                            ],
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
          // buttons and the "use this place" card, at the bottom
          Positioned(
            left: 0,
            right: 0,
            bottom: 0,
            child: SafeArea(
              top: false,
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    const MapStyleButton(),
                    const SizedBox(height: 8),
                    MapRoundButton(icon: Icons.add_rounded, tooltip: s.t('pk_zoom_in'), onPressed: () => _zoom(1)),
                    const SizedBox(height: 8),
                    MapRoundButton(icon: Icons.remove_rounded, tooltip: s.t('pk_zoom_out'), onPressed: () => _zoom(-1)),
                    const SizedBox(height: 12),
                    Center(
                      child: ConstrainedBox(
                        constraints: const BoxConstraints(maxWidth: 560),
                        child: Material(
                          elevation: 4,
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(18),
                          child: Padding(
                            padding: const EdgeInsets.fromLTRB(16, 14, 16, 10),
                            child: Column(
                              mainAxisSize: MainAxisSize.min,
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                Text(
                                  pin == null
                                      ? s.t('pk_no_pin')
                                      : s.t('pk_chosen', {
                                          'lat': pin.latitude.toStringAsFixed(5),
                                          'lon': pin.longitude.toStringAsFixed(5),
                                        }),
                                  style: const TextStyle(fontWeight: FontWeight.w700, color: KsColors.ink),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  _message ?? s.t('pk_tap_help'),
                                  style: const TextStyle(color: KsColors.muted, height: 1.35, fontSize: 13),
                                ),
                                if (_problem == 'pk_loc_https' && secureLink != null)
                                  Align(
                                    alignment: Alignment.centerLeft,
                                    child: TextButton.icon(
                                      icon: const Icon(Icons.lock_rounded, size: 18),
                                      label: Text(s.t('pk_open_secure')),
                                      onPressed: openSecureLink,
                                    ),
                                  ),
                                const SizedBox(height: 10),
                                Row(
                                  children: [
                                    Expanded(
                                      child: OutlinedButton.icon(
                                        icon: _locating
                                            ? const SizedBox(
                                                width: 16,
                                                height: 16,
                                                child: CircularProgressIndicator(strokeWidth: 2),
                                              )
                                            : const Icon(Icons.my_location_rounded, size: 18),
                                        label: Text(s.t('pk_my_location')),
                                        onPressed: _locating ? null : _locate,
                                      ),
                                    ),
                                    const SizedBox(width: 10),
                                    Expanded(
                                      child: FilledButton.icon(
                                        icon: const Icon(Icons.check_rounded, size: 18),
                                        label: Text(s.t('pk_use')),
                                        onPressed: pin == null ? null : () => Navigator.of(context).pop(pin),
                                      ),
                                    ),
                                  ],
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  mapCredit(s),
                                  textAlign: TextAlign.end,
                                  style: const TextStyle(color: KsColors.muted, fontSize: 11),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// White round map button (zoom, my location). A null [icon] shows a small spinner.
class MapRoundButton extends StatelessWidget {
  const MapRoundButton({super.key, required this.icon, required this.tooltip, required this.onPressed});

  final IconData? icon;
  final String tooltip;
  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: tooltip,
      child: Material(
        color: Colors.white,
        shape: const CircleBorder(),
        elevation: 3,
        child: InkWell(
          customBorder: const CircleBorder(),
          onTap: onPressed,
          child: SizedBox(
            width: 46,
            height: 46,
            child: Center(
              child: icon == null
                  ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                  : Icon(icon, color: KsColors.ink, semanticLabel: tooltip),
            ),
          ),
        ),
      ),
    );
  }
}

/// A place box for forms: shows the chosen numbers with "Choose on the map" and "My location" buttons.
/// Keeps [lat] and [lon] (the form's text boxes) up to date, and still lets a person type the numbers.
class PlaceField extends StatefulWidget {
  const PlaceField({super.key, required this.lat, required this.lon, this.title, this.onChanged});

  final TextEditingController lat;
  final TextEditingController lon;
  final String? title;
  final VoidCallback? onChanged;

  @override
  State<PlaceField> createState() => _PlaceFieldState();
}

class _PlaceFieldState extends State<PlaceField> {
  bool _typing = false;
  bool _locating = false;

  void _typed() => setState(() {});

  @override
  void initState() {
    super.initState();
    widget.lat.addListener(_typed);
    widget.lon.addListener(_typed);
  }

  @override
  void dispose() {
    widget.lat.removeListener(_typed);
    widget.lon.removeListener(_typed);
    super.dispose();
  }

  LatLng? get _point {
    final lat = double.tryParse(widget.lat.text.trim());
    final lon = double.tryParse(widget.lon.text.trim());
    return lat == null || lon == null ? null : LatLng(lat, lon);
  }

  void _set(LatLng p) {
    widget.lat.text = p.latitude.toStringAsFixed(6);
    widget.lon.text = p.longitude.toStringAsFixed(6);
    widget.onChanged?.call();
  }

  Future<void> _pick() async {
    final p = await pickPlace(context, start: _point, title: widget.title);
    if (p != null) _set(p);
  }

  Future<void> _locate() async {
    final s = context.read<AppState>();
    setState(() => _locating = true);
    try {
      final found = await locateWithHelp(context, onBox: (open) => setState(() => _locating = !open));
      _set(found.point);
      if (mounted) showDone(context, s.t('pk_loc_found', {'m': found.accuracy.round()}));
    } on LocateProblem catch (e) {
      if (mounted) showLocateProblem(context, e);
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final p = _point;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        KsInfoPill(
          Icons.place_rounded,
          p == null ? s.t('pk_not_set') : '${p.latitude.toStringAsFixed(5)}, ${p.longitude.toStringAsFixed(5)}',
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            FilledButton.icon(
              icon: const Icon(Icons.map_rounded, size: 18),
              label: Text(s.t('pk_pick')),
              onPressed: _pick,
            ),
            OutlinedButton.icon(
              icon: _locating
                  ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.my_location_rounded, size: 18),
              label: Text(s.t('pk_my_location')),
              onPressed: _locating ? null : _locate,
            ),
            TextButton(onPressed: () => setState(() => _typing = !_typing), child: Text(s.t('pk_type'))),
          ],
        ),
        if (_typing) ...[
          const SizedBox(height: 8),
          KsPair(
            KsNumberField(controller: widget.lat, label: s.t('f_latitude')),
            KsNumberField(controller: widget.lon, label: s.t('f_longitude')),
          ),
        ],
      ],
    );
  }
}
