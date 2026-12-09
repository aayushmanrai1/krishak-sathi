import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../i18n/numbers.dart';
import '../../navigation/screens.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/photo_pick.dart';
import '../../widgets/ui.dart';
import '../../widgets/veg_art.dart';
import '../map/map_picker.dart';
import '../offers/trust_widgets.dart';
import 'listing_widgets.dart';

/// Browse produce, add a harvest, my listings.
/// Status: Implemented (24 Nov 2026).

// ---------------------------------------------------------------- browse

/// All active harvests with crop/district filters and pages of 8. Buyers can order.
class BrowseView extends StatefulWidget {
  const BrowseView({super.key});

  @override
  State<BrowseView> createState() => _BrowseViewState();
}

class _BrowseViewState extends State<BrowseView> {
  static const pageSize = 8;
  String _crop = '';
  final _district = TextEditingController();
  int _page = 0;
  int _round = 0;

  void _refresh({bool resetPage = true}) => setState(() {
    if (resetPage) _page = 0;
    _round++;
  });

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final isBuyer = s.role == 'buyer';
    return KsLoad<Map<String, dynamic>>(
      key: ValueKey('browse-$_crop-${_district.text}-$_page-$_round'),
      load: () => s.api.getMap(
        '/api/listings',
        query: {'crop': _crop, 'district': _district.text.trim(), 'limit': pageSize, 'skip': _page * pageSize},
      ),
      builder: (context, data, reload) {
        final items = (data['items'] as List).cast<Map<String, dynamic>>();
        final total = (data['total'] as num).toInt();
        return KsBody(
          onRefresh: reload,
          children: [
            KsPair(
              KsDropdown<String>(
                label: s.t('filter_crop'),
                value: _crop,
                items: ['', ...crops],
                itemLabel: (c) => c.isEmpty ? s.t('all_crops') : cropName(s, c),
                onChanged: (c) {
                  _crop = c;
                  _refresh();
                },
              ),
              DistrictChoice(controller: _district, label: s.t('filter_district'), allowAll: true, onChanged: _refresh),
            ),
            if (items.isEmpty) KsNote(s.t('no_listings'), kind: KsKind.blue),
            KsGrid(
              children: [
                for (final item in items)
                  ListingCard(item: item, canOrder: isBuyer, onOrdered: () => _refresh(resetPage: false)),
              ],
            ),
            Row(
              children: [
                if (_page > 0)
                  Expanded(
                    child: OutlinedButton(onPressed: () => setState(() => _page--), child: Text(s.t('prev'))),
                  ),
                if (_page > 0 && (_page + 1) * pageSize < total) const SizedBox(width: 12),
                if ((_page + 1) * pageSize < total)
                  Expanded(
                    child: OutlinedButton(onPressed: () => setState(() => _page++), child: Text(s.t('next'))),
                  ),
              ],
            ),
          ],
        );
      },
    );
  }
}

// ---------------------------------------------------------------- my listings

const _actions = {
  'draft': [('act_publish', 'active'), ('act_close', 'closed')],
  'active': [('act_pause', 'paused'), ('act_close', 'closed')],
  'paused': [('act_resume', 'active'), ('act_close', 'closed')],
};

class MyListingsScreen extends StatefulWidget {
  const MyListingsScreen({super.key});

  @override
  State<MyListingsScreen> createState() => _MyListingsScreenState();
}

class _MyListingsScreenState extends State<MyListingsScreen> {
  int _round = 0;

  void _refresh() => setState(() => _round++);

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('my_listings_title'),
      body: KsLoad<Map<String, dynamic>>(
        key: ValueKey('mine-$_round'),
        load: () => s.api.getMap('/api/listings/mine', query: {'limit': 50}),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            children: [
              FilledButton.icon(
                icon: const Icon(Icons.add),
                label: Text(s.t('listing_add')),
                onPressed: () async {
                  await openScreenAndWait(context, 'new_listing');
                  _refresh();
                },
              ),
              if (items.isEmpty) KsNote(s.t('no_my_listings'), kind: KsKind.blue),
              KsGrid(
                children: [for (final item in items) _MyListingCard(item: item, onChanged: _refresh)],
              ),
            ],
          );
        },
      ),
    );
  }
}

class _MyListingCard extends StatelessWidget {
  const _MyListingCard({required this.item, required this.onChanged});

