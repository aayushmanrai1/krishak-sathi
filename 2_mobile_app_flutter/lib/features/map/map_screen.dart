import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../i18n/numbers.dart';
import '../../navigation/screens.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../inputs/input_screens.dart';
import '../listings/listing_widgets.dart';
import '../shop/shop_screens.dart';
import 'map_picker.dart';

/// One map per role (backend: GET /api/map).
///   Farmer: my farm, my harvests, buyer shops nearby (about 1 km, no phone), input shops (phone, request inputs).
///   Buyer:  my shop and harvests for sale nearby (rounded to about 1 km unless the farmer shared the exact place).
///   Admin:  everything near a point.
/// Tap a pin for details, "Directions in Google Maps", call or order. Phones get the list in a pull-up sheet,
/// wide screens beside the map.
/// Status: Proposed, Implemented 25 Nov 2026 (the student asked for shops on a map for buyers and farmers).

const radiusChoices = [10, 30, 60, 100];

/// Pin colours, one per kind of point.
const _kindColour = {
  'me': KsColors.blue,
  'farm': KsColors.blue,
  'shop': KsColors.blue, // the buyer's other shops (4 Dec 2026)
  'my_listing': KsColors.green,
  'listing': KsColors.green,
  'buyer': Color(0xFFC77A1A),
  'input': Color(0xFF8A5CC2),
};
const _kindIcon = {
  'me': Icons.home_rounded,
  'farm': Icons.agriculture_rounded,
  'shop': Icons.storefront_rounded,
  'my_listing': Icons.eco_rounded,
  'listing': Icons.eco_rounded,
  'buyer': Icons.storefront_rounded,
  'input': Icons.science_rounded,
};

class MapPoint {
  const MapPoint(this.kind, this.point, this.title, this.sub, this.data);
  final String kind; // me, farm, shop, my_listing, listing, buyer, input
  final LatLng point;
  final String title;
  final String sub;
  final Map<String, dynamic> data;
}

/// Turns the /api/map answer into pins, nearest first (my own place first).
List<MapPoint> mapPoints(AppState s, Map<String, dynamic> data) {
  LatLng at(Map m) => LatLng((m['latitude'] as num).toDouble(), (m['longitude'] as num).toDouble());
  String km(Map m) => s.t('map_km', {'km': formatNumber(asDouble(m['distance_km']))});
  final out = <MapPoint>[];
  final me = data['me'] as Map<String, dynamic>?;
  if (me != null) {
    out.add(
      MapPoint('me', at(me), s.t(me['kind'] == 'farm' ? 'map_my_farm' : 'map_my_shop'), '${me['label'] ?? ''}', me),
    );
  }
  for (final f in ((data['my_farms'] as List?) ?? const []).cast<Map<String, dynamic>>()) {
    out.add(
      MapPoint('farm', at(f), '${f['name']}', '${km(f)} · ${s.t('zone_${f['zone'] ?? 'none'}')}', {
        ...f,
        'kind': 'farm',
      }),
    );
  }
  for (final sh in ((data['my_shops'] as List?) ?? const []).cast<Map<String, dynamic>>()) {
    out.add(
      MapPoint('shop', at(sh), '${sh['shop_name']}', '${s.t('map_other_shop')} · ${km(sh)}', {
        ...sh,
        'kind': 'shop',
        'label': sh['shop_name'],
      }),
    );
  }
  for (final l in (data['listings'] as List).cast<Map<String, dynamic>>()) {
    final unit = s.unitLabel(l['unit'] as String);
    out.add(
      MapPoint(
        l['mine'] == true ? 'my_listing' : 'listing',
        at(l),
        cropTitle(s, l),
        '${km(l)} · ${formatNumber(asDouble(l['quantity_remaining']))} $unit · ${money(s, l['price_per_unit'])}/$unit',
        l,
      ),
    );
  }
  for (final b in (data['buyer_shops'] as List).cast<Map<String, dynamic>>()) {
    out.add(MapPoint('buyer', at(b), '${b['shop_name']}', '${km(b)} · ${place(b)}', b));
  }
  for (final i in (data['input_shops'] as List).cast<Map<String, dynamic>>()) {
    out.add(MapPoint('input', at(i), '${i['name']}', '${km(i)} · ${i['products']}', i));
  }
  return out;
}

