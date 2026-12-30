import 'dart:convert';
import 'dart:io';
import 'package:geolocator/geolocator.dart';
import 'package:http/http.dart' as http;
import 'package:path_provider/path_provider.dart';

class RideDetectionEvent {
  final String className;
  final String displayName;
  double confidence; // Peak confidence across sightings of this unique defect
  final List<double> bboxXyxy; // [x1, y1, x2, y2] in source frame pixels
  final int frameWidth;
  final int frameHeight;
  final double? latitude;
  final double? longitude;
  final double? accuracyMeters;
  final DateTime capturedAtUtc;
  DateTime lastSeenAtUtc;
  int seenCount;
  bool incidentLogged;
  String? snapshotPath; // Saved road photo snapshot for the Details screen

  RideDetectionEvent({
    required this.className,
    required this.displayName,
    required this.confidence,
    this.bboxXyxy = const [],
    this.frameWidth = 1,
    this.frameHeight = 1,
    this.latitude,
    this.longitude,
    this.accuracyMeters,
    required this.capturedAtUtc,
    DateTime? lastSeenAtUtc,
    this.seenCount = 1,
    this.incidentLogged = false,
    this.snapshotPath,
  }) : lastSeenAtUtc = lastSeenAtUtc ?? capturedAtUtc;
}

class FrameSyncResult {
  final bool onlineSuccess;
  final bool savedOffline;
  final List<RideDetectionEvent> detections;
  final String? error;

  const FrameSyncResult({
    required this.onlineSuccess,
    required this.savedOffline,
    this.detections = const [],
    this.error,
  });
}

class GpsStatusResult {
  final bool granted;
  final bool serviceDisabled;
  final bool permanentlyDenied;
  final String message;
  final Position? position;

  const GpsStatusResult({
    required this.granted,
    this.serviceDisabled = false,
    this.permanentlyDenied = false,
    required this.message,
    this.position,
  });
}

/// Sends auto-captured road frames to NAGAR-X AI Worker (/infer/image) and
/// reports deduplicated candidate incidents to Core API (/api/v1/incidents),
/// falling back to a local disk queue when offline.
class LiveRideService {
  String aiWorkerBaseUrl;
  String coreApiBaseUrl;

  LiveRideService({
    required this.aiWorkerBaseUrl,
    required this.coreApiBaseUrl,
  });

  /// Requests permission, checks GPS service, and returns an immediate cached or live fix
  /// (using fused Wi-Fi/cell + GPS with LocationManager fallback so it works indoors too).
  Future<GpsStatusResult> initAndGetFix() async {
    final enabled = await Geolocator.isLocationServiceEnabled();
    if (!enabled) {
      return const GpsStatusResult(
        granted: false,
        serviceDisabled: true,
        message: 'Tap to enable GPS',
      );
    }

    var perm = await Geolocator.checkPermission();
    if (perm == LocationPermission.denied) {
      perm = await Geolocator.requestPermission();
    }
    if (perm == LocationPermission.deniedForever) {
      return const GpsStatusResult(
        granted: false,
        permanentlyDenied: true,
        message: 'Allow Location',
      );
    }
    if (perm == LocationPermission.denied) {
      return const GpsStatusResult(
        granted: false,
        message: 'Allow Location',
      );
    }

    // 1. Instant cached fix if available
    Position? pos = await Geolocator.getLastKnownPosition();

    // 2. Fast fused Wi-Fi/cell + GPS fix (works indoors)
    if (pos == null) {
      try {
        pos = await Geolocator.getCurrentPosition(
          locationSettings: AndroidSettings(
            accuracy: LocationAccuracy.medium,
            timeLimit: const Duration(seconds: 6),
          ),
        );
      } catch (_) {}
    }

    // 3. Fallback to Android Network LocationManager if Play Services timed out
    if (pos == null) {
      try {
        pos = await Geolocator.getCurrentPosition(
          locationSettings: AndroidSettings(
            accuracy: LocationAccuracy.low,
            forceLocationManager: true,
            timeLimit: const Duration(seconds: 6),
          ),
        );
      } catch (_) {}
    }

    return GpsStatusResult(
      granted: true,
      message: pos != null ? 'GPS locked' : 'Locating...',
      position: pos,
    );
  }

