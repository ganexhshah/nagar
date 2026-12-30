import 'dart:io';
import 'package:flutter/material.dart';
import '../services/live_ride_service.dart';

/// Opens a clean slide-up bottom sheet showing the annotated road photo and essential metadata.
Future<void> showDetectionDetailSheet({
  required BuildContext context,
  required RideDetectionEvent detection,
  required LiveRideService rideService,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    backgroundColor: const Color(0xFF111827),
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
    ),
    builder: (ctx) => _DetectionDetailSheetBody(
      detection: detection,
      rideService: rideService,
    ),
  );
}

class _DetectionDetailSheetBody extends StatefulWidget {
  final RideDetectionEvent detection;
  final LiveRideService rideService;

  const _DetectionDetailSheetBody({
    required this.detection,
    required this.rideService,
  });

  @override
  State<_DetectionDetailSheetBody> createState() =>
      _DetectionDetailSheetBodyState();
}

class _DetectionDetailSheetBodyState extends State<_DetectionDetailSheetBody> {
  bool _syncing = false;

  Future<void> _syncNow() async {
    setState(() => _syncing = true);
    final ok = await widget.rideService.reportCandidateIncident(widget.detection);
    if (!mounted) return;
    setState(() {
      _syncing = false;
      widget.detection.incidentLogged = ok;
    });
  }

  @override
  Widget build(BuildContext context) {
    final d = widget.detection;
    final hasPhoto =
        d.snapshotPath != null && File(d.snapshotPath!).existsSync();
    final hasGps = d.latitude != null && d.longitude != null;

    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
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

            // Photo with detection box (tap to open full-screen zoomable viewer)
            if (hasPhoto)
              GestureDetector(
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => _FullScreenPhotoViewer(detection: d),
                    ),
                  );
                },
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(14),
                  child: Stack(
                    children: [
                      ConstrainedBox(
                        constraints: const BoxConstraints(maxHeight: 360),
                        child: Center(
                          child: AspectRatio(
                            aspectRatio: d.frameWidth / d.frameHeight,
                            child: Stack(
                              fit: StackFit.expand,
                              children: [
                                Image.file(
                                  File(d.snapshotPath!),
                                  fit: BoxFit.contain,
                                ),
                                CustomPaint(
                                  painter: _SnapshotBoxPainter(detection: d),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                      Positioned(
                        right: 10,
                        bottom: 10,
                        child: Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 8,
                            vertical: 4,
                          ),
                          decoration: BoxDecoration(
                            color: Colors.black.withValues(alpha: 0.65),
                            borderRadius: BorderRadius.circular(999),
                          ),
                          child: const Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Icon(Icons.fullscreen, size: 14, color: Colors.white),
                              SizedBox(width: 4),
                              Text(
                                'Full View',
                                style: TextStyle(fontSize: 11, color: Colors.white),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),

            const SizedBox(height: 16),

            // Title + Confidence
            Row(
              children: [
                Expanded(
                  child: Text(
                    d.displayName,
                    style: const TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: const Color(0xFFEF4444).withValues(alpha: 0.2),
                    borderRadius: BorderRadius.circular(999),
                  ),
                  child: Text(
                    'Peak ${(d.confidence * 100).round()}%${d.seenCount > 1 ? " · ${d.seenCount}x" : ""}',
                    style: const TextStyle(
                      color: Color(0xFFFCA5A5),
                      fontWeight: FontWeight.w600,
                      fontSize: 12,
                    ),
                  ),
                ),
              ],
            ),

            const SizedBox(height: 14),

            // Clean essential details only
            _DetailRow(
              label: 'Location',
              value: hasGps
                  ? '${d.latitude!.toStringAsFixed(5)}, ${d.longitude!.toStringAsFixed(5)} (±${d.accuracyMeters?.round() ?? "?"}m)'
                  : 'No GPS fix',
            ),
            _DetailRow(
              label: 'Time',
              value: d.capturedAtUtc.toLocal().toString().split('.').first,
            ),
            _DetailRow(
              label: 'Dashboard',
              value: d.incidentLogged ? 'Synced ✓' : 'Not synced',
            ),

            if (!d.incidentLogged && hasGps) ...[
              const SizedBox(height: 14),
              FilledButton(
                onPressed: _syncing ? null : _syncNow,
                child: Text(_syncing ? 'Syncing...' : 'Sync to Dashboard'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  final String label;
  final String value;

  const _DetailRow({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        children: [
          SizedBox(
            width: 88,
            child: Text(
              label,
              style: const TextStyle(color: Colors.white54, fontSize: 13),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: const TextStyle(color: Colors.white, fontSize: 13),
            ),
          ),
        ],
      ),
    );
  }
}

class _SnapshotBoxPainter extends CustomPainter {
  final RideDetectionEvent detection;

  _SnapshotBoxPainter({required this.detection});

  @override
  void paint(Canvas canvas, Size size) {
    if (detection.bboxXyxy.length != 4) return;
    final sx = size.width / detection.frameWidth;
    final sy = size.height / detection.frameHeight;
    final rect = Rect.fromLTRB(
      (detection.bboxXyxy[0] * sx).clamp(0.0, size.width),
      (detection.bboxXyxy[1] * sy).clamp(0.0, size.height),
      (detection.bboxXyxy[2] * sx).clamp(0.0, size.width),
      (detection.bboxXyxy[3] * sy).clamp(0.0, size.height),
    );
    canvas.drawRect(
      rect,
      Paint()
        ..color = const Color(0xFFEF4444)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.5,
    );
  }

  @override
  bool shouldRepaint(covariant _SnapshotBoxPainter oldDelegate) => false;
}

class _FullScreenPhotoViewer extends StatelessWidget {
  final RideDetectionEvent detection;

  const _FullScreenPhotoViewer({required this.detection});

  @override
  Widget build(BuildContext context) {
    final d = detection;
    return Scaffold(
      backgroundColor: Colors.black,
      body: Stack(
        fit: StackFit.expand,
        children: [
          InteractiveViewer(
            minScale: 1.0,
            maxScale: 5.0,
            child: Center(
              child: AspectRatio(
                aspectRatio: d.frameWidth / d.frameHeight,
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    Image.file(File(d.snapshotPath!), fit: BoxFit.contain),
                    CustomPaint(painter: _SnapshotBoxPainter(detection: d)),
                  ],
                ),
              ),
            ),
          ),
          Positioned(
            top: MediaQuery.of(context).padding.top + 12,
            right: 16,
            child: Material(
              color: Colors.black.withValues(alpha: 0.6),
              shape: const CircleBorder(),
              child: IconButton(
                icon: const Icon(Icons.close, color: Colors.white),
                onPressed: () => Navigator.of(context).pop(),
              ),
            ),
          ),
          Positioned(
            bottom: MediaQuery.of(context).padding.bottom + 20,
            left: 16,
            right: 16,
            child: Center(
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                decoration: BoxDecoration(
                  color: Colors.black.withValues(alpha: 0.65),
                  borderRadius: BorderRadius.circular(999),
                ),
                child: Text(
                  '${d.displayName} · Peak ${(d.confidence * 100).round()}% · Pinch to zoom',
                  style: const TextStyle(fontSize: 12, color: Colors.white),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
