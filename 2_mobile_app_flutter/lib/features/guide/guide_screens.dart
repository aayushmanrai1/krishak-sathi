import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../i18n/numbers.dart';
import '../../navigation/screens.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ks_widgets.dart';
import '../../widgets/photo_pick.dart';
import '../../widgets/ui.dart';
import '../../widgets/veg_art.dart';
import '../inputs/input_screens.dart';
import '../listings/listing_widgets.dart';
import 'zone_guide.dart';

/// Guide tab: crop guidance, input calculator, input shops, crop problem report, leaf scan.
/// Guidance numbers come ONLY from what an admin saved from a verified source.
/// Status: Implemented (24 Nov 2026).

const durations = ['days_1_2', 'days_3_7', 'weeks_1_2', 'weeks_over_2'];

class GuideHomeScreen extends StatelessWidget {
  const GuideHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    Widget tile(String key, IconData icon, String screen, Color colour) =>
        KsActionTile(label: s.t(key), icon: icon, colour: colour, onTap: () => openScreen(context, screen));
    return KsPage(
      title: s.t('guide_title'),
      refresh: true,
      body: ZoneLoad(
        builder: (context, farm, page, reload) => KsBody(
          children: [
            Text(s.t('guide_sub'), style: const TextStyle(color: KsColors.muted)),
            if (s.role == 'farmer') ZoneBanner(farm: farm, onChanged: reload),
            FilledButton.icon(
              icon: const Icon(Icons.photo_camera_rounded),
              label: Text(s.t('scan_title')),
              onPressed: () => openScreen(context, 'scan'),
            ),
            PlantNow(page: page),
            KsActionGrid(
              children: [
                tile('guide_pick', Icons.menu_book_rounded, 'guide_pick', KsColors.green),
                tile('guide_calc', Icons.calculate_rounded, 'calculator', KsColors.blue),
                tile('guide_shops', Icons.storefront_rounded, 'input_shops', const Color(0xFFC77A1A)),
                tile('inp_my_btn', Icons.receipt_long_rounded, 'input_requests', const Color(0xFF8A5CC2)),
                tile('guide_report', Icons.healing_rounded, 'report', KsColors.red),
                tile('guide_my_reports', Icons.list_alt_rounded, 'my_reports', KsColors.muted),
                tile('farm_btn', Icons.terrain_rounded, 'my_farm', KsColors.forest),
              ],
            ),
            KsNote(s.t('guide_safety'), title: s.t('guide_safety_title')),
          ],
        ),
      ),
    );
  }
}

class InputShopsScreen extends StatefulWidget {
  const InputShopsScreen({super.key});

  @override
  State<InputShopsScreen> createState() => _InputShopsScreenState();
}