  Stream<Position> gpsStream() {
    return Geolocator.getPositionStream(
      locationSettings: AndroidSettings(
        accuracy: LocationAccuracy.medium,
        distanceFilter: 0,
        intervalDuration: const Duration(seconds: 2),
      ),
    );
  }

  Future<Directory> _offlineDir() async {
    final base = await getApplicationDocumentsDirectory();
    final dir = Directory('${base.path}/offline_ride_queue');
    if (!await dir.exists()) {
      await dir.create(recursive: true);
    }
    return dir;
  }

  Future<String?> saveDetectionSnapshot(File sourceImage, DateTime ts) async {
    try {
      final base = await getTemporaryDirectory();
      final dir = Directory('${base.path}/ride_snapshots');
      if (!await dir.exists()) {
        await dir.create(recursive: true);
      }
      final dst = '${dir.path}/det_${ts.millisecondsSinceEpoch}.jpg';
      await sourceImage.copy(dst);
      return dst;
    } catch (_) {
      return null;
    }
  }

  Future<int> offlineQueueCount() async {
    final dir = await _offlineDir();
    final entries = await dir.list().toList();
    return entries.where((e) => e.path.endsWith('.json')).length;
  }

  Future<void> _saveOffline({
    required File imageFile,
    required DateTime capturedAtUtc,
    Position? position,
  }) async {
    final dir = await _offlineDir();
    final id = 'ride_${capturedAtUtc.millisecondsSinceEpoch}';
    final savedImg = await imageFile.copy('${dir.path}/$id.jpg');
    final meta = {
      'id': id,
      'image_path': savedImg.path,
      'captured_at': capturedAtUtc.toUtc().toIso8601String(),
      if (position != null) 'latitude': position.latitude,
      if (position != null) 'longitude': position.longitude,
      if (position != null) 'accuracy_meters': position.accuracy,
    };
    await File('${dir.path}/$id.json').writeAsString(jsonEncode(meta));
  }

  Future<FrameSyncResult> processCapturedFrame({
    required File imageFile,
    required DateTime capturedAtUtc,
    Position? position,
  }) async {
    try {
      final uri = Uri.parse('$aiWorkerBaseUrl/infer/image');
      final request = http.MultipartRequest('POST', uri);
      request.files.add(
        await http.MultipartFile.fromPath('file', imageFile.path),
      );
      request.fields['captured_at'] = capturedAtUtc.toUtc().toIso8601String();
      if (position != null) {
        request.fields['latitude'] = position.latitude.toString();
        request.fields['longitude'] = position.longitude.toString();
        request.fields['accuracy_meters'] = position.accuracy.toString();
      }

      final streamed = await request.send().timeout(const Duration(seconds: 10));
      final body = await streamed.stream.bytesToString();
      if (streamed.statusCode != 200) {
        await _saveOffline(
          imageFile: imageFile,
          capturedAtUtc: capturedAtUtc,
          position: position,
        );
        return FrameSyncResult(
          onlineSuccess: false,
          savedOffline: true,
          error: 'AI Worker HTTP ${streamed.statusCode}',
        );
      }

      final decoded = jsonDecode(body) as Map<String, dynamic>;
      final report = decoded['report'] as Map<String, dynamic>? ?? {};
      final frames = (report['frames'] as List<dynamic>? ?? []);
      final events = <RideDetectionEvent>[];

      for (final f in frames) {
        final fMap = f as Map<String, dynamic>;
        final fw = (fMap['width'] as num?)?.toInt() ?? 1;
        final fh = (fMap['height'] as num?)?.toInt() ?? 1;
        final dets = (fMap['detections'] as List<dynamic>? ?? []);
        for (final d in dets) {
          final dMap = d as Map<String, dynamic>;
          final cls = dMap['class_name'] as String? ?? 'pothole';
          final disp = dMap['display_name'] as String? ?? cls;
          final conf = (dMap['confidence'] as num?)?.toDouble() ?? 0.0;
          final rawBox = (dMap['bbox_xyxy'] as List<dynamic>? ?? [])
              .map((v) => (v as num).toDouble())
              .toList();

          events.add(
            RideDetectionEvent(
              className: cls,
              displayName: disp,
              confidence: conf,
              bboxXyxy: rawBox,
              frameWidth: fw > 0 ? fw : 1,
              frameHeight: fh > 0 ? fh : 1,
              latitude: position?.latitude,
              longitude: position?.longitude,
              accuracyMeters: position?.accuracy,
              capturedAtUtc: capturedAtUtc,
            ),
          );
        }
      }

      return FrameSyncResult(
        onlineSuccess: true,
        savedOffline: false,
        detections: events,
      );
    } catch (e) {
      await _saveOffline(
        imageFile: imageFile,
        capturedAtUtc: capturedAtUtc,
        position: position,
      );
      return FrameSyncResult(
        onlineSuccess: false,
        savedOffline: true,
        error: 'Offline — queued locally ($e)',
      );
    }
  }

