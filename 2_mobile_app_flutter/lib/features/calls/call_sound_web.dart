import 'dart:js_interop';

import 'package:web/web.dart' as web;

/// Browser: flutter_webrtc plays the other person's voice through hidden <audio> elements in the div
/// "html_webrtc_audio_manager_list". It only sets "autoplay", which a phone browser may ignore; here each element is
/// started on purpose (and allowed to play inside the page on an iPhone). Returns false when the browser refused to
/// start it without a tap; called again from a tap ("Tap here to hear ..."), it then works.
Future<bool> startCallSound() async {
  var ok = true;
  for (final audio in _voices()) {
    audio.setAttribute('playsinline', '');
    if (_boostSource == null) audio.muted = false;
    audio.volume = 1;
    try {
      await audio.play().toDart;
    } catch (_) {
      ok = false; // usually "NotAllowedError": the browser wants a tap first
    }
  }
  return ok;
}

List<web.HTMLAudioElement> _voices() {
  final found = web.document.querySelectorAll(
    '#html_webrtc_audio_manager_list audio',
  );
  return [
    for (var i = 0; i < found.length; i++)
      if (found.item(i) case final node? when node.isA<web.HTMLAudioElement>())
        node as web.HTMLAudioElement,
  ];
}

web.AudioContext? _boost;
web.MediaStreamAudioSourceNode? _boostSource;
bool _sinkChanged = false;

/// The Loudspeaker button in a browser (4 Dec 2026). A web page usually cannot choose the phone's loudspeaker, so:
///  1. if the browser lists a loudspeaker output (some computers and browsers do), the voice is sent there;
///  2. otherwise the voice is played about 3 times louder through the browser's own sound engine.
/// Returns false when there is no voice yet (the caller applies it again when the voice arrives).
Future<bool> setCallSoundLoud(bool on) async {
  // Browsers start their sound engine only inside a tap, so it is created before anything is awaited.
  final ctx = on ? (_boost ??= web.AudioContext()) : _boost;
  if (on) ctx!.resume();
  final voices = _voices();
  if (voices.isEmpty) return false;
  final audio = voices.first;
  if (!on) {
    if (_sinkChanged) {
      try {
        await audio.setSinkId('').toDart; // back to the normal output
      } catch (_) {}
      _sinkChanged = false;
    }
    _boostSource?.disconnect();
    _boostSource = null;
    audio.muted = false;
    return true;
  }
  final speakerId = await _loudspeakerId();
  if (speakerId != null) {
    try {
      await audio.setSinkId(speakerId).toDart;
      _sinkChanged = true;
      return true;
    } catch (_) {
      // not allowed here: make it louder instead
    }
  }
  final stream = audio.srcObject;
  if (stream == null || !stream.isA<web.MediaStream>()) return false;
  _boostSource?.disconnect();
  final source = _boostSource = ctx!.createMediaStreamSource(
    stream as web.MediaStream,
  );
  final gain = ctx.createGain();
  gain.gain.value = 3;
  source.connect(gain);
  gain.connect(ctx.destination);
  audio.muted =
      true; // the element stays (Chrome needs it for the voice to arrive) but is silent; the louder copy plays
  return true;
}

/// An output whose name says loudspeaker, if the browser lists one (names are shown only after the microphone was
/// allowed, which a call always asks for).
Future<String?> _loudspeakerId() async {
  try {
    final devices =
        (await web.window.navigator.mediaDevices.enumerateDevices().toDart)
            .toDart;
    for (final d in devices) {
      final name = d.label.toLowerCase();
      if (d.kind == 'audiooutput' &&
          d.deviceId != 'default' &&
          d.deviceId != 'communications' &&
          name.contains('speaker') &&
          !name.contains('head') &&
          !name.contains('earpiece')) {
        return d.deviceId;
      }
    }
  } catch (_) {}
  return null;
}

/// At the end of a call: the louder copy and the sound engine are closed.
void stopCallSound() {
  _boostSource?.disconnect();
  _boostSource = null;
  _sinkChanged = false;
  final ctx = _boost;
  _boost = null;
  ctx?.close();
}
