/// Phone apps (Android, iPhone): flutter_webrtc plays the other person's voice by itself, so there is nothing to start.
Future<bool> startCallSound() async => true;

/// Phone apps switch the loudspeaker with flutter_webrtc's Helper instead (call_media.dart).
Future<bool> setCallSoundLoud(bool on) async => false;

void stopCallSound() {}