  RideDetectionEvent? findDuplicate(
    RideDetectionEvent incoming,
    List<RideDetectionEvent> uniqueHistory, {
    double dedupRadiusMeters = 15.0,
    int stationaryWindowSeconds = 12,
  }) {
    for (final existing in uniqueHistory.reversed) {
      if (existing.className != incoming.className) continue;

      final dtSec = incoming.capturedAtUtc
          .difference(existing.lastSeenAtUtc)
          .inSeconds
          .abs();

      if (incoming.latitude != null &&
          incoming.longitude != null &&
          existing.latitude != null &&
          existing.longitude != null) {
        final distM = Geolocator.distanceBetween(
          existing.latitude!,
          existing.longitude!,
          incoming.latitude!,
          incoming.longitude!,
        );
        final effectiveRadius = dedupRadiusMeters.clamp(
          10.0,
          (incoming.accuracyMeters ?? 10.0) + 10.0,
        );
        if (distM <= effectiveRadius) {
          return existing;
        }
      } else if (dtSec <= stationaryWindowSeconds) {
        return existing;
      }
    }
    return null;
  }

  Future<bool> reportCandidateIncident(RideDetectionEvent event) async {
    if (event.latitude == null || event.longitude == null) return false;
    try {
      final res = await http
          .post(
            Uri.parse('$coreApiBaseUrl/incidents'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'className': event.className,
              'title':
                  'Live Ride: ${event.displayName} (${(event.confidence * 100).round()}%)',
              'description':
                  'Auto-captured in Live Ride Mode (seen ${event.seenCount}x; pending human verification).',
              'latitude': event.latitude,
              'longitude': event.longitude,
              'locationAccuracyM': event.accuracyMeters,
            }),
          )
          .timeout(const Duration(seconds: 6));
      return res.statusCode == 201 || res.statusCode == 200;
    } catch (_) {
      return false;
    }
  }

  Future<int> flushOfflineQueue() async {
    final dir = await _offlineDir();
    final jsonFiles = (await dir.list().toList())
        .whereType<File>()
        .where((f) => f.path.endsWith('.json'))
        .toList();

    int synced = 0;
    final offlineUnique = <RideDetectionEvent>[];
    for (final metaFile in jsonFiles) {
      try {
        final meta =
            jsonDecode(await metaFile.readAsString()) as Map<String, dynamic>;
        final imgFile = File(meta['image_path'] as String);
        if (!await imgFile.exists()) {
          await metaFile.delete();
          continue;
        }
        final lat = (meta['latitude'] as num?)?.toDouble();
        final lon = (meta['longitude'] as num?)?.toDouble();
        final acc = (meta['accuracy_meters'] as num?)?.toDouble();
        final pos = (lat != null && lon != null)
            ? Position(
                latitude: lat,
                longitude: lon,
                timestamp: DateTime.parse(meta['captured_at'] as String),
                accuracy: acc ?? 15.0,
                altitude: 0,
                altitudeAccuracy: 0,
                heading: 0,
                headingAccuracy: 0,
                speed: 0,
                speedAccuracy: 0,
              )
            : null;

        final result = await processCapturedFrame(
          imageFile: imgFile,
          capturedAtUtc: DateTime.parse(meta['captured_at'] as String),
          position: pos,
        );
        if (result.onlineSuccess) {
          for (final det in result.detections) {
            final dup = findDuplicate(det, offlineUnique);
            if (dup == null) {
              det.incidentLogged = await reportCandidateIncident(det);
              offlineUnique.add(det);
            }
          }
          await metaFile.delete();
          await imgFile.delete();
          synced += 1;
        }
      } catch (_) {}
    }
    return synced;
  }
}