class _InputShopsScreenState extends State<InputShopsScreen> {
  final _q = TextEditingController();
  final _district = TextEditingController();
  int _round = 0;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('guide_shops'),
      body: KsBody(
        children: [
          Text(s.t('shops_sub'), style: const TextStyle(color: KsColors.muted)),
          if (s.role == 'farmer')
            OutlinedButton.icon(
              icon: const Icon(Icons.receipt_long_rounded),
              label: Text(s.t('inp_my_btn')),
              onPressed: () => openScreen(context, 'input_requests'),
            ),
          if (s.role == 'farmer' && s.inputDraft != null)
            Container(
              padding: const EdgeInsets.fromLTRB(14, 10, 6, 10),
              decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(16)),
              child: Row(
                children: [
                  const Icon(Icons.playlist_add_check_rounded, color: KsColors.green),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          s.t('calc2_draft_ready'),
                          style: const TextStyle(fontWeight: FontWeight.w700, color: KsColors.forest),
                        ),
                        Text(
                          [
                            for (final i in s.inputDraft!)
                              '${i['name']} ${formatNumber(asDouble(i['quantity']))} ${s.t('inp_unit_${i['unit']}')}',
                          ].join(' · '),
                          style: const TextStyle(color: KsColors.muted, fontSize: 12.5),
                        ),
                      ],
                    ),
                  ),
                  TextButton(onPressed: () => s.setInputDraft(null), child: Text(s.t('calc2_draft_clear'))),
                ],
              ),
            ),
          KsPair(
            TextField(
              controller: _q,
              decoration: InputDecoration(labelText: s.t('shops_search')),
              onSubmitted: (_) => setState(() => _round++),
            ),
            DistrictChoice(
              controller: _district,
              label: s.t('filter_district'),
              allowAll: true,
              onChanged: () => setState(() => _round++),
            ),
          ),
          KsLoad<Map<String, dynamic>>(
            key: ValueKey('ishops-$_round'),
            load: () =>
                s.api.getMap('/api/input-shops', query: {'q': _q.text.trim(), 'district': _district.text.trim()}),
            builder: (context, data, _) {
              final items = (data['items'] as List).cast<Map<String, dynamic>>();
              if (items.isEmpty) return KsNote(s.t('shops_none'), kind: KsKind.blue);
              return KsGrid(
                children: [
                  for (final sh in items)
                    KsCard(
                      children: [
                        KsTitleRow(
                          leading: Container(
                            width: 44,
                            height: 44,
                            decoration: BoxDecoration(color: KsColors.mint, borderRadius: BorderRadius.circular(13)),
                            child: const Icon(Icons.storefront_rounded, color: KsColors.green),
                          ),
                          title: '${sh['name']}',
                          chipText: s.t('shops_directory'),
                          status: 'draft',
                          sub: '${sh['products']}',
                        ),
                        Row(
                          children: [
                            const Icon(Icons.place_outlined, size: 18, color: KsColors.muted),
                            const SizedBox(width: 6),
                            Expanded(
                              child: Text(place(sh), style: const TextStyle(color: KsColors.muted)),
                            ),
                          ],
                        ),
                        if (sh['phone'] != null)
                          Row(
                            children: [
                              const Icon(Icons.phone_rounded, size: 18, color: KsColors.green),
                              const SizedBox(width: 8),
                              Expanded(child: SelectableText('${sh['phone']}')),
                            ],
                          ),
                        if (s.role == 'farmer')
                          FilledButton.icon(
                            icon: const Icon(Icons.add_shopping_cart_rounded),
                            label: Text(s.t('inp_request_btn')),
                            onPressed: () async {
                              final sent = await showInputRequestSheet(context, sh);
                              if (sent == true && context.mounted) openScreen(context, 'input_requests');
                            },
                          ),
                      ],
                    ),
                ],
              );
            },
          ),
          KsNote(s.t('shops_note'), title: s.t('shops_note_title')),
        ],
      ),
    );
  }
}

class ReportScreen extends StatefulWidget {
  const ReportScreen({super.key, this.crop});

  /// Crop to start with (from a crop guide or a scan result).
  final String? crop;

  @override
  State<ReportScreen> createState() => _ReportScreenState();
}

class _ReportScreenState extends State<ReportScreen> {
  late String _crop = crops.contains(widget.crop) ? widget.crop! : crops.first;
  String _duration = durations.first;
  final _symptoms = TextEditingController();
  final _district = TextEditingController();
  String? _photo;
  bool _busy = false;

  Future<void> _pickPhoto(ImageSource source) async {
    try {
      final b64 = await pickPhotoBase64(source);
      if (b64 != null) setState(() => _photo = b64);
    } on PhotoError {
      if (mounted) showFailed(context, ApiException(context.read<AppState>().t('photo_bad')));
    }
  }

