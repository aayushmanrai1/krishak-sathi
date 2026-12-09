import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../i18n/numbers.dart';
import '../../navigation/screens.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/ui.dart';
import '../../widgets/veg_art.dart';
import '../listings/listing_widgets.dart';
import '../map/map_picker.dart';

/// Zone-based Guide (backend: app/routers/guidance.py). The farmer's farm decides the zone (Terai/besi, mid-hills,
/// high hills); crop practices come from the Koshi Province Agriculture Diary 2083 with source and page on every row,
/// and are shown only after an admin has checked and published them. No invented numbers.
/// Status: PROPOSED, Implemented 25 Nov 2026.

const zones = ['terai', 'mid_hills', 'high_hills'];
const landUnits = ['ropani', 'aana', 'bigha', 'kattha', 'dhur', 'hectare'];

String rangeText(Map? r, String unit) {
  if (r == null || r['min'] == null) return '–';
  final lo = asDouble(r['min']), hi = asDouble(r['max'] ?? r['min']);
  return lo == hi ? '${formatNumber(lo)} $unit' : '${formatNumber(lo)}–${formatNumber(hi)} $unit';
}

/// Months a practice is planted in for [zone] (1 = Baisakh).
List<int> monthsFor(Map<String, dynamic> p, String zone) =>
    ((p['months'] as Map?)?[zone] as List? ?? const []).map((e) => (e as num).toInt()).toList();

// ---------------------------------------------------------------- my farm

/// My farms: every piece of land the farmer works, one of them the main farm (the Guide's advice is for it).
/// Status: Proposed, Implemented 26 Nov 2026 (asked for by the student: several farms, delete, remove the place).
class FarmScreen extends StatefulWidget {
  const FarmScreen({super.key});

  @override
  State<FarmScreen> createState() => _FarmScreenState();
}

class _FarmScreenState extends State<FarmScreen> {
  int _round = 0;

  void _reload() => setState(() => _round++);

  Future<void> _edit(Map<String, dynamic>? farm) async {
    final saved = await Navigator.of(context).push<bool>(MaterialPageRoute(builder: (_) => FarmEditScreen(farm: farm)));
    if (saved == true) _reload();
  }

  Future<void> _makeMain(Map<String, dynamic> farm) async {
    final s = context.read<AppState>();
    if (await runAction(
      context,
      () => s.api.post('/api/me/farms/${farm['id']}/main'),
      done: s.t('farm_main_set', {'name': farm['name']}),
    )) {
      _reload();
    }
  }

  Future<void> _delete(Map<String, dynamic> farm) async {
    final s = context.read<AppState>();
    if (!await confirmDialog(context, s.t('farm_delete_title'), s.t('farm_delete_body', {'name': farm['name']}))) {
      return;
    }
    if (!mounted) return;
    if (await runAction(context, () => s.api.delete('/api/me/farms/${farm['id']}'), done: s.t('farm_deleted'))) {
      _reload();
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('farms_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('farms-$_round'),
        load: () => s.api.getMap('/api/me/farms'),
        builder: (context, data, reload) {
          final farms = (data['items'] as List).cast<Map<String, dynamic>>();
          final limits = (data['limits'] as Map).cast<String, dynamic>();
          final max = (data['max_farms'] as num?)?.toInt() ?? 10;
          return KsBody(
            maxWidth: 720,
            onRefresh: reload,
            children: [
              Text(s.t('farms_sub'), style: const TextStyle(color: KsColors.muted, height: 1.4)),
              if (farms.isEmpty) KsNote(s.t('farm_none'), kind: KsKind.amber),
              for (final f in farms)
                _FarmCard(farm: f, onEdit: () => _edit(f), onDelete: () => _delete(f), onMain: () => _makeMain(f)),
              if (farms.length < max)
                FilledButton.icon(
                  icon: const Icon(Icons.add_rounded),
                  label: Text(s.t('farm_add')),
                  onPressed: () => _edit(null),
                )
              else
                Text(s.t('farm_max', {'n': max}), style: const TextStyle(color: KsColors.muted)),
              KsNote(
                s.t('zone_limits', {'terai': limits['terai_max_m'], 'mid': limits['mid_max_m']}),
                kind: KsKind.blue,
              ),
            ],
          );
        },
      ),
    );
  }
}

