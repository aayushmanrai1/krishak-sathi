import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../api/api_client.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/ui.dart';
import 'call_media.dart';

/// Calls inside the app between the farmer and the buyer of an order.
/// Status: Proposed (3-4 Dec 2026, the student's request; needs supervisor approval). Implemented.
///
/// "Call in the app" sits next to the phone's own Call button, which stays (it needs no internet). The voice goes
/// straight between the two phones (WebRTC, call_media.dart); the backend (app/routers/calls.py) only passes on the
/// set-up and keeps who called whom and when. Nothing is recorded.
/// Limits, said honestly on the screen and in the docs:
///   * no push notification: the other person's app must be open to ring (it checks every few seconds);
///   * without a relay (TURN) server, calls usually connect only on the same Wi-Fi;
///   * in a browser the microphone works only over https (the phone test link) or on this computer.

enum CallPhase {
  idle,
  starting,
  outgoing,
  incoming,
  connecting,
  connected,
  ended,
}

class CallController extends ChangeNotifier {
  CallController(this.api, {required this.enabled}) {
    if (enabled) {
      _incomingTimer = Timer.periodic(pollIncoming, (_) => _checkIncoming());
    }
  }

  /// How often an open app asks "is anyone calling me?", and how often a call checks in. Shorter in tests.
  static Duration pollIncoming = const Duration(seconds: 4);
  static Duration pollCall = const Duration(seconds: 2);
  static Duration showEndedFor = const Duration(seconds: 3);

  /// After the call is picked up, the phones have this long to reach each other; otherwise the call ends with
  /// "could not connect" (usually different networks and no relay server).
  static Duration connectWithin = const Duration(seconds: 25);

  final ApiClient api;
  final bool enabled; // a farmer or a buyer is logged in

  CallPhase phase = CallPhase.idle;
  Map<String, dynamic>? call; // the backend's CallOut
  String otherName = '';
  String orderCode = '';
  String crop = '';
  String? endKey; // why it ended: a screen text key
  String? endDetail; // the backend's own message, when it refused
  bool muted = false;
  bool speaker = false;
  int talkSeconds = 0; // counted by a 1-second timer once the voice flows

  /// The call screen is folded into a bar at the top, so the app can be used during the call (4 Dec 2026).
  bool minimized = false;

  /// A browser would not play the other person's voice without a tap: the call screen shows a button for it.
  bool soundBlocked = false;

  CallMedia? _media;
  Timer? _incomingTimer, _callTimer, _clock, _closeTimer, _connectTimer;
  bool _answerApplied = false;
  bool _polling = false;
  int _failedPolls = 0;
  final _ignored = <String>{}; // incoming calls declined here
  List<Map<String, dynamic>>? _iceServers;
  bool _disposed = false;

  bool get busy => phase != CallPhase.idle;

  /// The call screen can be folded away while I call, connect or talk (not while it rings for me or has ended).
  bool get canMinimize => const [
    CallPhase.starting,
    CallPhase.outgoing,
    CallPhase.connecting,
    CallPhase.connected,
  ].contains(phase);

  void _changed() {
    if (!_disposed) notifyListeners();
  }

  Future<List<Map<String, dynamic>>> _ice() async {
    if (_iceServers != null) return _iceServers!;
    try {
      final cfg = await api.getMap('/api/calls/config');
      _iceServers = (cfg['ice_servers'] as List? ?? const []).map((s) {
        final m = Map<String, dynamic>.from(s as Map);
        m.removeWhere((_, v) => v == null);
        return m;
      }).toList();
    } catch (_) {
      _iceServers = const []; // same Wi-Fi still works without helpers
    }
    return _iceServers!;
  }

  // ------------------------------------------------------------------ someone calls me

  Future<void> _checkIncoming() async {
    if (busy || _polling || _disposed) return;
    _polling = true;
    try {
      final data = await api.getMap('/api/calls/incoming');
      final c = data['call'] as Map<String, dynamic>?;
      if (c != null && !busy && !_ignored.contains(c['id'])) {
        _take(c);
        phase = CallPhase.incoming;
        _startCallTimer();
        HapticFeedback.vibrate();
        _changed();
      }
    } catch (_) {
      // offline for a moment: try again at the next check
    } finally {
      _polling = false;
    }
  }