/// "Directions in Google Maps" (opens the Google Maps app or website; no Google key needed).
Future<void> openDirections(LatLng p) => launchUrl(
  Uri.parse('https://www.google.com/maps/dir/?api=1&destination=${p.latitude},${p.longitude}'),
  mode: LaunchMode.externalApplication,
);

double _zoomFor(num radiusKm) => radiusKm <= 10 ? 12 : (radiusKm <= 30 ? 10.5 : (radiusKm <= 60 ? 9.5 : 8.8));

class NearbyMapScreen extends StatefulWidget {
  const NearbyMapScreen({super.key});

  @override
  State<NearbyMapScreen> createState() => _NearbyMapScreenState();
}

class _NearbyMapScreenState extends State<NearbyMapScreen> {
  final _map = MapController();
  final _sheet = DraggableScrollableController();
  bool _mapReady = false;
  LatLng? _centre; // null: the server starts at my farm or shop
  String? _fitDistrict; // after loading, show this whole district (the Ilam / Jhapa buttons)
  int _radius = 30;
  final Set<String> _hidden = {};
  Map<String, dynamic>? _data;
  Object? _error;
  bool _loading = true;
  bool _locating = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final s = context.read<AppState>();
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await s.api.getMap(
        '/api/map',
        query: {
          'radius_km': _radius,
          if (_centre != null) 'latitude': _centre!.latitude,
          if (_centre != null) 'longitude': _centre!.longitude,
        },
      );
      if (!mounted) return;
      setState(() => _data = data);
      final c = data['center'] as Map;
      if (_mapReady && _fitDistrict != null) {
        final h = MediaQuery.sizeOf(context).height;
        final sheet = MediaQuery.sizeOf(context).width >= 840 ? 24.0 : h * 0.32; // the list covers the bottom on phones
        _map.fitCamera(
          CameraFit.bounds(bounds: districtBounds(_fitDistrict), padding: EdgeInsets.fromLTRB(24, 100, 70, sheet)),
        );
        _fitDistrict = null;
      } else if (_mapReady) {
        _map.move(LatLng((c['latitude'] as num).toDouble(), (c['longitude'] as num).toDouble()), _zoomFor(_radius));
      }
    } catch (e) {
      if (mounted) setState(() => _error = e);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _nearMe() async {
    setState(() => _locating = true);
    try {
      final found = await locateWithHelp(context, onBox: (open) => setState(() => _locating = !open));
      _centre = found.point;
      await _load();
    } on LocateProblem catch (e) {
      if (mounted) showLocateProblem(context, e);
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  /// Ilam / Jhapa buttons: show the whole district and what is in it (Jhapa is about 60 km across).
  void _showDistrict(String district) {
    _centre = districtLabelPoint(district);
    _radius = _radius < 60 ? 60 : _radius;
    _fitDistrict = district;
    _load();
  }

  void _searchHere() {
    if (!_mapReady) return;
    if (!inPilotArea(_map.camera.center)) {
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(
          SnackBar(content: Text(context.read<AppState>().t('pk_outside')), behavior: SnackBarBehavior.floating),
        );
      return;
    }
    _centre = _map.camera.center;
    _load();
  }

  void _backHome() {
    _centre = null;
    _load();
  }

  /// Tap on the list's title: open it, or close it again.
  void _toggleList() {
    if (!_sheet.isAttached) return;
    final open = _sheet.size > 0.5;
    _sheet.animateTo(open ? 0.32 : 0.85, duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
  }

  @override
  void dispose() {
    _sheet.dispose();
    super.dispose();
  }

  void _zoom(double by) {
    final c = _map.camera;
    _map.move(c.center, (c.zoom + by).clamp(pilotMinZoom, 18).toDouble());
  }

  void _focus(MapPoint p) {
    if (_mapReady) _map.move(p.point, 14.5);
    showSheet<void>(context, MapPointDetails(point: p, onChanged: _load));
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final role = s.role;
    final data = _data;
    Widget body;
    if (data == null) {
      body = _error != null
          ? ErrorRetry(message: errorText(s, _error!), onRetry: _load)
          : const Center(child: CircularProgressIndicator());
    } else {
      final all = mapPoints(s, data);
      final shown = [
        for (final p in all)
          if (!_hidden.contains(switch (p.kind) {
            'my_listing' => 'listing',
            'farm' || 'shop' => 'me',
            _ => p.kind,
          }))
            p,
      ];
      final c = data['center'] as Map;
      final centre = LatLng((c['latitude'] as num).toDouble(), (c['longitude'] as num).toDouble());
      final wide = MediaQuery.sizeOf(context).width >= 840;
      final map = _MapView(
        controller: _map,
        centre: centre,
        radiusKm: _radius,
        points: shown,
        onReady: () => _mapReady = true,
        onTapPoint: _focus,
        buttons: [
          const MapStyleButton(),
          MapRoundButton(icon: Icons.add_rounded, tooltip: s.t('pk_zoom_in'), onPressed: () => _zoom(1)),
          MapRoundButton(icon: Icons.remove_rounded, tooltip: s.t('pk_zoom_out'), onPressed: () => _zoom(-1)),
          MapRoundButton(
            icon: _locating ? null : Icons.my_location_rounded,
            tooltip: s.t('map_near_here'),
            onPressed: _locating ? null : _nearMe,
          ),
          if (data['me'] != null)
            MapRoundButton(icon: Icons.home_rounded, tooltip: s.t('map_back_home'), onPressed: _backHome),
        ],
        topCentre: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            DistrictJumpBar(onJump: _showDistrict),
            const SizedBox(height: 6),
            FilledButton.tonalIcon(
              style: FilledButton.styleFrom(
                backgroundColor: Colors.white,
                foregroundColor: KsColors.ink,
                elevation: 2,
                minimumSize: const Size(0, 40),
                padding: const EdgeInsets.symmetric(horizontal: 14),
              ),
              icon: const Icon(Icons.travel_explore_rounded, size: 18),
              label: Text(s.t('map_search_here')),
              onPressed: _searchHere,
            ),
          ],
        ),
      );
      final list = _PointList(points: shown, radius: _radius, onTap: _focus);
      body = Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _Filters(
            role: role,
            all: all,
            hidden: _hidden,
            radius: _radius,
            onToggle: (k) => setState(() => _hidden.contains(k) ? _hidden.remove(k) : _hidden.add(k)),
            onRadius: (r) {
              _radius = r;
              _load();
            },
          ),
          if (_loading) const LinearProgressIndicator(minHeight: 2) else const SizedBox(height: 2),
          if (data['me'] == null && role != 'admin')
            Padding(
              padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  KsNote(s.t(role == 'farmer' ? 'map_no_farm' : 'map_no_shop'), kind: KsKind.amber),
                  TextButton.icon(
                    icon: const Icon(Icons.edit_location_alt_rounded, size: 18),
                    onPressed: () =>
                        role ==
                            'farmer' // shop owners: their My shops page (4 Dec 2026)
                        ? openScreen(context, 'my_farm')
                        : openMyShops(context, onClosed: _load),
                    label: Text(s.t(role == 'farmer' ? 'map_set_farm' : 'map_set_shop')),
                  ),
                ],
              ),
            ),
          Expanded(
            child: wide
                ? Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Expanded(child: map),
                      SizedBox(
                        width: 380,
                        child: Material(color: Colors.white, child: list),
                      ),
                    ],
                  )
                : Stack(
                    children: [
                      Positioned.fill(child: map),
                      DraggableScrollableSheet(
                        controller: _sheet,
                        initialChildSize: 0.32,
                        minChildSize: 0.1,
                        maxChildSize: 0.85,
                        snap: true,
                        builder: (context, scroll) => Material(
                          color: Colors.white,
                          elevation: 8,
                          borderRadius: const BorderRadius.vertical(top: Radius.circular(20)),
                          child: _PointList(
                            points: shown,
                            radius: _radius,
                            onTap: _focus,
                            scroll: scroll,
                            handle: true,
                            onHeader: _toggleList,
                          ),
                        ),
                      ),
                    ],
                  ),
          ),
        ],
      );
    }
    return KsPage(title: s.t('map_title_$role'), body: body);
  }
}

