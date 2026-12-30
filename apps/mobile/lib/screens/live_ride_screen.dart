import 'dart:async';
import 'dart:io';
import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:wakelock_plus/wakelock_plus.dart';
import '../services/live_ride_service.dart';
import 'ride_summary_screen.dart';

class LiveRideScreen extends StatefulWidget {
  final LiveRideService rideService;
  final String initialHost;

  const LiveRideScreen({
    super.key,
    required this.rideService,
    required this.initialHost,
  });

  @override
  State<LiveRideScreen> createState() => _LiveRideScreenState();
}

class _LiveRideScreenState extends State<LiveRideScreen> {
  CameraController? _cameraController;
  bool _cameraReady = false;
  String? _cameraError;

  bool _isRiding = false;
  bool _capturingFrame = false;
  bool _skipWhenStopped = false;
  int _intervalSeconds = 2;
  late String _serverHost;

  Timer? _captureTimer;
  StreamSubscription<Position>? _gpsSub;
  Position? _lastPosition;
  bool _gpsServiceOff = false;
  bool _gpsPermForever = false;
  String _gpsHint = 'Locating...';

  DateTime? _rideStartTime;
  int _framesScanned = 0;
  int _offlineQueued = 0;
  List<RideDetectionEvent> _latestFrameBoxes = [];
  final List<RideDetectionEvent> _rideHistory = [];
  String? _toastText;

  @override
  void initState() {
    super.initState();
    _serverHost = widget.initialHost;
    _initCamera();
    _initGps();
    _refreshOfflineCount();
  }

  Future<void> _initCamera() async {
    try {
      final cameras = await availableCameras();
      if (cameras.isEmpty) {
        setState(() => _cameraError = 'No camera available');
        return;
      }
      final backCam = cameras.firstWhere(
        (c) => c.lensDirection == CameraLensDirection.back,
        orElse: () => cameras.first,
      );
      final controller = CameraController(
        backCam,
        ResolutionPreset.medium,
        enableAudio: false,
      );
      await controller.initialize();
      if (!mounted) {
        await controller.dispose();
        return;
      }
      setState(() {
        _cameraController = controller;
        _cameraReady = true;
      });
    } catch (e) {
      if (mounted) setState(() => _cameraError = 'Camera unavailable');
    }
  }

  Future<void> _initGps() async {
    final res = await widget.rideService.initAndGetFix();
    if (!mounted) return;
    setState(() {
      _lastPosition = res.position ?? _lastPosition;
      _gpsServiceOff = res.serviceDisabled;
      _gpsPermForever = res.permanentlyDenied;
      _gpsHint = res.message;
    });
    if (res.granted) {
      _gpsSub?.cancel();
      _gpsSub = widget.rideService.gpsStream().listen(
        (pos) {
          if (mounted) {
            setState(() {
              _lastPosition = pos;
              _gpsServiceOff = false;
              _gpsHint = 'GPS locked';
            });
          }
        },
        onError: (_) {},
      );
    }
  }

  Future<void> _handleGpsPillTap() async {
    if (_gpsServiceOff) {
      await Geolocator.openLocationSettings();
      await Future.delayed(const Duration(seconds: 1));
    } else if (_gpsPermForever) {
      await Geolocator.openAppSettings();
      await Future.delayed(const Duration(seconds: 1));
    }
    await _initGps();
  }

  Future<void> _refreshOfflineCount() async {
    final c = await widget.rideService.offlineQueueCount();
    if (mounted) setState(() => _offlineQueued = c);
  }

  Future<void> _toggleRide() async {
    if (_isRiding) {
      await _stopRide();
    } else {
      await _startRide();
    }
  }

  Future<void> _startRide() async {
    if (!_cameraReady || _cameraController == null) return;
    if (_lastPosition == null) {
      await _initGps();
    }
    await WakelockPlus.enable();

    setState(() {
      _isRiding = true;
      _rideStartTime = DateTime.now();
      _framesScanned = 0;
      _rideHistory.clear();
      _latestFrameBoxes = [];
      _toastText = null;
    });

    _captureTimer?.cancel();
    _captureTimer = Timer.periodic(
      Duration(seconds: _intervalSeconds),
      (_) => _captureAndAnalyzeTick(),
    );
  }

