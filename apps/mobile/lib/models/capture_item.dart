class CaptureLocation {
  final double latitude;
  final double longitude;
  final double? accuracyMeters;

  const CaptureLocation({
    required this.latitude,
    required this.longitude,
    this.accuracyMeters,
  });

  Map<String, dynamic> toJson() => {
        'latitude': latitude,
        'longitude': longitude,
        'accuracyMeters': accuracyMeters,
      };
}

class PendingCapture {
  final String idempotencyKey;
  final String fileName;
  final String mediaType;
  final String contentType;
  final int sizeBytes;
  final String sha256;
  final DateTime capturedAtUtc;
  final CaptureLocation? location;
  String status; // pending | uploading | queued | failed

  PendingCapture({
    required this.idempotencyKey,
    required this.fileName,
    required this.mediaType,
    required this.contentType,
    required this.sizeBytes,
    required this.sha256,
    required this.capturedAtUtc,
    this.location,
    this.status = 'pending',
  });

  Map<String, dynamic> toUploadPayload() => {
        'mediaType': mediaType,
        'fileName': fileName,
        'contentType': contentType,
        'sizeBytes': sizeBytes,
        'sha256': sha256,
        'capturedAt': capturedAtUtc.toUtc().toIso8601String(),
        if (location != null) 'location': location!.toJson(),
      };
}