/// One farm in the list: name, main-farm badge, district, zone, height, place, and its buttons.
class _FarmCard extends StatelessWidget {
  const _FarmCard({required this.farm, required this.onEdit, required this.onDelete, required this.onMain});

  final Map<String, dynamic> farm;
  final VoidCallback onEdit;
  final VoidCallback onDelete;
  final VoidCallback onMain;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final main = farm['is_main'] == true;
    final zone = farm['zone'] as String?;
    final hasPlace = farm['latitude'] != null;
    return KsCard(
      children: [
        KsTitleRow(
          leading: Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(13)),
            child: const Icon(Icons.agriculture_rounded, color: KsColors.green),
          ),
          title: '${farm['name'] ?? s.t('farms_title')}',
          chipText: main ? s.t('farm_main') : null,
          status: 'active',
          sub: [
            s.t('dist_${'${farm['district'] ?? 'ilam'}'.toLowerCase()}'),
            if ((farm['municipality'] ?? '').toString().isNotEmpty) '${farm['municipality']}',
          ].join(' · '),
        ),
        Wrap(
          spacing: 6,
          runSpacing: 6,
          children: [
            KsInfoPill(Icons.terrain_rounded, s.t('zone_${zone ?? 'none'}')),
            if (farm['altitude_m'] != null) KsInfoPill(Icons.height_rounded, '${farm['altitude_m']} m'),
            KsInfoPill(
              hasPlace ? Icons.place_rounded : Icons.location_off_outlined,
              hasPlace
                  ? '${asDouble(farm['latitude']).toStringAsFixed(4)}, ${asDouble(farm['longitude']).toStringAsFixed(4)}'
                  : s.t('farm_no_place'),
            ),
          ],
        ),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            OutlinedButton.icon(
              icon: const Icon(Icons.edit_rounded, size: 18),
              label: Text(s.t('farm_edit')),
              onPressed: onEdit,
            ),
            if (!main)
              OutlinedButton.icon(
                icon: const Icon(Icons.star_outline_rounded, size: 18),
                label: Text(s.t('farm_make_main')),
                onPressed: onMain,
              ),
            TextButton.icon(
              style: TextButton.styleFrom(foregroundColor: KsColors.red),
              icon: const Icon(Icons.delete_outline_rounded, size: 18),
              label: Text(s.t('farm_delete')),
              onPressed: onDelete,
            ),
          ],
        ),
      ],
    );
  }
}

/// Add or change one farm: name, district, place on the map (or none), height, zone.
class FarmEditScreen extends StatefulWidget {
  const FarmEditScreen({super.key, this.farm});

  /// null: a new farm.
  final Map<String, dynamic>? farm;

  @override
  State<FarmEditScreen> createState() => _FarmEditScreenState();
}

class _FarmEditScreenState extends State<FarmEditScreen> {
  final _name = TextEditingController();
  String _district = 'Ilam';
  final _municipality = TextEditingController();
  final _altitude = TextEditingController();
  LatLng? _point;
  String _zone = '';
  bool _busy = false;
  bool _locating = false;

  @override
  void initState() {
    super.initState();
    final f = widget.farm;
    if (f == null) return;
    _name.text = f['name'] ?? '';
    final d = f['district'] as String?;
    if (d != null && pilotDistricts.contains(d)) _district = d; // only Ilam and Jhapa (pilot area)
    _municipality.text = f['municipality'] ?? '';
    if (f['latitude'] != null) _point = LatLng(asDouble(f['latitude']), asDouble(f['longitude']));
    if (f['altitude_source'] == 'farmer' && f['altitude_m'] != null) _altitude.text = '${f['altitude_m']}';
    if (f['zone_source'] == 'farmer') _zone = f['zone'] ?? '';
  }

