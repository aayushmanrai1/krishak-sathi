import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../navigation/screens.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import '../../widgets/ui.dart';

/// Admin "More" tab: the less-used admin screens and the profile, in groups (views_admin.more).
/// Status: Implemented. Shown as tiles since 25 Nov 2026; grouped on 4 Dec 2026 (the student found it hard to find
/// things): the lists to act on moved to the "To do" tab, and the farmer views are named "as farmers see it" so they
/// are not mixed up with the admin pages that change them.
class AdminMoreScreen extends StatelessWidget {
  const AdminMoreScreen({super.key});

  static const _groups = [
    (
      'adm_more_sec_info', // what the admin keeps up to date for farmers
      [
        ('guidance', 'adm_more_guidance', Icons.menu_book_rounded, KsColors.green),
        ('shops', 'adm_more_shops', Icons.storefront_rounded, Color(0xFFC77A1A)),
      ],
    ),
    (
      'adm_more_sec_preview', // read only, as a farmer sees it
      [
        ('guide_pick', 'adm_more_view_guide', Icons.eco_rounded, KsColors.green),
        ('input_shops', 'adm_more_view_shops', Icons.store_mall_directory_rounded, Color(0xFF8A5CC2)),
        ('map', 'map_title', Icons.map_rounded, KsColors.blue),
      ],
    ),
    (
      'adm_more_sec_records',
      [
        ('activity', 'adm_more_activity', Icons.history_rounded, KsColors.muted),
        ('profile', 'tab_profile', Icons.person_rounded, KsColors.green),
      ],
    ),
  ];

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return KsPage(
      title: s.t('adm_more_title'),
      body: KsBody(
        children: [
          for (final (title, links) in _groups) ...[
            KsSection(s.t(title)),
            KsActionGrid(
              children: [
                for (final (screen, label, icon, colour) in links)
                  KsActionTile(label: s.t(label), icon: icon, colour: colour, onTap: () => openScreen(context, screen)),
              ],
            ),
          ],
        ],
      ),
    );
  }
}