  Future<void> _stopRide() async {
    _captureTimer?.cancel();
    await WakelockPlus.disable();
    final endedAt = DateTime.now();
    final startedAt = _rideStartTime ?? endedAt;
    final frames = _framesScanned;
    final offline = _offlineQueued;
    final historySnapshot = List<RideDetectionEvent>.from(_rideHistory);

    if (!mounted) return;
    setState(() {
      _isRiding = false;
      _latestFrameBoxes = [];
      _toastText = null;
    });

    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => RideSummaryScreen(
          startedAt: startedAt,
          endedAt: endedAt,
          framesScanned: frames,
          offlineQueued: offline,
          detections: historySnapshot,
          rideService: widget.rideService,
        ),
      ),
    );
  }

  Future<void> _captureAndAnalyzeTick() async {
    if (!_isRiding || _capturingFrame || _cameraController == null) return;

    final speedKmh = (_lastPosition?.speed ?? 0.0) * 3.6;
    if (_skipWhenStopped && _lastPosition != null && speedKmh < 2.0) {
      return;
    }

    _capturingFrame = true;
    try {
      final xfile = await _cameraController!.takePicture();
      final imgFile = File(xfile.path);
      final result = await widget.rideService.processCapturedFrame(
        imageFile: imgFile,
        capturedAtUtc: DateTime.now().toUtc(),
        position: _lastPosition,
      );

      if (!mounted) {
        if (await imgFile.exists()) await imgFile.delete();
        return;
      }

      int newCount = 0;
      RideDetectionEvent? highlight;

      for (final det in result.detections) {
        final existing = widget.rideService.findDuplicate(det, _rideHistory);
        if (existing != null) {
          existing.seenCount += 1;
          existing.lastSeenAtUtc = det.capturedAtUtc;
          if (det.confidence > existing.confidence) {
            existing.confidence = det.confidence;
          }
          det.confidence = existing.confidence;
          det.seenCount = existing.seenCount;
          highlight ??= existing;
        } else {
          det.snapshotPath = await widget.rideService.saveDetectionSnapshot(
            imgFile,
            det.capturedAtUtc,
          );
          det.incidentLogged =
              await widget.rideService.reportCandidateIncident(det);
          _rideHistory.add(det);
          newCount += 1;
          highlight ??= det;
        }
      }

      if (await imgFile.exists()) {
        await imgFile.delete();
      }
      if (!mounted) return;

      final offlineCount = await widget.rideService.offlineQueueCount();
      setState(() {
        _framesScanned += 1;
        _offlineQueued = offlineCount;
        _latestFrameBoxes = result.detections;
        if (newCount > 0 && highlight != null) {
          _toastText =
              '${highlight.displayName} · ${(highlight.confidence * 100).round()}%';
        } else if (result.savedOffline) {
          _toastText = 'Offline · queued ($offlineCount)';
        } else {
          _toastText = null;
        }
      });
    } catch (_) {
    } finally {
      _capturingFrame = false;
    }
  }

  void _openSettingsSheet() {
    final hostCtrl = TextEditingController(text: _serverHost);
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF111827),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setSheetState) {
            return Padding(
              padding: EdgeInsets.fromLTRB(
                20,
                12,
                20,
                MediaQuery.of(ctx).viewInsets.bottom + 24,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Center(
                    child: Container(
                      width: 36,
                      height: 4,
                      decoration: BoxDecoration(
                        color: Colors.white24,
                        borderRadius: BorderRadius.circular(2),
                      ),
                    ),
                  ),
                  const SizedBox(height: 16),
                  const Text(
                    'Ride Settings',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
                  ),
                  const SizedBox(height: 16),
                  TextField(
                    controller: hostCtrl,
                    decoration: InputDecoration(
                      labelText: 'Server IP',
                      hintText: '192.168.1.99',
                      filled: true,
                      fillColor: Colors.white.withValues(alpha: 0.06),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(12),
                        borderSide: BorderSide.none,
                      ),
                    ),
                  ),
                  const SizedBox(height: 14),
                  const Text(
                    'Scan Interval',
                    style: TextStyle(fontSize: 13, color: Colors.white70),
                  ),
                  const SizedBox(height: 8),
                  SegmentedButton<int>(
                    segments: const [
                      ButtonSegment(value: 2, label: Text('2s')),
                      ButtonSegment(value: 3, label: Text('3s')),
                      ButtonSegment(value: 5, label: Text('5s')),
                    ],
                    selected: {_intervalSeconds},
                    onSelectionChanged: (s) {
                      setSheetState(() => _intervalSeconds = s.first);
                      setState(() => _intervalSeconds = s.first);
                    },
                  ),
                  const SizedBox(height: 8),
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Pause when stopped (< 2 km/h)'),
                    value: _skipWhenStopped,
                    onChanged: (v) {
                      setSheetState(() => _skipWhenStopped = v);
                      setState(() => _skipWhenStopped = v);
                    },
                  ),
                  if (_offlineQueued > 0)
                    ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text('Offline queue ($_offlineQueued)'),
                      trailing: TextButton(
                        onPressed: () async {
                          final synced =
                              await widget.rideService.flushOfflineQueue();
                          await _refreshOfflineCount();
                          setSheetState(() {});
                          if (mounted) {
                            ScaffoldMessenger.of(context).showSnackBar(
                              SnackBar(content: Text('Synced $synced frame(s)')),
                            );
                          }
                        },
                        child: const Text('Sync Now'),
                      ),
                    ),
                  const SizedBox(height: 12),
                  FilledButton(
                    style: FilledButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    onPressed: () {
                      final h = hostCtrl.text.trim();
                      if (h.isNotEmpty) {
                        setState(() => _serverHost = h);
                        widget.rideService.aiWorkerBaseUrl = 'http://$h:8000';
                        widget.rideService.coreApiBaseUrl =
                            'http://$h:8080/api/v1';
                      }
                      Navigator.of(ctx).pop();
                    },
                    child: const Text('Done'),
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  @override
  void dispose() {
    _captureTimer?.cancel();
    _gpsSub?.cancel();
    WakelockPlus.disable();
    _cameraController?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final topPad = MediaQuery.of(context).padding.top;
    final bottomPad = MediaQuery.of(context).padding.bottom;
    final speedKmh = ((_lastPosition?.speed ?? 0.0) * 3.6).clamp(0.0, 200.0);

    final gpsLabel = _lastPosition != null
        ? 'GPS ±${_lastPosition!.accuracy.round()}m'
        : _gpsHint;

    return Stack(
      fit: StackFit.expand,
      children: [
        // 1. Pure Full-Screen Camera
        if (_cameraReady && _cameraController != null)
          SizedBox.expand(
            child: FittedBox(
              fit: BoxFit.cover,
              child: SizedBox(
                width: _cameraController!.value.previewSize?.height ?? 1,
                height: _cameraController!.value.previewSize?.width ?? 1,
                child: CameraPreview(_cameraController!),
              ),
            ),
          )
        else
          Container(
            color: const Color(0xFF0A0F1A),
            alignment: Alignment.center,
            child: Text(
              _cameraError ?? 'Starting camera...',
              style: const TextStyle(color: Colors.white54),
            ),
          ),

        // 2. Live Detection Boxes & Corner Lines
        if (_latestFrameBoxes.isNotEmpty)
          IgnorePointer(
            child: CustomPaint(
              painter: _DetectionOverlayPainter(detections: _latestFrameBoxes),
              size: Size.infinite,
            ),
          ),

        // 3. Minimal Top Status Bar (1 clean row)
        Positioned(
          top: topPad + 12,
          left: 16,
          right: 16,
          child: Row(
            children: [
              // Status & GPS pill (tap to enable/retry GPS if not locked)
              GestureDetector(
                onTap: _lastPosition == null ? _handleGpsPillTap : null,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  decoration: BoxDecoration(
                    color: Colors.black.withValues(alpha: 0.55),
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Container(
                        width: 8,
                        height: 8,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: _isRiding
                              ? const Color(0xFFEF4444)
                              : (_lastPosition != null
                                  ? const Color(0xFF22C55E)
                                  : Colors.amber),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Text(
                        _isRiding
                            ? 'LIVE · ${speedKmh.round()} km/h · $gpsLabel'
                            : 'NAGAR-X · $gpsLabel',
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: Colors.white,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const Spacer(),
              // Settings gear button (hidden while riding to prevent accidental taps)
              if (!_isRiding)
                Material(
                  color: Colors.black.withValues(alpha: 0.55),
                  shape: const CircleBorder(),
                  child: IconButton(
                    icon: const Icon(Icons.tune, color: Colors.white, size: 20),
                    onPressed: _openSettingsSheet,
                    tooltip: 'Settings',
                  ),
                ),
            ],
          ),
        ),

        // 4. Minimal Bottom Controls (Counter pill + Iconic Start/Stop button)
        Positioned(
          bottom: bottomPad + 24,
          left: 20,
          right: 20,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (_toastText != null)
                Container(
                  margin: const EdgeInsets.only(bottom: 10),
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 7),
                  decoration: BoxDecoration(
                    color: const Color(0xFFDC2626).withValues(alpha: 0.92),
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    _toastText!,
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: Colors.white,
                    ),
                  ),
                ),
              if (_isRiding)
                Container(
                  margin: const EdgeInsets.only(bottom: 14),
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                  decoration: BoxDecoration(
                    color: Colors.black.withValues(alpha: 0.55),
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    '$_framesScanned scanned  ·  ${_rideHistory.length} found',
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w500,
                      color: Colors.white,
                    ),
                  ),
                ),
              // Clean Dashcam Record / Stop button
              GestureDetector(
                onTap: _toggleRide,
                child: Container(
                  width: 74,
                  height: 74,
                  padding: const EdgeInsets.all(5),
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    border: Border.all(color: Colors.white, width: 3.5),
                  ),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 180),
                    decoration: BoxDecoration(
                      color: const Color(0xFFEF4444),
                      borderRadius: BorderRadius.circular(_isRiding ? 10 : 999),
                    ),
                    margin: EdgeInsets.all(_isRiding ? 14 : 2),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Text(
                _isRiding ? 'Tap to Stop & View Summary' : 'Tap to Start Ride',
                style: TextStyle(
                  fontSize: 12,
                  color: Colors.white.withValues(alpha: 0.85),
                  fontWeight: FontWeight.w500,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _DetectionOverlayPainter extends CustomPainter {
  final List<RideDetectionEvent> detections;

  _DetectionOverlayPainter({required this.detections});

  Color _colorForClass(String cls) {
    switch (cls) {
      case 'pothole':
        return const Color(0xFFEF4444);
      case 'longitudinal_crack':
        return const Color(0xFFF97316);
      case 'transverse_crack':
        return const Color(0xFFEAB308);
      case 'alligator_cracking':
        return const Color(0xFFA855F7);
      default:
        return const Color(0xFF22C55E);
    }
  }

  @override
  void paint(Canvas canvas, Size size) {
    for (final det in detections) {
      if (det.bboxXyxy.length != 4) continue;
      final sx = size.width / det.frameWidth;
      final sy = size.height / det.frameHeight;

      final rect = Rect.fromLTRB(
        (det.bboxXyxy[0] * sx).clamp(0.0, size.width),
        (det.bboxXyxy[1] * sy).clamp(0.0, size.height),
        (det.bboxXyxy[2] * sx).clamp(0.0, size.width),
        (det.bboxXyxy[3] * sy).clamp(0.0, size.height),
      );
      final color = _colorForClass(det.className);

      canvas.drawRect(
        rect,
        Paint()
          ..color = color.withValues(alpha: 0.14)
          ..style = PaintingStyle.fill,
      );
      canvas.drawRect(
        rect,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.5,
      );

      final corner = Paint()
        ..color = Colors.white
        ..strokeWidth = 3.5
        ..strokeCap = StrokeCap.round;
      final len = (rect.shortestSide * 0.22).clamp(10.0, 24.0);
      canvas.drawLine(rect.topLeft, rect.topLeft + Offset(len, 0), corner);
      canvas.drawLine(rect.topLeft, rect.topLeft + Offset(0, len), corner);
      canvas.drawLine(rect.topRight, rect.topRight + Offset(-len, 0), corner);
      canvas.drawLine(rect.topRight, rect.topRight + Offset(0, len), corner);
      canvas.drawLine(rect.bottomLeft, rect.bottomLeft + Offset(len, 0), corner);
      canvas.drawLine(rect.bottomLeft, rect.bottomLeft + Offset(0, -len), corner);
      canvas.drawLine(rect.bottomRight, rect.bottomRight + Offset(-len, 0), corner);
      canvas.drawLine(rect.bottomRight, rect.bottomRight + Offset(0, -len), corner);

      final tp = TextPainter(
        text: TextSpan(
          text: ' ${det.displayName} ${(det.confidence * 100).round()}% ',
          style: const TextStyle(
            color: Colors.white,
            fontSize: 11,
            fontWeight: FontWeight.w600,
          ),
        ),
        textDirection: TextDirection.ltr,
      )..layout();

      final labelTop = (rect.top - tp.height - 6).clamp(0.0, size.height - tp.height);
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          Rect.fromLTWH(rect.left, labelTop, tp.width + 6, tp.height + 4),
          const Radius.circular(4),
        ),
        Paint()..color = color,
      );
      tp.paint(canvas, Offset(rect.left + 3, labelTop + 2));
    }
  }

  @override
  bool shouldRepaint(covariant _DetectionOverlayPainter oldDelegate) => true;
}
