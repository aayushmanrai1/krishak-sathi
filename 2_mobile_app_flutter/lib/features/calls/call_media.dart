import 'dart:async';

import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter_webrtc/flutter_webrtc.dart';

import 'call_sound.dart';

/// The microphone and the voice connection of a call inside the app (WebRTC, package flutter_webrtc).
/// Status: Proposed (3-4 Dec 2026, the student's request; needs supervisor approval). Implemented.
///
/// The voice goes straight between the two phones; the backend only passes on the short "connection descriptions"
/// (SDP) that this class makes. The whole description is sent at once, after the phone has collected its network
/// addresses (no extra messages), which keeps the backend simple: one offer, one answer.
/// Screen tests replace this class with a pretend one (see [createCallMedia]), because tests have no microphone.

/// Why the microphone could not be used; [key] is a screen text (call_need_https, call_mic_denied, call_no_mic).
class CallMediaException implements Exception {
  const CallMediaException(this.key, [this.detail]);

  final String key;
  final Object? detail;

  @override
  String toString() => 'CallMediaException($key, $detail)';
}

abstract class CallMedia {
  /// 'connected' when the voice is flowing, 'failed' when the phones cannot reach each other,
  /// 'sound_blocked' when the browser would not play the other person's voice without a tap.
  void Function(String state)? onState;

  /// Caller: opens the microphone and returns the offer.
  Future<String> createOffer(List<Map<String, dynamic>> iceServers);

  /// Person called: opens the microphone, reads the caller's offer and returns the answer.
  Future<String> answerOffer(
    String offer,
    List<Map<String, dynamic>> iceServers,
  );

  /// Caller: reads the answer; the voice starts flowing after this.
  Future<void> acceptAnswer(String answer);

  Future<void> setMuted(bool muted);

  /// Loudspeaker on or off. Phone app: the phone's loudspeaker. Browser: a loudspeaker output if the browser lists one,
  /// otherwise the voice is played louder (a web page usually cannot choose the phone's loudspeaker).
  Future<void> setSpeaker(bool on);

  Future<void> close();

  /// Browser: start the other person's voice again, from a tap. True when it plays.
  Future<bool> resumeSound() async => true;
}

/// Replaced in screen tests.
CallMedia Function() createCallMedia = WebRtcCallMedia.new;

/// True when this browser page may use the microphone at all: browsers allow it only on https or on this computer.
bool get microphoneAllowedHere {
  if (!kIsWeb) return true;
  final base = Uri.base;
  return base.scheme == 'https' ||
      const ['localhost', '127.0.0.1', '[::1]', '::1'].contains(base.host);
}

class WebRtcCallMedia extends CallMedia {
  RTCPeerConnection? _pc;
  MediaStream? _local;
  RTCVideoRenderer?
  _speaker; // web only: plays the other person's voice through an <audio> element
  bool _closed = false;
  bool _loud = false; // the Loudspeaker button is on

  Future<void> _open(List<Map<String, dynamic>> iceServers) async {
    if (!microphoneAllowedHere) {
      throw const CallMediaException('call_need_https');
    }
    try {
      _local = await navigator.mediaDevices.getUserMedia({
        'audio': {
          'echoCancellation': true,
          'noiseSuppression': true,
          'autoGainControl': true,
        },
        'video': false,
      });
    } catch (e) {
      final text = '$e';
      if (text.contains('NotFound') || text.contains('DevicesNotFound')) {
        throw CallMediaException('call_no_mic', e);
      }
      throw CallMediaException('call_mic_denied', e);
    }
    final pc = _pc = await createPeerConnection({
      'iceServers': iceServers,
      'sdpSemantics': 'unified-plan',
    });
    for (final track in _local!.getAudioTracks()) {
      await pc.addTrack(track, _local!);
    }
    pc.onTrack = (event) async {
      if (!kIsWeb || event.streams.isEmpty || _closed) {
        return; // phones play the voice by themselves
      }
      final speaker = _speaker ??= RTCVideoRenderer();
      await speaker.initialize();
      speaker.srcObject = event.streams.first;
      // "autoplay" alone is not enough on some phone browsers: start it on purpose, and ask for a tap if refused.
      if (!await startCallSound() && !_closed) onState?.call('sound_blocked');
      if (_loud && !_closed) {
        await setCallSoundLoud(
          true,
        ); // Loudspeaker was pressed before the voice arrived
      }
    };
    pc.onConnectionState = (state) {
      if (state == RTCPeerConnectionState.RTCPeerConnectionStateConnected) {
        onState?.call('connected');
      }
      if (state == RTCPeerConnectionState.RTCPeerConnectionStateFailed) {
        onState?.call('failed');
      }
    };
    // Some browsers report only the older "ICE" state; either one is enough.
    pc.onIceConnectionState = (state) {
      if (state == RTCIceConnectionState.RTCIceConnectionStateConnected ||
          state == RTCIceConnectionState.RTCIceConnectionStateCompleted) {
        onState?.call('connected');
      }
      if (state == RTCIceConnectionState.RTCIceConnectionStateFailed) {
        onState?.call('failed');
      }
    };
  }

  /// Waits (at most 4 seconds) until the phone has found its network addresses, then returns the full description.
  Future<String> _describe(RTCSessionDescription local) async {
    final pc = _pc!;
    final done = Completer<void>();
    pc.onIceGatheringState = (state) {
      if (state == RTCIceGatheringState.RTCIceGatheringStateComplete &&
          !done.isCompleted) {
        done.complete();
      }
    };
    await pc.setLocalDescription(local);
    if (pc.iceGatheringState !=
        RTCIceGatheringState.RTCIceGatheringStateComplete) {
      await done.future.timeout(const Duration(seconds: 4), onTimeout: () {});
    }
    final full = await pc.getLocalDescription();
    return full?.sdp ?? local.sdp ?? '';
  }

  @override
  Future<String> createOffer(List<Map<String, dynamic>> iceServers) async {
    await _open(iceServers);
    final offer = await _pc!.createOffer({
      'offerToReceiveAudio': true,
      'offerToReceiveVideo': false,
    });
    return _describe(offer);
  }

  @override
  Future<String> answerOffer(
    String offer,
    List<Map<String, dynamic>> iceServers,
  ) async {
    await _open(iceServers);
    await _pc!.setRemoteDescription(RTCSessionDescription(offer, 'offer'));
    final answer = await _pc!.createAnswer({
      'offerToReceiveAudio': true,
      'offerToReceiveVideo': false,
    });
    return _describe(answer);
  }

  @override
  Future<void> acceptAnswer(String answer) async {
    await _pc?.setRemoteDescription(RTCSessionDescription(answer, 'answer'));
  }

  @override
  Future<void> setMuted(bool muted) async {
    for (final track
        in _local?.getAudioTracks() ?? const <MediaStreamTrack>[]) {
      track.enabled = !muted;
    }
  }

  @override
  Future<void> setSpeaker(bool on) async {
    _loud = on;
    if (kIsWeb) {
      await setCallSoundLoud(on);
    } else {
      await Helper.setSpeakerphoneOn(on);
    }
  }

  @override
  Future<bool> resumeSound() => startCallSound();

  @override
  Future<void> close() async {
    if (_closed) return;
    _closed = true;
    onState = null;
    if (kIsWeb) stopCallSound();
    try {
      for (final track in _local?.getTracks() ?? const <MediaStreamTrack>[]) {
        await track.stop();
      }
      await _local?.dispose();
      await _pc?.close();
      _speaker?.srcObject = null;
      await _speaker?.dispose();
    } catch (_) {
      // closing a half-open call: nothing more to do
    }
  }
}