  final Map<String, dynamic> item;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final unit = s.unitLabel(item['unit'] as String);
    final status = item['status'] as String;
    final photos = (item['photo_ids'] as List?)?.cast<String>() ?? const [];
    final added = {
      for (final p in (item['photos'] as List? ?? const []).cast<Map<String, dynamic>>()) '${p['id']}': p['added_at'],
    };
    final id = item['id'] as String;
    return KsCard(
      children: [
        KsTitleRow(
          leading: CropBadge(item['crop'] as String),
          title: cropTitle(s, item),
          chipText: s.tOr('status_$status', status),
          status: status,
          sub:
              '${formatNumber(asDouble(item['quantity_remaining']))} $unit · '
              '${s.t('price_line', {'price': formatNumber(asDouble(item['price_per_unit'])), 'unit': unit})}',
        ),
        Wrap(
          spacing: 16,
          children: [
            Text(
              s.t('reserved', {'qty': formatNumber(asDouble(item['quantity_reserved']))}),
              style: const TextStyle(color: KsColors.muted),
            ),
            Text(
              s.t('sold', {'qty': formatNumber(asDouble(item['quantity_sold']))}),
              style: const TextStyle(color: KsColors.muted),
            ),
          ],
        ),
        if (photos.isNotEmpty)
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final p in photos)
                Stack(
                  children: [
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        KsPhoto(p, size: 110),
                        if (photoAge(s, added[p]) case final age?)
                          Text(
                            s.t('photo_added', {'when': age}),
                            style: const TextStyle(color: KsColors.muted, fontSize: 11),
                          ),
                      ],
                    ),
                    // A published harvest keeps at least one photo (4 Dec 2026; the server refuses it too).
                    if (status != 'closed' && !(status == 'active' && photos.length <= 1))
                      Positioned(
                        right: 0,
                        top: 0,
                        child: IconButton.filledTonal(
                          tooltip: s.t('photo_remove'),
                          iconSize: 18,
                          icon: const Icon(Icons.close),
                          onPressed: () async {
                            final ok = await runAction(context, () => s.api.delete('/api/listings/$id/photos/$p'));
                            if (ok) {
                              KsPhoto.forget(p);
                              onChanged();
                            }
                          },
                        ),
                      ),
                  ],
                ),
            ],
          ),
        if (status != 'closed')
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44)),
                icon: const Icon(Icons.edit_outlined),
                label: Text(s.t('edit_listing')),
                onPressed: () async {
                  final saved = await showSheet<bool>(context, _EditListingForm(item: item));
                  if (saved == true) onChanged();
                },
              ),
              if (photos.length < 5) // 5 photos since 3 Dec 2026 (3 before)
                OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44)),
                  icon: const Icon(Icons.add_a_photo_outlined),
                  label: Text(s.t('photos_btn', {'n': photos.length})),
                  onPressed: () => _addPhoto(context, s, id),
                )
              else
                Text(s.t('photos_full'), style: const TextStyle(color: KsColors.muted)),
            ],
          ),
        if (_actions[status] != null)
          Row(
            children: [
              for (final (i, (label, next)) in _actions[status]!.indexed) ...[
                if (i > 0) const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton(
                    onPressed: () async {
                      final ok = await runAction(
                        context,
                        () => s.api.post('/api/listings/$id/status', {'status': next}),
                      );
                      if (ok) onChanged();
                    },
                    child: Text(s.t(label)),
                  ),
                ),
              ],
            ],
          ),
      ],
    );
  }

  Future<void> _addPhoto(BuildContext context, AppState s, String id) async {
    final encoded = await pickHarvestPhoto(context, s);
    if (encoded == null || !context.mounted) return;
    final ok = await runAction(
      context,
      () => s.api.post('/api/listings/$id/photos', {'image_b64': encoded}),
      done: s.t('photo_added'),
    );
    if (ok) onChanged();
  }
}

/// The photo picker the harvest screens use. A widget test has no camera or gallery, so it puts a pretend one here.
@visibleForTesting
Future<String?> Function(BuildContext context, AppState s) pickHarvestPhoto = choosePhoto;