  Future<void> _send() async {
    final s = context.read<AppState>();
    setState(() => _busy = true);
    try {
      final report =
          await s.api.post('/api/crop-reports', {
                'crop': _crop,
                'symptoms': _symptoms.text.trim(),
                'duration': _duration,
                'district': _district.text.trim().isEmpty ? null : _district.text.trim(),
              })
              as Map<String, dynamic>;
      if (_photo != null) await s.api.post('/api/crop-reports/${report['id']}/photo', {'image_b64': _photo});
      if (!mounted) return;
      showDone(context, s.t('report_sent'));
      setState(() {
        _symptoms.clear();
        _photo = null;
      });
    } on ApiException catch (e) {
      if (mounted) showFailed(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('guide_report'),
      body: KsBody(
        maxWidth: 640,
        children: [
          Text(s.t('report_sub'), style: const TextStyle(color: KsColors.muted)),
          KsDropdown<String>(
            label: s.t('f_crop'),
            value: _crop,
            items: crops,
            itemLabel: (c) => cropName(s, c),
            onChanged: (c) => _crop = c,
          ),
          TextField(
            controller: _symptoms,
            maxLength: 400,
            maxLines: 4,
            decoration: InputDecoration(labelText: s.t('report_symptoms')),
          ),
          KsDropdown<String>(
            label: s.t('report_duration'),
            value: _duration,
            items: durations,
            itemLabel: (d) => s.t('dur_$d'),
            onChanged: (d) => _duration = d,
          ),
          DistrictChoice(controller: _district, label: s.t('f_district')),
          Text(s.t('rep_photo'), style: const TextStyle(fontWeight: FontWeight.w700)),
          if (_photo != null)
            Row(
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(12),
                  child: Image.memory(base64Decode(_photo!), width: 96, height: 72, fit: BoxFit.cover),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(s.t('rep_photo_added'), style: const TextStyle(color: KsColors.green)),
                ),
                IconButton(
                  tooltip: s.t('photo_remove'),
                  icon: const Icon(Icons.close_rounded),
                  onPressed: () => setState(() => _photo = null),
                ),
              ],
            )
          else
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44)),
                  icon: const Icon(Icons.photo_camera_outlined),
                  label: Text(s.t('take_photo')),
                  onPressed: () => _pickPhoto(ImageSource.camera),
                ),
                OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(minimumSize: const Size(0, 44)),
                  icon: const Icon(Icons.photo_library_outlined),
                  label: Text(s.t('rep_photo_choose')),
                  onPressed: () => _pickPhoto(ImageSource.gallery),
                ),
              ],
            ),
          FilledButton(onPressed: _busy ? null : _send, child: Text(s.t('report_send'))),
          KsNote(s.t('report_note'), title: s.t('guide_safety_title')),
          OutlinedButton(onPressed: () => openScreen(context, 'my_reports'), child: Text(s.t('guide_my_reports'))),
        ],
      ),
    );
  }
}

/// "Area: Mid-hills · 1232 m" for a report (zone and height saved with it).
String reportZoneLine(AppState s, Map<String, dynamic> r) {
  if (r['zone'] == null) return '';
  return s.t('rep_zone_line', {
    'zone': s.t('zone_${r['zone']}'),
    'height': r['altitude_m'] == null ? '' : ' · ${r['altitude_m']} m',
  });
}