  void _take(Map<String, dynamic> c) {
    call = c;
    otherName = '${c['other_name'] ?? ''}';
    orderCode = '${c['order_code'] ?? ''}';
    crop = '${c['crop'] ?? ''}';
    endKey = null;
    endDetail = null;
    muted = false;
    speaker = false;
    talkSeconds = 0;
    minimized = false;
    soundBlocked = false;
    _answerApplied = false;
    _failedPolls = 0;
  }

  Future<void> answer() async {
    final c = call;
    if (phase != CallPhase.incoming || c == null) return;
    phase = CallPhase.connecting;
    _watchConnect();
    _changed();
    try {
      final media = _media = createCallMedia()..onState = _onMedia;
      final sdp = await media.answerOffer('${c['sdp']}', await _ice());
      final out = await api.post('/api/calls/${c['id']}/answer', {'sdp': sdp});
      if (out is Map<String, dynamic>) call = {...c, ...out};
    } on CallMediaException catch (e) {
      await _send('decline');
      _finish(e.key);
    } on ApiException catch (e) {
      _finish('call_not_connected', e.message);
    } catch (e) {
      debugPrint(
        'In-app call: answering failed: $e',
      ); // shows in the browser console; never the call set-up text
      await _send('decline');
      _finish('call_failed');
    }
  }

  Future<void> decline() async {
    final c = call;
    if (c == null) return;
    _ignored.add('${c['id']}');
    await _send('decline');
    _reset();
  }

  // ------------------------------------------------------------------ I call

  Future<void> startCall({
    required String orderId,
    required String otherName,
    required String orderCode,
    required String crop,
  }) async {
    if (busy) return;
    _take({'other_name': otherName, 'order_code': orderCode, 'crop': crop});
    phase = CallPhase.starting;
    _changed();
    try {
      final media = _media = createCallMedia()..onState = _onMedia;
      final sdp = await media.createOffer(await _ice());
      if (phase != CallPhase.starting) {
        return; // hung up while the microphone was opening
      }
      final out = await api.post('/api/orders/$orderId/calls', {'sdp': sdp});
      call = Map<String, dynamic>.from(out as Map);
      phase = CallPhase.outgoing;
      _startCallTimer();
      _changed();
    } on CallMediaException catch (e) {
      _finish(e.key);
    } on ApiException catch (e) {
      _finish('call_not_connected', e.message);
    } catch (e) {
      debugPrint('In-app call: starting failed: $e');
      _finish('call_failed');
    }
  }

  // ------------------------------------------------------------------ during the call

  void _startCallTimer() {
    _callTimer?.cancel();
    _callTimer = Timer.periodic(pollCall, (_) => _checkCall());
  }

  Future<void> _checkCall() async {
    final c = call;
    if (c == null || c['id'] == null || _polling || _disposed) return;
    _polling = true;
    try {
      final now = await api.getMap('/api/calls/${c['id']}');
      _failedPolls = 0;
      call = {...c, ...now};
      final status = '${now['status']}';
      final mine = now['i_am_caller'] == true;
      if (status == 'answered') {
        if (mine && !_answerApplied && now['sdp'] != null) {
          _answerApplied = true;
          if (phase == CallPhase.outgoing) phase = CallPhase.connecting;
          _watchConnect();
          _changed();
          await _media?.acceptAnswer('${now['sdp']}');
        }
      } else if (status != 'ringing') {
        _finish(_endKeyFor(status, mine));
      } else if (phase == CallPhase.incoming) {
        HapticFeedback.vibrate(); // keeps buzzing while it rings (a phone app; a browser has no vibration)
      }
    } catch (_) {
      // a few missed checks are fine; after about 20 seconds without the server the call is treated as lost
      if (++_failedPolls * pollCall.inMilliseconds > 20000) {
        _finish('call_lost');
      }
    } finally {
      _polling = false;
    }
  }

  void _watchConnect() {
    _connectTimer?.cancel();
    _connectTimer = Timer(connectWithin, () {
      if (phase == CallPhase.connecting) hangUp(key: 'call_failed');
    });
  }

