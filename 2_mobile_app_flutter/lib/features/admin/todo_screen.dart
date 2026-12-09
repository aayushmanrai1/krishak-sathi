import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../state/app_state.dart';
import '../../widgets/common.dart';
import '../inputs/input_screens.dart';
import 'admin_screens.dart';
import 'complaints_screen.dart';

/// Admin "To do" tab: everything the admin has to act on, in one place (4 Dec 2026, the student found the admin menus
/// hard to find their way in). Before, crop problem reports were the "Reports" tab while complaints, problem orders
/// and input requests sat among ten tiles under More. Each tab shows the existing page unchanged.
/// Status: Implemented 4 Dec 2026 (navigation only; no new feature).
class AdminTodoScreen extends StatelessWidget {
  const AdminTodoScreen({super.key, this.show});

  /// Which list to open first: orders, complaints, crops or inputs (from the Home tiles and notes). An order filter
  /// (disputed, unconfirmed, unpaid, accepted) opens the orders list with that filter chosen.
  final String? show;

  static const lists = ['orders', 'complaints', 'crops', 'inputs'];
  static const orderIssues = ['disputed', 'unconfirmed', 'unpaid', 'accepted'];

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final issue = orderIssues.contains(show) ? show! : 'disputed';
    final list = orderIssues.contains(show) ? 'orders' : show ?? '';
    return KsTabbedScreen(
      title: s.t('adm_todo_title'),
      initial: lists.indexOf(list).clamp(0, lists.length - 1),
      tabs: [
        (s.t('adm_todo_orders'), AdminMonitorScreen(key: ValueKey('orders-$issue'), issue: issue)),
        (s.t('adm_todo_complaints'), const AdminComplaintsScreen()),
        (s.t('adm_todo_crops'), const AdminReportsScreen()),
        (s.t('adm_todo_inputs'), const AdminInputRequestsScreen()),
      ],
    );
  }
}