class MyReportsScreen extends StatelessWidget {
  const MyReportsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      refresh: true,
      title: s.t('guide_my_reports'),
      body: KsLoad<Map<String, dynamic>>(
        load: () => s.api.getMap('/api/crop-reports'),
        builder: (context, data, reload) {
          final items = (data['items'] as List).cast<Map<String, dynamic>>();
          return KsBody(
            onRefresh: reload,
            children: [
              if (items.isEmpty) KsNote(s.t('reports_none'), kind: KsKind.blue),
              KsGrid(
                maxColumns: 2,
                children: [
                  for (final r in items)
                    KsCard(
                      children: [
                        KsTitleRow(
                          leading: CropBadge('${r['crop']}'),
                          title: cropName(s, '${r['crop']}'),
                          chipText: s.tOr('rstatus_${r['status']}', '${r['status']}'),
                          status: '${r['status']}',
                          sub: s.tOr('dur_${r['duration']}', '${r['duration']}'),
                        ),
                        Text('${r['symptoms']}'),
                        if (r['zone'] != null)
                          Text(reportZoneLine(s, r), style: const TextStyle(color: KsColors.muted, fontSize: 12.5)),
                        if (r['photo_id'] != null) KsPhoto('${r['photo_id']}', size: 160),
                        if (r['admin_note'] != null)
                          KsNote('${r['admin_note']}', title: s.t('reports_admin_note'), kind: KsKind.blue),
                      ],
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

// ---------------------------------------------------------------- leaf scan

/// Scan a leaf. The camera is opened ONLY after the farmer taps "Allow camera" (the phone then asks too).
/// The photo is sent once and not stored; the answer is a hint, never a diagnosis.
class ScanScreen extends StatefulWidget {
  const ScanScreen({super.key});

  @override
  State<ScanScreen> createState() => _ScanScreenState();
}

class _ScanScreenState extends State<ScanScreen> {
  /// null until the crop list is known; then Tomato when a model knows it (tomato first, supervisor item 15, 3 Dec 2026).
  String? _crop;
  bool _cameraAllowed = false;
  bool _busy = false;
  Map<String, dynamic>? _result;
  String? _error;

  Future<void> _scan(ImageSource source) async {
    final s = context.read<AppState>();
    setState(() {
      _error = null;
      _result = null;
    });
    String? encoded;
    try {
      encoded = await pickPhotoBase64(source);
    } catch (_) {
      setState(() => _error = s.t('photo_bad'));
      return;
    }
    if (encoded == null) return;
    setState(() => _busy = true);
    try {
      final r = await s.api.post('/api/scan', {'image_b64': encoded, 'crop': (_crop ?? '').isEmpty ? null : _crop});
      setState(() => _result = (r as Map).cast<String, dynamic>());
    } catch (e) {
      setState(() => _error = errorText(s, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('scan_title'),
      body: KsLoad<Map<String, dynamic>>(
        load: () => s.api.getMap('/api/scan/status'),
        builder: (context, status, _) {
          if (status['ready'] != true) {
            return KsBody(children: [KsNote(s.t('scan_not_ready'), kind: KsKind.blue)]);
          }
          final supported = (status['crops'] as List).cast<String>();
          // Tomato only (student narrowed the scan to tomato, 8 Dec 2026): other crops and "I do not know"
          // are not offered, because the scanner gives a tomato answer for any plant.
          if (!supported.contains('tomato')) {
            return KsBody(children: [KsNote(s.t('scan_not_ready'), kind: KsKind.blue)]);
          }
          _crop = 'tomato';
          return KsBody(
            maxWidth: 760,
            children: [
              Text(s.t('scan_sub'), style: const TextStyle(color: KsColors.muted)),
              KsNote(s.t('scan_limit'), title: s.t('scan_limit_title'), kind: KsKind.amber),
              KsDropdown<String>(
                label: s.t('scan_crop'),
                value: _crop!,
                items: const ['tomato'],
                itemLabel: (c) => s.tOr('scrop_$c', c),
                onChanged: (_) {},
              ),
              OutlinedButton.icon(
                icon: const Icon(Icons.photo_library_outlined),
                label: Text(s.t('scan_gallery')),
                onPressed: _busy ? null : () => _scan(ImageSource.gallery),
              ),
              if (!_cameraAllowed)
                KsCard(
                  children: [
                    Text(s.t('scan_consent_title'), style: const TextStyle(fontWeight: FontWeight.w700)),
                    for (final k in ['scan_consent_app_1', 'scan_consent_2', 'scan_consent_3', 'scan_consent_4'])
                      Text('• ${s.t(k)}'),
                    FilledButton(
                      onPressed: () => setState(() => _cameraAllowed = true),
                      child: Text(s.t('scan_allow_camera')),
                    ),
                  ],
                )
              else ...[
                FilledButton.icon(
                  icon: const Icon(Icons.photo_camera_outlined),
                  label: Text(s.t('scan_take')),
                  onPressed: _busy ? null : () => _scan(ImageSource.camera),
                ),
                TextButton(
                  onPressed: () => setState(() => _cameraAllowed = false),
                  child: Text(s.t('scan_camera_off')),
                ),
              ],
              if (_busy)
                Row(
                  children: [const CircularProgressIndicator(), const SizedBox(width: 12), Text(s.t('scan_working'))],
                ),
              if (_error != null) KsNote(_error!, kind: KsKind.red),
              if (_result != null) _ScanResult(data: _result!),
            ],
          );
        },
      ),
    );
  }
}

class _ScanResult extends StatelessWidget {
  const _ScanResult({required this.data});

  final Map<String, dynamic> data;

  String _condition(String name) {
    final t = name.replaceAll('_', ' ');
    return t.isEmpty ? t : t[0].toUpperCase() + t.substring(1);
  }

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final verdict = '${data['verdict']}';
    final note =
        {'likely': 'scan_v_likely', 'unsure': 'scan_v_unsure', 'not_sure': 'scan_v_not_sure'}[verdict] ??
        'scan_v_not_sure';
    final guesses = (data['predictions'] as List).cast<Map<String, dynamic>>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: KsBody.spacedList([
        KsNote(s.t(note), title: s.t('scan_result'), kind: verdict == 'likely' ? KsKind.green : KsKind.amber),
        for (final g in guesses)
          KsCard(
            children: [
              KsTitleRow(
                leading: CropBadge('${g['crop']}'),
                title: '${s.tOr('scrop_${g['crop']}', '${g['crop']}')} · ${_condition('${g['condition']}')}',
                chipText: g['healthy'] == true ? s.t('scan_healthy') : null,
                status: g['healthy'] == true ? 'active' : 'pending',
                sub: '${(asDouble(g['confidence']) * 100).round()}%',
              ),
              LinearProgressIndicator(
                value: asDouble(g['confidence']).clamp(0, 1),
                minHeight: 6,
                borderRadius: BorderRadius.circular(4),
              ),
              // What the Krishi Diary says about this one (2 Dec 2026; only where the book has advice).
              if (g['book_key'] != null)
                Align(
                  alignment: Alignment.centerLeft,
                  child: TextButton.icon(
                    icon: const Icon(Icons.menu_book_rounded, size: 18),
                    label: Text(s.t('pb_scan_book')),
                    onPressed: () => openScreen(context, 'problem', params: {'id': '${g['book_key']}'}),
                  ),
                )
              else if (g['healthy'] != true)
                Text(s.t('pb_scan_no_book'), style: const TextStyle(color: KsColors.muted, fontSize: 13)),
            ],
          ),
        if (data['test_accuracy'] != null)
          Text(
            // the all-crops model's number is from lab photos; the tomato model's from places it never saw (3 Dec 2026)
            s.t(data['model'] == 'crop_scan' ? 'scan_accuracy_lab' : 'scan_accuracy', {
              'pct': (asDouble(data['test_accuracy']) * 100).round(),
            }),
            style: const TextStyle(color: KsColors.muted),
          ),
        KsNote(s.t('scan_not_diagnosis'), title: s.t('scan_not_diagnosis_title')),
        Builder(
          builder: (context) {
            // Next steps (25 Nov 2026): read the guide for the crop, or ask an expert with a report.
            final crop = guesses.isEmpty ? null : '${guesses.first['crop']}';
            return Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                if (crop != null && crops.contains(crop))
                  OutlinedButton.icon(
                    icon: const Icon(Icons.menu_book_rounded),
                    label: Text(s.t('guide_open')),
                    onPressed: () => openScreen(context, 'guide_detail', params: {'crop': crop}),
                  ),
                FilledButton.icon(
                  icon: const Icon(Icons.healing_rounded),
                  label: Text(s.t('gz_report_btn')),
                  onPressed: () =>
                      openScreen(context, 'report', params: {if (crop != null && crops.contains(crop)) 'crop': crop}),
                ),
              ],
            );
          },
        ),
      ]),
    );
  }
}