  Future<void> _save() async {
    final s = context.read<AppState>();
    setState(() => _busy = true);
    final body = {
      'name': _name.text.trim().isEmpty ? null : _name.text.trim(),
      'district': _district,
      'municipality': _municipality.text.trim().isEmpty ? null : _municipality.text.trim(),
      'latitude': _point?.latitude,
      'longitude': _point?.longitude,
      'altitude_m': int.tryParse(_altitude.text.trim()),
      'zone': _zone.isEmpty ? null : _zone,
    };
    try {
      final out = widget.farm == null
          ? await s.api.post('/api/me/farms', body) as Map<String, dynamic>
          : await s.api.put('/api/me/farms/${widget.farm!['id']}', body) as Map<String, dynamic>;
      if (!mounted) return;
      showDone(context, s.t('farm_saved', {'zone': s.t('zone_${out['zone'] ?? 'none'}')}));
      Navigator.of(context).pop(true);
    } on ApiException catch (e) {
      if (mounted) showFailed(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _pickOnMap() async {
    final s = context.read<AppState>();
    final picked = await pickPlace(context, start: _point, title: s.t('farm_pick_on_map'), district: _district);
    if (picked != null) {
      setState(() {
        _point = picked;
        _district = districtAt(picked) ?? _district; // the district follows the place on the map
      });
    }
  }

  Future<void> _locate() async {
    final s = context.read<AppState>();
    setState(() => _locating = true);
    try {
      final found = await locateWithHelp(context, onBox: (open) => setState(() => _locating = !open));
      if (!mounted) return;
      setState(() {
        _point = found.point;
        _district = districtAt(found.point) ?? _district;
      });
      showDone(context, s.t('pk_loc_found', {'m': found.accuracy.round()}));
    } on LocateProblem catch (e) {
      if (mounted) showLocateProblem(context, e);
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  void _removePlace() {
    setState(() => _point = null);
    showDone(context, context.read<AppState>().t('farm_place_removed'));
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t(widget.farm == null ? 'farm_new_title' : 'farm_edit_title'),
      body: KsBody(
        maxWidth: 720,
        children: [
          KsCard(
            children: [
              TextField(
                controller: _name,
                maxLength: 60,
                decoration: InputDecoration(labelText: s.t('farm_name')),
              ),
              KsDropdown<String>(
                key: ValueKey('farm-district-$_district'), // shows the district picked from the map
                label: s.t('farm_district'),
                value: _district,
                items: pilotDistricts,
                itemLabel: (d) => s.t('dist_${d.toLowerCase()}'),
                onChanged: (d) => setState(() => _district = d),
              ),
              TextField(
                controller: _municipality,
                decoration: InputDecoration(labelText: s.t('farm_municipality')),
              ),
              Text(s.t('farm_location'), style: const TextStyle(fontWeight: FontWeight.w700)),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  FilledButton.icon(
                    icon: const Icon(Icons.map_rounded),
                    label: Text(s.t('farm_pick_on_map')),
                    onPressed: _pickOnMap,
                  ),
                  OutlinedButton.icon(
                    icon: _locating
                        ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.my_location_rounded),
                    label: Text(s.t('pk_my_location')),
                    onPressed: _locating ? null : _locate,
                  ),
                ],
              ),
              if (_point != null)
                Wrap(
                  spacing: 8,
                  runSpacing: 4,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    KsInfoPill(
                      Icons.place_rounded,
                      s.t('farm_location_set', {
                        'lat': _point!.latitude.toStringAsFixed(4),
                        'lon': _point!.longitude.toStringAsFixed(4),
                      }),
                    ),
                    TextButton.icon(
                      style: TextButton.styleFrom(foregroundColor: KsColors.red),
                      icon: const Icon(Icons.location_off_rounded, size: 18),
                      label: Text(s.t('pk_clear')),
                      onPressed: _removePlace,
                    ),
                  ],
                )
              else
                KsInfoPill(Icons.location_off_outlined, s.t('farm_no_place')),
              KsNumberField(controller: _altitude, label: s.t('farm_altitude')),
              KsDropdown<String>(
                label: s.t('farm_zone_choice'),
                value: _zone,
                items: const ['', ...zones],
                itemLabel: (z) => z.isEmpty ? s.t('zone_auto') : s.t('zone_$z'),
                onChanged: (z) => setState(() => _zone = z),
              ),
              FilledButton.icon(
                icon: const Icon(Icons.save_rounded),
                label: Text(s.t('farm_save')),
                onPressed: _busy ? null : _save,
              ),
            ],
          ),
        ],
      ),
    );
  }
}