/// The map itself: tiles, the search circle, pins, and the round buttons on the right.
class _MapView extends StatelessWidget {
  const _MapView({
    required this.controller,
    required this.centre,
    required this.radiusKm,
    required this.points,
    required this.onReady,
    required this.onTapPoint,
    required this.buttons,
    required this.topCentre,
  });

  final MapController controller;
  final LatLng centre;
  final int radiusKm;
  final List<MapPoint> points;
  final VoidCallback onReady;
  final void Function(MapPoint) onTapPoint;
  final List<Widget> buttons;
  final Widget topCentre;

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        Positioned.fill(
          child: FlutterMap(
            mapController: controller,
            options: MapOptions(
              initialCenter: centre,
              initialZoom: _zoomFor(radiusKm),
              minZoom: pilotMinZoom,
              maxZoom: 18,
              cameraConstraint: pilotCamera,
              onMapReady: onReady,
              interactionOptions: const InteractionOptions(flags: InteractiveFlag.all & ~InteractiveFlag.rotate),
            ),
            children: [
              ...baseLayers(context, context.watch<AppState>().mapSatellite),
              pilotOutlineLayer(),
              const DistrictLabels(),
              CircleLayer(
                circles: [
                  CircleMarker(
                    point: centre,
                    radius: radiusKm * 1000.0,
                    useRadiusInMeter: true,
                    color: KsColors.green.withValues(alpha: 0.05),
                    borderColor: KsColors.green.withValues(alpha: 0.5),
                    borderStrokeWidth: 1.5,
                  ),
                ],
              ),
              MarkerLayer(
                markers: [
                  // own place last so it is drawn on top
                  for (final p in [...points.where((p) => p.kind != 'me'), ...points.where((p) => p.kind == 'me')])
                    Marker(
                      point: p.point,
                      width: p.kind == 'me' ? 46 : 38,
                      height: p.kind == 'me' ? 46 : 38,
                      child: GestureDetector(
                        onTap: () => onTapPoint(p),
                        child: MapPin(kind: p.kind, label: p.title),
                      ),
                    ),
                ],
              ),
              RichAttributionWidget(
                alignment: AttributionAlignment.bottomLeft,
                attributions: [TextSourceAttribution(mapCredit(context.watch<AppState>()))],
              ),
            ],
          ),
        ),
        Positioned(
          top: 10,
          left: 10,
          right: 66,
          child: Align(alignment: Alignment.topLeft, child: topCentre),
        ),
        Positioned(
          top: 10,
          right: 10,
          child: Column(
            children: [for (final b in buttons) Padding(padding: const EdgeInsets.only(bottom: 8), child: b)],
          ),
        ),
      ],
    );
  }
}