  String _endKeyFor(String status, bool iAmCaller) {
    switch (status) {
      case 'declined':
        return iAmCaller ? 'call_declined' : 'call_ended';
      case 'missed':
        return iAmCaller ? 'call_no_answer' : 'call_missed_in';
      case 'cancelled':
        return iAmCaller ? 'call_ended' : 'call_missed_in';
      case 'lost':
        return 'call_lost';
      default:
        return 'call_ended';
    }
  }

  void _onMedia(String state) {
    if (_disposed) return;
    if (state == 'connected' &&
        phase != CallPhase.connected &&
        phase != CallPhase.ended) {
      phase = CallPhase.connected;
      talkSeconds = 0;
      _clock?.cancel();
      _clock = Timer.periodic(const Duration(seconds: 1), (_) {
        talkSeconds++;
        _changed();
      });
      _changed();
    } else if (state == 'failed' && phase != CallPhase.ended) {
      hangUp(key: 'call_failed');
    } else if (state == 'sound_blocked' && phase != CallPhase.ended) {
      soundBlocked = true;
      minimized =
          false; // the "tap here to hear" button is on the full call screen
      _changed();
    }
  }

  /// From a tap: browsers allow sound to start inside a tap.
  Future<void> tapForSound() async {
    final ok = await _media?.resumeSound() ?? true;
    soundBlocked = !ok;
    _changed();
  }

  void minimize() {
    if (!canMinimize) return;
    minimized = true;
    _changed();
  }

  void expand() {
    minimized = false;
    _changed();
  }

  Future<void> toggleMute() async {
    muted = !muted;
    await _media?.setMuted(muted);
    _changed();
  }

  Future<void> toggleSpeaker() async {
    speaker = !speaker;
    await _media?.setSpeaker(speaker);
    _changed();
  }

  Future<void> hangUp({String key = 'call_ended'}) async {
    if (phase == CallPhase.idle || phase == CallPhase.ended) return;
    if (phase == CallPhase.starting) {
      _finish(key); // nothing reached the server yet
      return;
    }
    await _send('end');
    _finish(key);
  }

  Future<void> _send(String action) async {
    final id = call?['id'];
    if (id == null) return;
    try {
      await api.post('/api/calls/$id/$action');
    } catch (_) {
      // the server ends a silent call by itself after about 20 seconds
    }
  }

  void _finish(String key, [String? detail]) {
    if (_disposed) return;
    _callTimer?.cancel();
    _clock?.cancel();
    _connectTimer?.cancel();
    _media?.close();
    _media = null;
    phase = CallPhase.ended;
    endKey = key;
    endDetail = detail;
    _changed();
    _closeTimer?.cancel();
    _closeTimer = Timer(showEndedFor, _reset);
  }

  /// Close the "call ended" panel now.
  void close() => _reset();

  void _reset() {
    _callTimer?.cancel();
    _clock?.cancel();
    minimized = false;
    _closeTimer?.cancel();
    _connectTimer?.cancel();
    _media?.close();
    _media = null;
    phase = CallPhase.idle;
    call = null;
    _changed();
  }

  String elapsed() {
    final s = talkSeconds;
    return '${(s ~/ 60).toString().padLeft(2, '0')}:${(s % 60).toString().padLeft(2, '0')}';
  }

  @override
  void dispose() {
    // logged out or the app closed during a call: tell the other side (best effort)
    if (phase != CallPhase.idle &&
        phase != CallPhase.ended &&
        call?['id'] != null) {
      final action = phase == CallPhase.incoming ? 'decline' : 'end';
      api.post('/api/calls/${call!['id']}/$action').catchError((_) => null);
    }
    _disposed = true;
    _incomingTimer?.cancel();
    _callTimer?.cancel();
    _clock?.cancel();
    _closeTimer?.cancel();
    _connectTimer?.cancel();
    _media?.close();
    super.dispose();
  }
}

/// Finds the call controller from any screen (null before login or for the admin).
class CallScope extends InheritedNotifier<CallController> {
  const CallScope({
    super.key,
    required CallController controller,
    required super.child,
  }) : super(notifier: controller);

  static CallController? of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<CallScope>()?.notifier;
}

/// Wraps the logged-in app (lib/main.dart): listens for calls and shows the call screen on top of everything.
class CallLayer extends StatefulWidget {
  const CallLayer({super.key, required this.child});