// ---------------------------------------------------------------- zone banner and "plant now"

/// "Advice for: Mid-hills · about 1232 m  [Change]", or a prompt to set the farm.
class ZoneBanner extends StatelessWidget {
  const ZoneBanner({super.key, required this.farm, required this.onChanged});

  final Map<String, dynamic> farm;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final zone = farm['zone'] as String?;
    Future<void> change() async {
      await openScreenAndWait(context, 'my_farm');
      onChanged();
    }

    if (zone == null) {
      return Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(color: KsColors.amberBg, borderRadius: BorderRadius.circular(16)),
        child: Row(
          children: [
            const Icon(Icons.terrain_rounded, color: KsColors.gold),
            const SizedBox(width: 10),
            Expanded(
              child: Text(s.t('farm_banner_none'), style: const TextStyle(color: KsColors.amberText)),
            ),
            TextButton(onPressed: change, child: Text(s.t('farm_btn'))),
          ],
        ),
      );
    }
    final label = farm['altitude_m'] == null
        ? s.t('zone_$zone')
        : s.t('farm_banner_height', {'zone': s.t('zone_$zone'), 'm': farm['altitude_m']});
    return Container(
      padding: const EdgeInsets.fromLTRB(14, 10, 6, 10),
      decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(16)),
      child: Row(
        children: [
          const Icon(Icons.terrain_rounded, color: KsColors.green),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  s.t('farm_banner', {'zone': label}),
                  style: const TextStyle(fontWeight: FontWeight.w800, color: KsColors.forest),
                ),
                if (farm['district'] != null)
                  Text(
                    // Which farm the advice is for (a farmer may have several, 26 Nov 2026).
                    '${farm['name'] == null ? '' : '${s.t('farm_advice_for', {'name': farm['name']})} · '}'
                    '${farm['district']}${farm['municipality'] == null ? '' : ' · ${farm['municipality']}'}',
                    style: const TextStyle(color: KsColors.muted, fontSize: 12.5),
                  ),
              ],
            ),
          ),
          TextButton(onPressed: change, child: Text(s.t('farm_change'))),
        ],
      ),
    );
  }
}

/// Loads the farm and the published practices for its zone, then builds [builder].
class ZoneLoad extends StatefulWidget {
  const ZoneLoad({super.key, this.crop, this.allZones = false, required this.builder});

  final String? crop;
  final bool allZones;
  final Widget Function(BuildContext context, Map<String, dynamic> farm, Map<String, dynamic> page, VoidCallback reload)
  builder;

  @override
  State<ZoneLoad> createState() => _ZoneLoadState();
}

class _ZoneLoadState extends State<ZoneLoad> {
  int _round = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsLoad<(Map<String, dynamic>, Map<String, dynamic>)>(
      key: ValueKey('zone-${widget.crop}-${widget.allZones}-$_round'),
      load: () async {
        Map<String, dynamic> farm = const {};
        if (s.role == 'farmer') farm = await s.api.getMap('/api/me/farm');
        final page = await s.api.getMap(
          '/api/practices',
          query: {if (widget.crop != null) 'crop': widget.crop!, if (widget.allZones) 'all_zones': 'true'},
        );
        return (farm, page);
      },
      builder: (context, data, _) => widget.builder(context, data.$1, data.$2, () => setState(() => _round++)),
    );
  }
}

class PlantNow extends StatelessWidget {
  const PlantNow({super.key, required this.page});