/// A round coloured pin with an icon. [label] is read by screen readers and shown on long press.
class MapPin extends StatelessWidget {
  const MapPin({super.key, required this.kind, required this.label});

  final String kind;
  final String label;

  @override
  Widget build(BuildContext context) {
    final colour = _kindColour[kind] ?? KsColors.green;
    return Tooltip(
      message: label,
      child: Semantics(
        button: true,
        label: label,
        child: Container(
          decoration: BoxDecoration(
            color: colour,
            shape: BoxShape.circle,
            border: Border.all(color: Colors.white, width: kind == 'my_listing' ? 3.5 : 2.5),
            boxShadow: const [BoxShadow(color: Color(0x44000000), blurRadius: 5, offset: Offset(0, 2))],
          ),
          child: Icon(_kindIcon[kind], color: Colors.white, size: kind == 'me' ? 24 : 19),
        ),
      ),
    );
  }
}

/// Layer switches (they are also the legend) and the distance choice.
class _Filters extends StatelessWidget {
  const _Filters({
    required this.role,
    required this.all,
    required this.hidden,
    required this.radius,
    required this.onToggle,
    required this.onRadius,
  });

  final String role;
  final List<MapPoint> all;
  final Set<String> hidden;
  final int radius;
  final void Function(String) onToggle;
  final void Function(int) onRadius;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    int count(String k) => all.where((p) => p.kind == k || (k == 'listing' && p.kind == 'my_listing')).length;
    final layers = <(String, String)>[
      ('me', role == 'buyer' ? 'map_my_shop' : 'map_my_farm'),
      ('listing', role == 'farmer' ? 'map_my_harvests' : 'map_harvests'),
      if (role != 'buyer') ('buyer', 'map_buyers'),
      if (role != 'buyer') ('input', 'map_inputs'),
    ];
    return Material(
      color: Colors.white,
      child: SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
        child: Row(
          children: [
            for (final (k, label) in layers)
              if (role != 'admin' || k != 'me')
                Padding(
                  padding: const EdgeInsets.only(right: 6),
                  child: FilterChip(
                    avatar: Icon(_kindIcon[k], size: 18, color: hidden.contains(k) ? KsColors.muted : _kindColour[k]),
                    label: Text(k == 'me' ? s.t(label) : '${s.t(label)} (${count(k)})'),
                    labelStyle: TextStyle(
                      color: hidden.contains(k) ? KsColors.muted : KsColors.ink,
                      fontWeight: FontWeight.w600,
                      decoration: hidden.contains(k) ? TextDecoration.lineThrough : null,
                    ),
                    selected: !hidden.contains(k),
                    selectedColor: _kindColour[k]!.withValues(alpha: 0.14),
                    backgroundColor: Colors.white,
                    side: BorderSide(
                      color: hidden.contains(k) ? KsColors.line : _kindColour[k]!.withValues(alpha: 0.5),
                    ),
                    showCheckmark: false,
                    onSelected: (_) => onToggle(k),
                  ),
                ),
            const SizedBox(width: 6),
            PopupMenuButton<int>(
              tooltip: s.t('map_within', {'km': radius}),
              initialValue: radius,
              onSelected: onRadius,
              itemBuilder: (_) => [
                for (final r in radiusChoices) PopupMenuItem(value: r, child: Text(s.t('map_within', {'km': r}))),
              ],
              child: Chip(
                backgroundColor: Colors.white,
                labelStyle: const TextStyle(color: KsColors.ink, fontWeight: FontWeight.w600),
                avatar: const Icon(Icons.radar_rounded, size: 18, color: KsColors.ink),
                label: Text(s.t('map_within', {'km': radius})),
                deleteIcon: const Icon(Icons.arrow_drop_down_rounded),
                onDeleted: () {},
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Nearest first. On phones it sits in a pull-up sheet ([scroll], [handle]).
class _PointList extends StatelessWidget {
  const _PointList({
    required this.points,
    required this.radius,
    required this.onTap,
    this.scroll,
    this.handle = false,
    this.onHeader,
  });

  final List<MapPoint> points;
  final int radius;
  final void Function(MapPoint) onTap;
  final ScrollController? scroll;
  final bool handle;
  final VoidCallback? onHeader;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final others = points.where((p) => p.kind != 'me').toList()
      ..sort((a, b) => asDouble(a.data['distance_km']).compareTo(asDouble(b.data['distance_km'])));
    return ListView(
      controller: scroll,
      padding: const EdgeInsets.only(bottom: 16),
      children: [
        InkWell(
          onTap: onHeader,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (handle)
                Center(
                  child: Container(
                    margin: const EdgeInsets.only(top: 8, bottom: 4),
                    width: 40,
                    height: 4,
                    decoration: BoxDecoration(color: KsColors.line, borderRadius: BorderRadius.circular(2)),
                  ),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${s.t('map_list')} (${others.length})',
                        style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: KsColors.ink),
                      ),
                    ),
                    if (onHeader != null) const Icon(Icons.unfold_more_rounded, color: KsColors.muted),
                  ],
                ),
              ),
            ],
          ),
        ),
        if (others.isEmpty)
          Padding(
            padding: const EdgeInsets.all(16),
            child: Text(s.t('map_empty', {'km': radius}), style: const TextStyle(color: KsColors.muted)),
          ),
        for (final p in others)
          ListTile(
            leading: SizedBox(
              width: 36,
              height: 36,
              child: MapPin(kind: p.kind, label: p.title),
            ),
            title: Text(p.title, style: const TextStyle(fontWeight: FontWeight.w700)),
            subtitle: Text(p.sub, maxLines: 2, overflow: TextOverflow.ellipsis),
            trailing: const Icon(Icons.chevron_right_rounded),
            onTap: () => onTap(p),
          ),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 6),
          child: Text(s.t('map_note'), style: const TextStyle(color: KsColors.muted, fontSize: 12.5, height: 1.35)),
        ),
      ],
    );
  }
}