  final Widget child;

  @override
  State<CallLayer> createState() => _CallLayerState();
}

class _CallLayerState extends State<CallLayer> {
  CallController? _controller;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_controller == null) {
      final s = context.read<AppState>();
      final role = s.loggedIn ? s.user?.role : null;
      _controller = CallController(
        s.api,
        enabled: role == 'farmer' || role == 'buyer',
      );
    }
  }

  @override
  void dispose() {
    _controller?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final controller = _controller!;
    final media = MediaQuery.of(context);
    return CallScope(
      controller: controller,
      child: ListenableBuilder(
        listenable: controller,
        builder: (context, _) {
          // Minimized: a slim bar on top and the app below it. The tree keeps the same shape either way, so the app's
          // pages are not rebuilt when the call screen folds or opens.
          final bar = controller.busy && controller.minimized;
          return Column(
            children: [
              bar ? _CallBar(controller) : const SizedBox.shrink(),
              Expanded(
                child: MediaQuery(
                  data: bar ? media.removePadding(removeTop: true) : media,
                  child: Stack(
                    children: [
                      widget.child,
                      if (controller.busy && !controller.minimized)
                        Positioned.fill(
                          child: _SwipeDown(
                            c: controller,
                            child: _CallPanel(controller),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}

/// The status line of a call: what is happening, or the talk time.
String _statusText(AppState s, CallController c) => switch (c.phase) {
  CallPhase.starting => s.t('call_starting'),
  CallPhase.outgoing => s.t('call_calling'),
  CallPhase.incoming => s.t('call_incoming'),
  CallPhase.connecting => s.t('call_connecting'),
  CallPhase.connected => c.elapsed(),
  CallPhase.ended => s.t(c.endKey ?? 'call_ended'),
  CallPhase.idle => '',
};

/// The folded call: name, status or talk time, and End. A tap opens the full call screen again.
class _CallBar extends StatelessWidget {
  const _CallBar(this.c);

  final CallController c;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    return Material(
      color: KsColors.forest,
      child: SafeArea(
        bottom: false,
        child: InkWell(
          key: const ValueKey('call-bar'),
          onTap: c.expand,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 6, 8, 6),
            child: Row(
              children: [
                const Icon(
                  Icons.wifi_calling_3_rounded,
                  color: Colors.white,
                  size: 22,
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${c.otherName} · ${_statusText(s, c)}',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: Colors.white,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Text(
                        s.t('call_bar_open'),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: Colors.white70,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ),
                if (c.phase != CallPhase.ended)
                  Semantics(
                    label: s.t('call_end'),
                    button: true,
                    child: IconButton(
                      key: const ValueKey('call-bar-end'),
                      style: IconButton.styleFrom(
                        backgroundColor: KsColors.red,
                      ),
                      icon: const Icon(
                        Icons.call_end_rounded,
                        color: Colors.white,
                      ),
                      onPressed: c.hangUp,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Swiping the call screen down folds it into the bar, like the Minimize arrow (the student's request, 4 Dec 2026).
/// When the screen scrolls (a small phone), pulling down at its top does the same.
class _SwipeDown extends StatefulWidget {
  const _SwipeDown({required this.c, required this.child});

  final CallController c;
  final Widget child;

  @override
  State<_SwipeDown> createState() => _SwipeDownState();
}

class _SwipeDownState extends State<_SwipeDown> {
  static const _enough = 80.0; // pixels pulled down
  double _pulled = 0;

  void _pull(double dy) {
    if (!widget.c.canMinimize) return;
    _pulled = (_pulled + dy).clamp(0, double.infinity);
    if (_pulled > _enough) {
      _pulled = 0;
      widget.c.minimize();
    }
  }

  @override
  Widget build(BuildContext context) {
    return NotificationListener<ScrollNotification>(
      onNotification: (n) {
        if (n is OverscrollNotification &&
            n.dragDetails != null &&
            n.overscroll < 0) {
          _pull(-n.overscroll);
        }
        if (n is ScrollUpdateNotification &&
            n.dragDetails != null &&
            n.metrics.pixels < n.metrics.minScrollExtent) {
          _pull(-(n.scrollDelta ?? 0)); // iPhone-style bounce past the top
        }
        if (n is ScrollEndNotification) _pulled = 0;
        return false;
      },
      child: GestureDetector(
        onVerticalDragStart: (_) => _pulled = 0,
        onVerticalDragUpdate: (d) => _pull(d.delta.dy),
        onVerticalDragEnd: (d) {
          if ((d.primaryVelocity ?? 0) > 700 && widget.c.canMinimize) {
            widget.c.minimize(); // a quick flick down
          }
          _pulled = 0;
        },
        child: widget.child,
      ),
    );
  }
}

/// The full-screen call view.
class _CallPanel extends StatelessWidget {
  const _CallPanel(this.c);

  final CallController c;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final initials = c.otherName
        .trim()
        .split(RegExp(r'\s+'))
        .where((w) => w.isNotEmpty)
        .take(2)
        .map((w) => w[0])
        .join();
    final status = _statusText(s, c);
    const white = TextStyle(color: Colors.white);
    return Material(
      color: KsColors.forest,
      child: SafeArea(
        // On a small phone the screen scrolls instead of pushing the buttons off the bottom.
        child: LayoutBuilder(
          builder: (context, box) => SingleChildScrollView(
            child: ConstrainedBox(
              constraints: BoxConstraints(minHeight: box.maxHeight),
              child: IntrinsicHeight(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(24, 20, 24, 28),
                  child: Column(
                    children: [
                      Row(
                        children: [
                          SizedBox(
                            width: 48,
                            // no tooltips here: the call layer sits above the app's Navigator, which tooltips need
                            child: c.canMinimize
                                ? Semantics(
                                    label: s.t('call_minimize'),
                                    button: true,
                                    child: IconButton(
                                      key: const ValueKey('call-minimize'),
                                      icon: const Icon(
                                        Icons.keyboard_arrow_down_rounded,
                                        color: Colors.white,
                                        size: 30,
                                      ),
                                      onPressed: c.minimize,
                                    ),
                                  )
                                : null,
                          ),
                          Expanded(
                            child: Row(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                const Icon(
                                  Icons.lock_outline_rounded,
                                  size: 16,
                                  color: Colors.white70,
                                ),
                                const SizedBox(width: 6),
                                Flexible(
                                  child: Text(
                                    s.t('call_title'),
                                    textAlign: TextAlign.center,
                                    style: const TextStyle(
                                      color: Colors.white70,
                                      fontSize: 13,
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: 48),
                        ],
                      ),
                      const Spacer(),
                      // the initials circle only decorates: a short phone screen leaves it out, so End stays on screen
                      if (box.maxHeight >= 600) ...[
                        CircleAvatar(
                          radius: 52,
                          backgroundColor: KsColors.leaf,
                          child: Text(
                            initials.toUpperCase(),
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 34,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                        const SizedBox(height: 18),
                      ],
                      Text(
                        c.otherName,
                        textAlign: TextAlign.center,
                        style: white.copyWith(
                          fontSize: 26,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        s.t('call_about', {
                          'code': c.orderCode,
                          'crop': c.crop.isEmpty ? '' : cropName(s, c.crop),
                        }),
                        textAlign: TextAlign.center,
                        style: const TextStyle(color: Colors.white70),
                      ),
                      const SizedBox(height: 22),
                      Text(
                        status,
                        key: const ValueKey('call-status'),
                        textAlign: TextAlign.center,
                        style: white.copyWith(
                          fontSize: 18,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      if (c.soundBlocked && c.phase != CallPhase.ended) ...[
                        const SizedBox(height: 14),
                        FilledButton.icon(
                          key: const ValueKey('call-sound'),
                          style: FilledButton.styleFrom(
                            backgroundColor: Colors.white,
                            foregroundColor: KsColors.forest,
                          ),
                          icon: const Icon(Icons.volume_up_rounded),
                          label: Text(s.t('call_tap_sound')),
                          onPressed: c.tapForSound,
                        ),
                      ],
                      if (c.phase == CallPhase.ended &&
                          c.endDetail != null) ...[
                        const SizedBox(height: 8),
                        Text(
                          c.endDetail!,
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: Colors.white70),
                        ),
                      ],
                      const Spacer(),
                      if (c.phase == CallPhase.incoming)
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                          children: [
                            _RoundButton(
                              key: const ValueKey('call-decline'),
                              icon: Icons.call_end_rounded,
                              label: s.t('call_decline'),
                              colour: KsColors.red,
                              onTap: c.decline,
                            ),
                            _RoundButton(
                              key: const ValueKey('call-answer'),
                              icon: Icons.call_rounded,
                              label: s.t('call_answer'),
                              colour: KsColors.leaf,
                              onTap: c.answer,
                            ),
                          ],
                        )
                      else if (c.phase == CallPhase.ended)
                        TextButton(
                          onPressed: c.close,
                          child: Text(
                            s.t('call_close'),
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 16,
                            ),
                          ),
                        )
                      else
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                          children: [
                            _RoundButton(
                              key: const ValueKey('call-mute'),
                              icon: c.muted
                                  ? Icons.mic_off_rounded
                                  : Icons.mic_rounded,
                              label: s.t(c.muted ? 'call_unmute' : 'call_mute'),
                              colour: c.muted ? Colors.white : Colors.white24,
                              iconColour: c.muted
                                  ? KsColors.forest
                                  : Colors.white,
                              onTap: c.toggleMute,
                            ),
                            _RoundButton(
                              key: const ValueKey('call-speaker'),
                              icon: Icons.volume_up_rounded,
                              label: s.t('call_speaker'),
                              colour: c.speaker ? Colors.white : Colors.white24,
                              iconColour: c.speaker
                                  ? KsColors.forest
                                  : Colors.white,
                              onTap: c.toggleSpeaker,
                            ),
                            _RoundButton(
                              key: const ValueKey('call-end'),
                              icon: Icons.call_end_rounded,
                              label: s.t('call_end'),
                              colour: KsColors.red,
                              onTap: c.hangUp,
                            ),
                          ],
                        ),
                      const SizedBox(height: 18),
                      Text(
                        s.t('call_note'),
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                          color: Colors.white60,
                          fontSize: 12.5,
                          height: 1.35,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _RoundButton extends StatelessWidget {
  const _RoundButton({
    super.key,
    required this.icon,
    required this.label,
    required this.colour,
    required this.onTap,
    this.iconColour = Colors.white,
  });

  final IconData icon;
  final String label;
  final Color colour;
  final Color iconColour;
  final VoidCallback onTap;

  // Always placed straight in a Row: each button takes an equal share, so three fit a 320-px-wide phone and a long
  // label ("Loudspeaker", Nepali words) wraps onto a second line instead of pushing the row off the screen.
  // The circle and the word under it are one button (4 Dec 2026): tapping the word "End" ends the call too, and a
  // screen reader says "End, button" once.
  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Semantics(
        button: true,
        label: label,
        excludeSemantics: true,
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTap: onTap,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Material(
                color: colour,
                shape: const CircleBorder(),
                child: InkWell(
                  customBorder: const CircleBorder(),
                  onTap: onTap,
                  child: SizedBox(
                    width: 68,
                    height: 68,
                    child: Icon(icon, size: 32, color: iconColour),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Text(
                label,
                textAlign: TextAlign.center,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// "Call in the app" on an order card and on a missed call in Updates.
class InAppCallButton extends StatelessWidget {
  const InAppCallButton({
    super.key,
    required this.orderId,
    required this.who,
    required this.orderCode,
    required this.crop,
    this.labelKey = 'call_app_btn',
  });

  final String orderId;
  final String who;
  final String orderCode;
  final String crop;
  final String labelKey;

  @override
  Widget build(BuildContext context) {
    final s = context.watch<AppState>();
    final controller = CallScope.of(context);
    if (controller == null || !controller.enabled) {
      return const SizedBox.shrink();
    }
    return Align(
      alignment: Alignment.centerLeft,
      child: OutlinedButton.icon(
        key: ValueKey('call-app-$orderId'),
        icon: const Icon(Icons.wifi_calling_3_rounded, size: 18),
        label: Text(s.t(labelKey)),
        onPressed: controller.busy
            ? null
            : () => controller.startCall(
                orderId: orderId,
                otherName: who,
                orderCode: orderCode,
                crop: crop,
              ),
      ),
    );
  }
}