  final Map<String, dynamic> page;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final zone = page['zone'] as String?;
    if (zone == null) return const SizedBox.shrink();
    final month = (page['current_month'] as num).toInt();
    final next = month % 12 + 1;
    final items = (page['items'] as List).cast<Map<String, dynamic>>();
    Widget block(int m, String key) {
      final hits = items.where((p) => monthsFor(p, zone).contains(m)).toList();
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            s.t(key, {'month': s.t('month_$m')}),
            style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: KsColors.forest),
          ),
          const SizedBox(height: 8),
          if (hits.isEmpty)
            Text(s.t('gz_nothing_now'), style: const TextStyle(color: KsColors.muted))
          else
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final p in hits)
                  ActionChip(
                    avatar: CropBadge(p['crop'] as String, size: 26),
                    label: Text('${cropName(s, p['crop'] as String)} · ${_short(p['varieties'] as String)}'),
                    onPressed: () => openScreen(context, 'guide_detail', params: {'crop': p['crop'] as String}),
                  ),
              ],
            ),
        ],
      );
    }

    return KsCard(
      children: [
        block(month, 'gz_plant_now'),
        if (page['month_is_exact'] != true)
          Text(s.t('gz_month_about'), style: const TextStyle(color: KsColors.muted, fontSize: 12)),
        const Divider(height: 8),
        block(next, 'gz_plant_next'),
      ],
    );
  }
}

String _short(String text, [int max = 28]) => text.length <= max ? text : '${text.substring(0, max)}…';

/// 12 small boxes, Baisakh to Chaitra; green = planting month, outlined = this month.
class MonthStrip extends StatelessWidget {
  const MonthStrip({super.key, required this.months, required this.current});

  final List<int> months;
  final int current;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Row(
      children: [
        for (var m = 1; m <= 12; m++)
          Expanded(
            child: Container(
              margin: const EdgeInsets.symmetric(horizontal: 1.5),
              padding: const EdgeInsets.symmetric(vertical: 6),
              decoration: BoxDecoration(
                color: months.contains(m) ? KsColors.green : KsColors.background,
                borderRadius: BorderRadius.circular(6),
                border: Border.all(color: m == current ? KsColors.gold : Colors.transparent, width: 2),
              ),
              child: FittedBox(
                fit: BoxFit.scaleDown,
                child: Text(
                  s.t('month_$m').characters.take(3).toString(),
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: months.contains(m) ? Colors.white : KsColors.muted,
                  ),
                ),
              ),
            ),
          ),
      ],
    );
  }
}

// ---------------------------------------------------------------- crop list and crop detail

