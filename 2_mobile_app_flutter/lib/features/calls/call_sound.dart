// Starts the other person's voice in a browser (calls inside the app, Proposed, 4 Dec 2026).
//
// The phone apps play the voice by themselves; in a browser, flutter_webrtc puts it in a hidden <audio> element, and
// a phone browser may refuse to start it without a tap (then the call screen shows "Tap here to hear ...").
export 'call_sound_stub.dart'
    if (dart.library.js_interop) 'call_sound_web.dart';
