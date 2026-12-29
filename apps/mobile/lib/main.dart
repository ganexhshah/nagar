import 'package:flutter/material.dart';
import 'models/capture_item.dart';
import 'services/offline_queue.dart';

void main() {
  runApp(const NagarMobileApp());
}

class NagarMobileApp extends StatelessWidget {
  const NagarMobileApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'NAGAR-X Capture',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF2563EB),
          brightness: Brightness.dark,
        ),
        useMaterial3: true,
      ),
      home: const CaptureHomePage(),
    );
  }
}

class CaptureHomePage extends StatefulWidget {
  const CaptureHomePage({super.key});

  @override
  State<CaptureHomePage> createState() => _CaptureHomePageState();
}

class _CaptureHomePageState extends State<CaptureHomePage> {
  final OfflineUploadQueue _queue = OfflineUploadQueue(
    apiBaseUrl: const String.fromEnvironment(
      'NAGAR_API_BASE_URL',
      defaultValue: 'http://10.0.2.2:8080/api/v1',
    ),
  );

  bool _consentAccepted = false;
  bool _syncing = false;
  int _captureCounter = 0;

  void _recordRoadObservation() {
    if (!_consentAccepted) return;
    _captureCounter += 1;
    final now = DateTime.now().toUtc();
    final item = PendingCapture(
      idempotencyKey: 'mobile-${now.millisecondsSinceEpoch}-$_captureCounter',
      fileName: 'road_capture_${_captureCounter.toString().padLeft(3, '0')}.jpg',
      mediaType: 'image',
      contentType: 'image/jpeg',
      sizeBytes: 245000,
      sha256: 'pending-device-hash-$_captureCounter',
      capturedAtUtc: now,
      // Replace with geolocator plugin fix during Android/iOS device integration
      location: const CaptureLocation(
        latitude: 27.7001,
        longitude: 85.3330,
        accuracyMeters: 9.5,
      ),
    );
    setState(() => _queue.enqueue(item));
  }

  Future<void> _syncQueue() async {
    setState(() => _syncing = true);
    final count = await _queue.flushPending();
    if (!mounted) return;
    setState(() => _syncing = false);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Synced $count observation(s) to Core API.')),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('NAGAR-X Field Capture'),
        actions: [
          IconButton(
            onPressed: _syncing ? null : _syncQueue,
            icon: const Icon(Icons.cloud_upload_outlined),
            tooltip: 'Sync offline queue',
          ),
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Card(
              child: CheckboxListTile(
                value: _consentAccepted,
                onChanged: (v) => setState(() => _consentAccepted = v ?? false),
                title: const Text('Privacy & Road-Only Capture Notice'),
                subtitle: const Text(
                  'No audio is recorded. Avoid capturing faces or licence plates unnecessarily.',
                ),
              ),
            ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: _consentAccepted ? _recordRoadObservation : null,
              icon: const Icon(Icons.camera_alt_outlined),
              label: const Text('Capture Road Observation (Offline-Safe)'),
            ),
            const SizedBox(height: 16),
            Text(
              'Local Upload Queue (${_queue.items.length})',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            Expanded(
              child: _queue.items.isEmpty
                  ? const Center(
                      child: Text('No pending captures. Accept notice and capture a road image.'),
                    )
                  : ListView.builder(
                      itemCount: _queue.items.length,
                      itemBuilder: (context, index) {
                        final c = _queue.items[index];
                        final loc = c.location;
                        final locText = loc != null
                            ? '${loc.latitude.toStringAsFixed(5)}, ${loc.longitude.toStringAsFixed(5)} (±${loc.accuracyMeters ?? "?"}m)'
                            : 'No GPS fix';
                        return ListTile(
                          leading: const Icon(Icons.photo_camera_back_outlined),
                          title: Text(c.fileName),
                          subtitle: Text('$locText • ${c.capturedAtUtc.toIso8601String()}'),
                          trailing: Chip(label: Text(c.status)),
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
    );
  }
}