class GuidePickScreen extends StatelessWidget {
  const GuidePickScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('guide_pick'),
      body: ZoneLoad(
        builder: (context, farm, page, reload) {
          final zone = page['zone'] as String?;
          final month = (page['current_month'] as num).toInt();
          final items = (page['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            children: [
              if (s.role == 'farmer') ZoneBanner(farm: farm, onChanged: reload),
              KsGrid(
                children: [
                  for (final crop in crops)
                    Builder(
                      builder: (context) {
                        final mine = items.where((p) => p['crop'] == crop).toList();
                        final now = zone != null && mine.any((p) => monthsFor(p, zone).contains(month));
                        return KsCard(
                          children: [
                            KsTitleRow(
                              leading: CropBadge(crop, size: 52),
                              title: cropName(s, crop),
                              chipText: now ? s.t('gz_plant_now', {'month': s.t('month_$month')}) : null,
                              status: 'active',
                              sub: mine.isEmpty ? s.t('guide_not_yet') : s.t('gz_count', {'n': mine.length}),
                            ),
                            OutlinedButton(
                              onPressed: () => openScreen(context, 'guide_detail', params: {'crop': crop}),
                              child: Text(s.t('guide_open')),
                            ),
                          ],
                        );
                      },
                    ),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

class GuideDetailScreen extends StatefulWidget {
  const GuideDetailScreen({super.key, required this.crop});

  final String crop;

  @override
  State<GuideDetailScreen> createState() => _GuideDetailScreenState();
}

class _GuideDetailScreenState extends State<GuideDetailScreen> {
  bool _allZones = false;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final crop = widget.crop;
    return KsPage(
      title: cropName(s, crop),
      body: ZoneLoad(
        crop: crop,
        allZones: _allZones,
        builder: (context, farm, page, reload) {
          final zone = _allZones ? null : page['zone'] as String?;
          final month = (page['current_month'] as num).toInt();
          final items = (page['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            maxWidth: 860,
            children: [
              Row(
                children: [
                  CropBadge(crop, size: 64),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Text(
                      cropName(s, crop),
                      style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800, color: KsColors.forest),
                    ),
                  ),
                ],
              ),
              if (s.role == 'farmer') ZoneBanner(farm: farm, onChanged: reload),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                value: _allZones,
                title: Text(s.t('gz_show_all_zones')),
                onChanged: (v) => setState(() => _allZones = v),
              ),
              if (items.isEmpty)
                KsNote(s.t(page['zone'] == null || _allZones ? 'gz_not_published' : 'gz_none_zone'), kind: KsKind.blue),
              for (final p in items) PracticeCard(practice: p, zone: zone, month: month),
              _AdminNotes(crop: crop),
              KsNote(s.t('guide_safety'), title: s.t('guide_safety_title')),
              Wrap(
                spacing: 10,
                runSpacing: 10,
                children: [
                  FilledButton.icon(
                    icon: const Icon(Icons.calculate_rounded),
                    label: Text(s.t('gz_calc_btn')),
                    onPressed: () => openScreen(context, 'calculator', params: {'crop': crop}),
                  ),
                  // Diseases and pests from the book (Proposed, 2 Dec 2026; tomato first).
                  OutlinedButton.icon(
                    icon: const Icon(Icons.bug_report_outlined),
                    label: Text(s.t('pb_open_btn')),
                    onPressed: () => openScreen(context, 'problems', params: {'crop': crop}),
                  ),
                  if (s.role == 'farmer')
                    OutlinedButton.icon(
                      icon: const Icon(Icons.healing_rounded),
                      label: Text(s.t('gz_report_btn')),
                      onPressed: () => openScreen(context, 'report', params: {'crop': crop}),
                    ),
                ],
              ),
            ],
          );
        },
      ),
    );
  }
}

/// One variety group from the book: planting months for the zone (or every zone), spacing, seed and fertilizer.
class PracticeCard extends StatelessWidget {
  const PracticeCard({super.key, required this.practice, required this.zone, required this.month});

  final Map<String, dynamic> practice;
  final String? zone;
  final int month;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final p = practice;
    final per = (p['per_ropani'] as Map).cast<String, dynamic>();
    final seed = (p['seed'] as Map).cast<String, dynamic>();
    final timing = (p['timing'] as Map).cast<String, dynamic>();
    final shownZones = zone == null ? zones.where((z) => timing[z] != null).toList() : [zone!];
    return KsCard(
      children: [
        if (p['group_ne'] != null)
          Text(
            '${p['group_ne']}',
            style: const TextStyle(color: KsColors.muted, fontWeight: FontWeight.w700, fontSize: 12.5),
          ),
        Text(
          '${p['varieties']}',
          style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: KsColors.ink),
        ),
        for (final z in shownZones) ...[
          Row(
            children: [
              const Icon(Icons.event_rounded, size: 16, color: KsColors.green),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  '${s.t('gz_timing_zone', {'zone': s.t('zone_$z')})}: ${timing[z] ?? '–'}',
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
          MonthStrip(months: monthsFor(p, z), current: month),
        ],
        Wrap(
          spacing: 6,
          runSpacing: 6,
          children: [
            if (p['row_cm'] != null)
              KsInfoPill(
                Icons.straighten_rounded,
                '${s.t('gz_spacing')}: ${s.t('gz_spacing_value', {'row': p['row_cm'], 'plant': p['plant_cm'] ?? '–'})}',
              ),
            if (seed['text'] != null) KsInfoPill(Icons.grass_rounded, '${s.t('gz_seed')}: ${seed['text']}'),
            if (p['days_to_harvest'] != null)
              KsInfoPill(
                Icons.timer_outlined,
                '${s.t('gz_days')}: ${s.t('gz_days_value', {'days': p['days_to_harvest']})}',
              ),
          ],
        ),
        Text(s.t('gz_per_ropani'), style: const TextStyle(fontWeight: FontWeight.w700)),
        KsMetrics([
          for (final (key, label, colour) in [
            ('compost', 'gz_compost', KsColors.green),
            ('urea', 'gz_urea', KsColors.blue),
            ('dap', 'gz_dap', KsColors.gold),
            ('mop', 'gz_mop', KsColors.red),
          ])
            KsMetric(s.t(label), rangeText(per[key] as Map?, 'kg'), colour: colour),
        ]),
        Text(
          s.t('gz_source', {'source': p['source'], 'page': p['page']}),
          style: const TextStyle(color: KsColors.muted, fontSize: 12),
        ),
        if (p['check_note'] != null)
          Text(
            s.t('gz_check_note', {'note': p['check_note']}),
            style: const TextStyle(color: KsColors.amberText, fontSize: 12),
          ),
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton.icon(
            icon: const Icon(Icons.calculate_rounded, size: 18),
            label: Text(s.t('gz_calc_btn')),
            onPressed: () =>
                openScreen(context, 'calculator', params: {'crop': p['crop'] as String, 'practice': p['id'] as String}),
          ),
        ),
      ],
    );
  }
}

/// The admin's free-text notes for a crop (the older guide form), if published.
class _AdminNotes extends StatelessWidget {
  const _AdminNotes({required this.crop});

  final String crop;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsLoad<Map<String, dynamic>?>(
      load: () async {
        try {
          return await s.api.getMap('/api/guides/$crop');
        } on ApiException catch (e) {
          if (e.statusCode == 404) return null;
          rethrow;
        }
      },
      builder: (context, g, _) {
        if (g == null) return const SizedBox.shrink();
        return KsCard(
          children: [
            Text(s.t('gz_admin_notes'), style: const TextStyle(fontWeight: FontWeight.w800)),
            KsRows([
              for (final (k, f) in [
                ('guide_seed', 'seed_rate'),
                ('guide_compost', 'compost'),
                ('guide_fertilizer', 'fertilizer'),
                ('guide_timing', 'timing'),
              ])
                if (g[f] != null && '${g[f]}'.isNotEmpty) (s.t(k), '${g[f]}'),
            ]),
            Text('${s.t('guide_source')}: ${g['source']}', style: const TextStyle(color: KsColors.muted, fontSize: 12)),
          ],
        );
      },
    );
  }
}

// ---------------------------------------------------------------- calculator

class CalculatorScreen extends StatefulWidget {
  const CalculatorScreen({super.key, this.crop, this.practice});

  final String? crop;
  final String? practice;

  @override
  State<CalculatorScreen> createState() => _CalculatorScreenState();
}

class _CalculatorScreenState extends State<CalculatorScreen> {
  late String _crop = widget.crop ?? crops.first;
  String? _practice;
  String _unit = 'ropani';
  final _area = TextEditingController(text: '1');
  Map<String, dynamic>? _result;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _practice = widget.practice;
  }

  Future<void> _calculate() async {
    final s = context.read<AppState>();
    final area = double.tryParse(_area.text.trim());
    if (_practice == null || area == null || area <= 0) {
      showFailed(context, ApiException(s.t('calc_area')));
      return;
    }
    setState(() => _busy = true);
    try {
      final out =
          await s.api.post('/api/practices/$_practice/amounts', {'area': area, 'unit': _unit}) as Map<String, dynamic>;
      if (mounted) setState(() => _result = out);
    } on ApiException catch (e) {
      if (mounted) showFailed(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _request(Map<String, dynamic> practice) {
    final s = context.read<AppState>();
    final r = _result!;
    final fert = (r['fertilizer_kg'] as Map).cast<String, dynamic>();
    double up(Object? v) => (asDouble(v) * 10).ceil() / 10;
    final items = <Map<String, Object>>[
      for (final (key, label) in [('compost', 'gz_compost'), ('urea', 'gz_urea'), ('dap', 'gz_dap'), ('mop', 'gz_mop')])
        if (fert[key] != null) {'name': s.t(label), 'quantity': up((fert[key] as Map)['max']), 'unit': 'kg'},
      if (r['seed'] != null)
        {
          'name': s.t('inp_item_seed', {
            'crop': cropName(s, _crop),
            'variety': _short(practice['varieties'] as String, 30),
          }),
          'quantity': up((r['seed'] as Map)['max']),
          'unit': (r['seed'] as Map)['unit'] as String,
        },
    ];
    s.setInputDraft(items);
    openScreen(context, 'input_shops');
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('guide_calc'),
      body: ZoneLoad(
        crop: _crop,
        builder: (context, farm, page, reload) {
          var items = (page['items'] as List).cast<Map<String, dynamic>>();
          if (!items.any((p) => p['id'] == _practice)) _practice = items.isEmpty ? null : items.first['id'] as String;
          final practice = items.where((p) => p['id'] == _practice).firstOrNull;
          return KsBody(
            maxWidth: 760,
            children: [
              if (s.role == 'farmer') ZoneBanner(farm: farm, onChanged: reload),
              Text(s.t('calc2_sub'), style: const TextStyle(color: KsColors.muted)),
              KsCard(
                children: [
                  KsDropdown<String>(
                    label: s.t('f_crop'),
                    value: _crop,
                    items: crops,
                    itemLabel: (c) => cropName(s, c),
                    onChanged: (c) => setState(() {
                      _crop = c;
                      _practice = null;
                      _result = null;
                    }),
                  ),
                  if (items.isEmpty)
                    KsNote(s.t('calc2_no_practice'), kind: KsKind.blue)
                  else
                    KsDropdown<String>(
                      label: s.t('calc2_variety'),
                      value: _practice!,
                      items: [for (final p in items) p['id'] as String],
                      itemLabel: (id) {
                        final p = items.firstWhere((x) => x['id'] == id);
                        return _short('${p['group_ne'] ?? ''} ${p['varieties']}'.trim(), 46);
                      },
                      onChanged: (id) => setState(() {
                        _practice = id;
                        _result = null;
                      }),
                    ),
                  KsPair(
                    KsNumberField(controller: _area, label: s.t('calc_area')),
                    KsDropdown<String>(
                      label: s.t('calc_land_unit'),
                      value: _unit,
                      items: landUnits,
                      itemLabel: (u) => s.t('land_$u'),
                      onChanged: (u) => setState(() => _unit = u),
                    ),
                  ),
                  FilledButton.icon(
                    icon: const Icon(Icons.calculate_rounded),
                    label: Text(s.t('calc_btn')),
                    onPressed: _busy || items.isEmpty ? null : _calculate,
                  ),
                ],
              ),
              if (_result != null && practice != null)
                _CalcResult(result: _result!, unit: _unit, area: _area.text.trim()),
              if (_result != null && practice != null && s.role == 'farmer') // only farmers ask shops for inputs
                FilledButton.icon(
                  icon: const Icon(Icons.add_shopping_cart_rounded),
                  label: Text(s.t('calc2_request')),
                  onPressed: () => _request(practice),
                ),
              KsNote(s.t('guide_safety'), title: s.t('guide_safety_title')),
            ],
          );
        },
      ),
    );
  }
}

class _CalcResult extends StatelessWidget {
  const _CalcResult({required this.result, required this.unit, required this.area});

  final Map<String, dynamic> result;
  final String unit;
  final String area;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final fert = (result['fertilizer_kg'] as Map).cast<String, dynamic>();
    final seed = result['seed'] as Map?;
    return KsCard(
      children: [
        Text(
          s.t('calc2_result', {
            'area': area,
            'unit': s.t('land_$unit'),
            'ropani': formatNumber(asDouble(result['ropani'])),
          }),
          style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: KsColors.forest),
        ),
        KsMetrics([
          for (final (key, label, colour) in [
            ('compost', 'gz_compost', KsColors.green),
            ('urea', 'gz_urea', KsColors.blue),
            ('dap', 'gz_dap', KsColors.gold),
            ('mop', 'gz_mop', KsColors.red),
          ])
            KsMetric(s.t(label), rangeText(fert[key] as Map?, 'kg'), colour: colour),
        ]),
        Wrap(
          spacing: 6,
          runSpacing: 6,
          children: [
            if (seed != null)
              KsInfoPill(Icons.grass_rounded, '${s.t('calc2_seed')}: ${rangeText(seed, seed['unit'] as String)}'),
            if (result['seedlings'] != null)
              KsInfoPill(
                Icons.spa_rounded,
                '${s.t('calc2_seedlings')}: ${formatNumber(asDouble(result['seedlings']))}',
              ),
          ],
        ),
        Text(
          s.t('gz_source', {'source': result['source'], 'page': result['page']}),
          style: const TextStyle(color: KsColors.muted, fontSize: 12),
        ),
      ],
    );
  }
}
