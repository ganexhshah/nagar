import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/capture_item.dart';

/// Offline-tolerant upload queue using Idempotency-Key retries against /api/v1/uploads.
class OfflineUploadQueue {
  final String apiBaseUrl;
  final List<PendingCapture> _items = [];

  OfflineUploadQueue({required this.apiBaseUrl});

  List<PendingCapture> get items => List.unmodifiable(_items);

  void enqueue(PendingCapture capture) {
    _items.insert(0, capture);
  }

  Future<int> flushPending() async {
    int uploaded = 0;
    for (final item in _items) {
      if (item.status == 'queued') continue;
      item.status = 'uploading';
      try {
        final response = await http
            .post(
              Uri.parse('$apiBaseUrl/uploads'),
              headers: {
                'Content-Type': 'application/json',
                'Idempotency-Key': item.idempotencyKey,
              },
              body: jsonEncode(item.toUploadPayload()),
            )
            .timeout(const Duration(seconds: 8));

        if (response.statusCode == 201 || response.statusCode == 200) {
          item.status = 'queued';
          uploaded += 1;
        } else {
          item.status = 'failed';
        }
      } catch (_) {
        // Keep in local queue when offline for safe idempotent retry
        item.status = 'pending';
      }
    }
    return uploaded;
  }
}