/// What a tapped pin shows: details, directions, and call / order / request inputs.
class MapPointDetails extends StatelessWidget {
  const MapPointDetails({super.key, required this.point, this.onChanged});

  final MapPoint point;
  final VoidCallback? onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final d = point.data;
    final directions = OutlinedButton.icon(
      icon: const Icon(Icons.directions_rounded),
      label: Text(
        s.t(point.kind == 'buyer' || d['location_is_approximate'] == true ? 'map_directions_about' : 'map_directions'),
      ),
      onPressed: () => openDirections(point.point),
    );
    final km = d['distance_km'] == null ? null : s.t('map_km', {'km': formatNumber(asDouble(d['distance_km']))});
    final List<Widget> children;
    switch (point.kind) {
      case 'listing':
      case 'my_listing':
        children = [
          ListingCard(
            item: d,
            canOrder: s.role == 'buyer',
            onOrdered: () {
              Navigator.of(context).maybePop();
              onChanged?.call();
            },
            extra: km == null ? null : Wrap(children: [KsInfoPill(Icons.near_me_outlined, km)]),
          ),
          if (d['location_is_approximate'] != true && point.kind == 'listing')
            Text(s.t('loc_exact_shared'), style: const TextStyle(color: KsColors.muted, fontSize: 13)),
          directions,
        ];
      case 'buyer':
        children = [
          KsCard(
            children: [
              KsTitleRow(
                leading: SizedBox(
                  width: 40,
                  height: 40,
                  child: MapPin(kind: 'buyer', label: point.title),
                ),
                title: point.title,
                sub: place(d),
              ),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  if (km != null) KsInfoPill(Icons.near_me_outlined, km),
                  KsInfoPill(Icons.blur_circular_rounded, s.t('location_approx')),
                ],
              ),
              Text(s.t('map_shop_no_phone'), style: const TextStyle(color: KsColors.muted, height: 1.35)),
            ],
          ),
          directions,
        ];
      case 'input':
        final phone = '${d['phone'] ?? ''}'.trim();
        children = [
          KsCard(
            children: [
              KsTitleRow(
                leading: SizedBox(
                  width: 40,
                  height: 40,
                  child: MapPin(kind: 'input', label: point.title),
                ),
                title: point.title,
                sub: place(d),
              ),
              Text(s.t('map_sells', {'products': d['products']}), style: const TextStyle(height: 1.35)),
              if (km != null) Wrap(children: [KsInfoPill(Icons.near_me_outlined, km)]),
            ],
          ),
          if (s.role == 'farmer')
            FilledButton.icon(
              icon: const Icon(Icons.shopping_cart_outlined),
              label: Text(s.t('map_request')),
              onPressed: () async {
                final sent = await showInputRequestSheet(context, d);
                if (sent == true && context.mounted) Navigator.of(context).maybePop();
              },
            ),
          if (phone.isNotEmpty)
            OutlinedButton.icon(
              icon: const Icon(Icons.call_rounded),
              label: Text(s.t('map_call', {'phone': phone})),
              onPressed: () => launchUrl(Uri(scheme: 'tel', path: phone)),
            ),
          directions,
        ];
      default: // my own farm or shop
        final isFarm = d['kind'] == 'farm';
        children = [
          KsCard(
            children: [
              KsTitleRow(
                leading: SizedBox(
                  width: 44,
                  height: 44,
                  child: MapPin(kind: point.kind, label: point.title),
                ),
                title: point.title,
                sub: point.sub.isEmpty ? null : point.sub,
              ),
              if (isFarm && d['zone'] != null) Text(s.t('map_zone', {'zone': s.t('zone_${d['zone']}')})),
              if (isFarm && d['altitude_m'] != null) Text(s.t('map_height', {'m': d['altitude_m']})),
              Text(
                '${(d['latitude'] as num).toStringAsFixed(5)}, ${(d['longitude'] as num).toStringAsFixed(5)}',
                style: const TextStyle(color: KsColors.muted),
              ),
            ],
          ),
          OutlinedButton.icon(
            icon: const Icon(Icons.edit_location_alt_rounded),
            label: Text(s.t('map_change')),
            onPressed: () {
              if (!isFarm) {
                openMyShops(context); // shop owners: their My shops page, over the map (4 Dec 2026)
                return;
              }
              Navigator.of(context).maybePop();
              openScreen(context, 'my_farm');
            },
          ),
        ];
    }
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(16, 4, 16, 20),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: KsBody.spacedList(children)),
    );
  }
}