/// Asks gallery or camera, then returns the photo as a small base64 JPEG (null when cancelled or unreadable; an
/// unreadable file shows a message). Used by the new harvest form and by "Photos" on a harvest card.
Future<String?> choosePhoto(BuildContext context, AppState s) async {
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      showDragHandle: true,
      builder: (c) => SafeArea(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: Text(s.t('photo_choose')),
              onTap: () => Navigator.pop(c, ImageSource.gallery),
            ),
            ListTile(
              leading: const Icon(Icons.photo_camera_outlined),
              title: Text(s.t('take_photo')),
              onTap: () => Navigator.pop(c, ImageSource.camera),
            ),
          ],
        ),
      ),
    );
    if (source == null || !context.mounted) return null;
    try {
      return await pickPhotoBase64(source);
    } catch (_) {
      // PhotoError (not a picture) or the picker failing
      if (context.mounted) showDone(context, s.t('photo_bad'));
      return null;
    }
}

class _EditListingForm extends StatefulWidget {
  const _EditListingForm({required this.item});

  final Map<String, dynamic> item;

  @override
  State<_EditListingForm> createState() => _EditListingFormState();
}

class _EditListingFormState extends State<_EditListingForm> {
  late final _price = TextEditingController(
    text: formatNumber(asDouble(widget.item['price_per_unit'])).replaceAll(',', ''),
  );
  late final _qty = TextEditingController(text: formatNumber(asDouble(widget.item['quantity'])).replaceAll(',', ''));
  late final _notes = TextEditingController(text: (widget.item['notes'] ?? '') as String);
  late DateTime _ready = DateTime.tryParse('${widget.item['ready_date']}') ?? DateTime.now();
  String? _info;

  Future<void> _save() async {
    final s = context.read<AppState>();
    final item = widget.item;
    final changes = <String, Object?>{};
    final price = double.tryParse(_price.text.trim());
    final qty = double.tryParse(_qty.text.trim());
    if (price != null && price.toStringAsFixed(2) != asDouble(item['price_per_unit']).toStringAsFixed(2)) {
      changes['price_per_unit'] = double.parse(price.toStringAsFixed(2));
    }
    if (qty != null && qty.toStringAsFixed(2) != asDouble(item['quantity']).toStringAsFixed(2)) {
      changes['quantity'] = double.parse(qty.toStringAsFixed(2));
    }
    if (isoDate(_ready) != item['ready_date']) changes['ready_date'] = isoDate(_ready);
    final notes = _notes.text.trim();
    if ((notes.isEmpty ? null : notes) != (item['notes'] as String?)) changes['notes'] = notes.isEmpty ? null : notes;
    if (changes.isEmpty) {
      setState(() => _info = s.t('edit_nochange'));
      return;
    }
    final ok = await runAction(
      context,
      () => s.api.patch('/api/listings/${item['id']}', changes),
      done: s.t('edit_saved'),
    );
    if (ok && mounted) Navigator.pop(context, true);
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return ListView(
      shrinkWrap: true,
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
      children: [
        Text(s.t('edit_listing'), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
        const SizedBox(height: 12),
        KsNumberField(controller: _price, label: s.t('edit_price')),
        const SizedBox(height: 12),
        KsNumberField(controller: _qty, label: s.t('edit_quantity')),
        const SizedBox(height: 12),
        KsDateField(label: s.t('edit_ready'), value: _ready, onChanged: (d) => setState(() => _ready = d ?? _ready)),
        const SizedBox(height: 12),
        TextField(
          controller: _notes,
          maxLength: 300,
          maxLines: 3,
          decoration: InputDecoration(labelText: s.t('edit_notes')),
        ),
        if (_info != null) KsNote(_info!, kind: KsKind.blue),
        const SizedBox(height: 8),
        FilledButton(onPressed: _save, child: Text(s.t('edit_save'))),
      ],
    );
  }
}

// ---------------------------------------------------------------- new listing

class NewListingScreen extends StatefulWidget {
  const NewListingScreen({super.key});

  @override
  State<NewListingScreen> createState() => _NewListingScreenState();
}

class _NewListingScreenState extends State<NewListingScreen> {
  String _crop = crops.first;
  String _unit = 'kg';
  final _variety = TextEditingController();
  final _qty = TextEditingController(text: '10');
  final _price = TextEditingController(text: '50');
  final _district = TextEditingController(text: 'Ilam');
  final _municipality = TextEditingController();
  final _notes = TextEditingController();
  final _lat = TextEditingController();
  final _lon = TextEditingController();
  DateTime _ready = DateTime.now().add(const Duration(days: 3));
  bool _addLocation = false;
  bool _shareExact = false;
  Map<String, Object?>? _draft;
  bool _busy = false;
  String? _error;

