import 'dart:io';
import 'package:flutter/material.dart';
import '../services/live_ride_service.dart';
import 'detection_detail_screen.dart';

class RideSummaryScreen extends StatelessWidget {
  final DateTime startedAt;
  final DateTime endedAt;
  final int framesScanned;
  final int offlineQueued;
  final List<RideDetectionEvent> detections;
  final LiveRideService rideService;

  const RideSummaryScreen({
    super.key,
    required this.startedAt,
    required this.endedAt,
    required this.framesScanned,
    required this.offlineQueued,
    required this.detections,
    required this.rideService,
  });

  String _formatDuration(Duration d) {
    final mins = d.inMinutes.remainder(60).toString().padLeft(2, '0');
    final secs = d.inSeconds.remainder(60).toString().padLeft(2, '0');
    return d.inHours > 0 ? '${d.inHours}:$mins:$secs' : '$mins:$secs';
  }

  @override
  Widget build(BuildContext context) {
    final duration = endedAt.difference(startedAt);

    return Scaffold(
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        title: const Text(
          'Ride Summary',
          style: TextStyle(fontWeight: FontWeight.w600),
        ),
      ),
      body: Column(
        children: [
          // Clean 3-stat strip
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
            child: Container(
              padding: const EdgeInsets.symmetric(vertical: 16),
              decoration: BoxDecoration(
                color: const Color(0xFF111827),
                borderRadius: BorderRadius.circular(16),
              ),
              child: Row(
                children: [
                  _Metric(label: 'Duration', value: _formatDuration(duration)),
                  _Metric(label: 'Scanned', value: '$framesScanned'),
                  _Metric(
                    label: 'Detected',
                    value: '${detections.length}',
                    accent: detections.isNotEmpty,
                  ),
                ],
              ),
            ),
          ),

          // Clean list of unique detections
          Expanded(
            child: detections.isEmpty
                ? const Center(
                    child: Text(
                      'No road damage detected on this ride.',
                      style: TextStyle(color: Colors.white54),
                    ),
                  )
                : ListView.separated(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    itemCount: detections.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 10),
                    itemBuilder: (context, index) {
                      final d = detections[index];
                      final hasThumb = d.snapshotPath != null &&
                          File(d.snapshotPath!).existsSync();
                      final locStr = (d.latitude != null && d.longitude != null)
                          ? '${d.latitude!.toStringAsFixed(4)}, ${d.longitude!.toStringAsFixed(4)}'
                          : 'No GPS';

                      return InkWell(
                        borderRadius: BorderRadius.circular(14),
                        onTap: () => showDetectionDetailSheet(
                          context: context,
                          detection: d,
                          rideService: rideService,
                        ),
                        child: Container(
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: const Color(0xFF111827),
                            borderRadius: BorderRadius.circular(14),
                          ),
                          child: Row(
                            children: [
                              ClipRRect(
                                borderRadius: BorderRadius.circular(10),
                                child: hasThumb
                                    ? Image.file(
                                        File(d.snapshotPath!),
                                        width: 56,
                                        height: 56,
                                        fit: BoxFit.cover,
                                      )
                                    : Container(
                                        width: 56,
                                        height: 56,
                                        color: const Color(0xFF1F2937),
                                        child: const Icon(Icons.warning_amber),
                                      ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      d.displayName,
                                      style: const TextStyle(
                                        fontWeight: FontWeight.w600,
                                        fontSize: 15,
                                      ),
                                    ),
                                    const SizedBox(height: 3),
                                    Text(
                                      'Peak ${(d.confidence * 100).round()}%'
                                      '${d.seenCount > 1 ? " · ${d.seenCount}x" : ""}'
                                      ' · $locStr',
                                      style: const TextStyle(
                                        fontSize: 12,
                                        color: Colors.white60,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              Icon(
                                d.incidentLogged
                                    ? Icons.check_circle
                                    : Icons.chevron_right,
                                size: 20,
                                color: d.incidentLogged
                                    ? const Color(0xFF22C55E)
                                    : Colors.white38,
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
          ),

          // Single clean bottom CTA
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: SizedBox(
                width: double.infinity,
                child: FilledButton(
                  style: FilledButton.styleFrom(
                    padding: const EdgeInsets.symmetric(vertical: 15),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                    ),
                  ),
                  onPressed: () => Navigator.of(context).pop(),
                  child: const Text(
                    'Done',
                    style: TextStyle(fontWeight: FontWeight.w600, fontSize: 15),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _Metric extends StatelessWidget {
  final String label;
  final String value;
  final bool accent;

  const _Metric({
    required this.label,
    required this.value,
    this.accent = false,
  });

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(
        children: [
          Text(
            value,
            style: TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.bold,
              color: accent ? const Color(0xFFEF4444) : Colors.white,
            ),
          ),
          const SizedBox(height: 2),
          Text(label, style: const TextStyle(fontSize: 12, color: Colors.white54)),
        ],
      ),
    );
  }
}