/// Home card: a small map of what is near me, the counts, and "Open the map".
class MapHomeCard extends StatelessWidget {
  const MapHomeCard({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsLoad<Map<String, dynamic>>(
      load: () => s.api.getMap('/api/map', query: {'radius_km': 30}),
      builder: (context, data, _) {
        final points = mapPoints(s, data);
        final c = data['center'] as Map;
        final centre = LatLng((c['latitude'] as num).toDouble(), (c['longitude'] as num).toDouble());
        final line = s.role == 'farmer'
            ? s.t('map_home_farmer', {
                'buyers': (data['buyer_shops'] as List).length,
                'inputs': (data['input_shops'] as List).length,
                'km': 30,
              })
            : s.t('map_home_buyer', {'n': (data['listings'] as List).length, 'km': 30});
        return KsCard(
          padding: EdgeInsets.zero,
          children: [
            ClipRRect(
              borderRadius: const BorderRadius.vertical(top: Radius.circular(18)),
              child: SizedBox(
                height: 170,
                child: Stack(
                  children: [
                    Positioned.fill(
                      child: IgnorePointer(
                        child: FlutterMap(
                          options: MapOptions(initialCenter: centre, initialZoom: 10),
                          children: [
                            ...baseLayers(context, s.mapSatellite),
                            pilotOutlineLayer(),
                            MarkerLayer(
                              markers: [
                                for (final p in points)
                                  Marker(
                                    point: p.point,
                                    width: p.kind == 'me' ? 34 : 26,
                                    height: p.kind == 'me' ? 34 : 26,
                                    child: MapPin(kind: p.kind, label: p.title),
                                  ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                    // The small map is a picture: a tap anywhere on it opens the full map.
                    Positioned.fill(
                      child: Material(
                        type: MaterialType.transparency,
                        child: InkWell(onTap: () => openScreen(context, 'map')),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  KsTitleRow(
                    leading: Container(
                      width: 40,
                      height: 40,
                      decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(12)),
                      child: const Icon(Icons.map_rounded, color: KsColors.green),
                    ),
                    title: s.t('map_home_title'),
                    sub: data['me'] == null ? s.t(s.role == 'farmer' ? 'map_no_farm' : 'map_no_shop') : line,
                  ),
                  const SizedBox(height: 10),
                  FilledButton.icon(
                    icon: const Icon(Icons.map_outlined),
                    label: Text(s.t('map_open')),
                    onPressed: () => openScreen(context, 'map'),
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
          ],
        );
      },
    );
  }
}