  /// Photos chosen on this form (base64 JPEGs), sent WITH the harvest (Proposed, 4 Dec 2026, the student's request:
  /// photos are added when listing the harvest, not after publishing). At least 1 to publish, at most 5.
  final List<String> _photos = [];
  static const _maxPhotos = 5;

  Future<void> _addPhoto() async {
    final encoded = await pickHarvestPhoto(context, context.read<AppState>());
    if (encoded != null && mounted && _photos.length < _maxPhotos) setState(() => _photos.add(encoded));
  }

  Widget _photoSection(AppState s, {required bool editable}) {
    return KsCard(
      children: [
        Text(s.t('new_photos_title'), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
        Text(s.t('new_photos_help'), style: const TextStyle(color: KsColors.muted)),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final (i, photo) in _photos.indexed)
              Stack(
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(12),
                    child: Image.memory(
                      base64Decode(photo),
                      width: 96,
                      height: 96,
                      fit: BoxFit.cover,
                      errorBuilder: (_, _, _) => const SizedBox(width: 96, height: 96, child: Icon(Icons.image_outlined)),
                    ),
                  ),
                  if (editable)
                    Positioned(
                      right: 0,
                      top: 0,
                      child: IconButton.filledTonal(
                        tooltip: s.t('photo_remove'),
                        iconSize: 18,
                        icon: const Icon(Icons.close),
                        onPressed: () => setState(() => _photos.removeAt(i)),
                      ),
                    ),
                ],
              ),
          ],
        ),
        if (editable)
          if (_photos.length < _maxPhotos)
            OutlinedButton.icon(
              style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44)),
              icon: const Icon(Icons.add_a_photo_outlined),
              label: Text(s.t('photos_btn', {'n': _photos.length})),
              onPressed: _addPhoto,
            )
          else
            Text(s.t('photos_full'), style: const TextStyle(color: KsColors.muted)),
      ],
    );
  }

  @override
  void initState() {
    super.initState();
    _useFarmPlace();
  }

  /// Starts the harvest's place at the farm's place from My farm, if one is saved.
  Future<void> _useFarmPlace() async {
    try {
      final farm = await context.read<AppState>().api.getMap('/api/me/farm');
      if (!mounted || farm['latitude'] == null || _lat.text.isNotEmpty) return;
      setState(() {
        _lat.text = '${farm['latitude']}';
        _lon.text = '${farm['longitude']}';
      });
    } catch (_) {
      // no farm saved yet: the farmer picks the place on the map
    }
  }

  void _review() {
    final s = context.read<AppState>();
    final qty = double.tryParse(_qty.text.trim());
    final price = double.tryParse(_price.text.trim());
    final lat = double.tryParse(_lat.text.trim());
    final lon = double.tryParse(_lon.text.trim());
    if (qty == null || qty <= 0 || price == null || price <= 0 || _district.text.trim().isEmpty) {
      setState(() => _error = s.t('field_required'));
      return;
    }
    if (_addLocation && (lat == null || lon == null)) {
      setState(() => _error = s.t('field_required'));
      return;
    }
    String? opt(TextEditingController c) => c.text.trim().isEmpty ? null : c.text.trim();
    setState(() {
      _error = null;
      _draft = {
        'crop': _crop,
        'variety': opt(_variety),
        'quantity': double.parse(qty.toStringAsFixed(2)),
        'unit': _unit,
        'price_per_unit': double.parse(price.toStringAsFixed(2)),
        'ready_date': isoDate(_ready),
        'district': _district.text.trim(),
        'municipality': opt(_municipality),
        'notes': opt(_notes),
        'latitude': _addLocation ? double.parse(lat!.toStringAsFixed(6)) : null,
        'longitude': _addLocation ? double.parse(lon!.toStringAsFixed(6)) : null,
        'share_exact_location': _addLocation && _shareExact,
      };
    });
  }

  Future<void> _save(bool publish) async {
    final s = context.read<AppState>();
    setState(() => _busy = true);
    try {
      final result =
          await s.api.post('/api/listings', {..._draft!, 'publish': publish, 'photos': _photos})
              as Map<String, dynamic>;
      if (!mounted) return;
      showDone(context, s.t('listing_saved', {'status': s.tOr('status_${result['status']}', '${result['status']}')}));
      closeScreen(context);
    } catch (e) {
      if (mounted) setState(() => _error = errorText(s, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final draft = _draft;
    if (draft != null) {
      final unit = s.unitLabel(draft['unit'] as String);
      final where = draft['latitude'] == null
          ? s.t('loc_none')
          : s.t(draft['share_exact_location'] == true ? 'loc_exact_shared' : 'loc_approx_shared');
      return KsPage(
        title: s.t('listing_review_title'),
        body: KsBody(
          maxWidth: 640,
          children: [
            Text(s.t('listing_review_sub'), style: const TextStyle(color: KsColors.muted)),
            KsCard(
              children: [
                KsTitleRow(leading: CropBadge(draft['crop'] as String), title: cropTitle(s, draft)),
                KsRows([
                  (s.t('lbl_available'), '${formatNumber(draft['quantity'] as double)} $unit'),
                  (s.t('lbl_price'), '${money(s, draft['price_per_unit'])} / $unit'),
                  (s.t('lbl_ready'), '${draft['ready_date']}'),
                  (s.t('lbl_location'), place(draft)),
                  ('${s.t('lbl_location')} (GPS)', where),
                ]),
              ],
            ),
            _photoSection(s, editable: true),
            if (_photos.isEmpty) KsNote(s.t('new_photos_needed'), kind: KsKind.amber),
            FilledButton(
              onPressed: _busy || _photos.isEmpty ? null : () => _save(true),
              child: Text(s.t('listing_publish')),
            ),
            OutlinedButton(onPressed: _busy ? null : () => _save(false), child: Text(s.t('listing_draft_btn'))),
            OutlinedButton(
              onPressed: _busy ? null : () => setState(() => _draft = null),
              child: Text(s.t('listing_edit_btn')),
            ),
            if (_error != null) Text(_error!, style: const TextStyle(color: KsColors.red)),
          ],
        ),
      );
    }
    return KsPage(
      title: s.t('new_listing_title'),
      body: KsBody(
        maxWidth: 640,
        children: [
          KsDropdown<String>(
            label: s.t('f_crop'),
            value: _crop,
            items: crops,
            itemLabel: (c) => cropName(s, c),
            onChanged: (c) => _crop = c,
          ),
          TextField(
            controller: _variety,
            maxLength: 60,
            decoration: InputDecoration(labelText: s.t('f_variety')),
          ),
          KsPair(
            KsNumberField(controller: _qty, label: s.t('f_quantity')),
            KsDropdown<String>(
              label: s.t('f_unit'),
              value: _unit,
              items: listingUnits,
              itemLabel: s.unitLabel,
              onChanged: (u) => _unit = u,
            ),
          ),
          KsNumberField(controller: _price, label: s.t('f_price')),
          KsDateField(
            label: s.t('f_ready'),
            value: _ready,
            first: DateTime.now(),
            onChanged: (d) => setState(() => _ready = d ?? _ready),
          ),
          KsPair(
            DistrictChoice(controller: _district, label: s.t('f_district')),
            TextField(
              controller: _municipality,
              decoration: InputDecoration(labelText: s.t('f_municipality')),
            ),
          ),
          TextField(
            controller: _notes,
            maxLength: 300,
            maxLines: 3,
            decoration: InputDecoration(labelText: s.t('f_notes')),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: _addLocation,
            title: Text(s.t('f_add_location')),
            onChanged: (v) => setState(() => _addLocation = v),
          ),
          if (_addLocation) ...[
            Text(s.t('loc_help'), style: const TextStyle(color: KsColors.muted)),
            PlaceField(lat: _lat, lon: _lon, onChanged: () => setState(() {})),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              value: _shareExact,
              title: Text(s.t('f_share_exact')),
              onChanged: (v) => setState(() => _shareExact = v),
            ),
          ],
          _photoSection(s, editable: true),
          if (_error != null) Text(_error!, style: const TextStyle(color: KsColors.red)),
          FilledButton(onPressed: _review, child: Text(s.t('listing_review_btn'))),
        ],
      ),
    );
  }
}
