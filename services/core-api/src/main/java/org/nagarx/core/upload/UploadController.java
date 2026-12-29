package org.nagarx.core.upload;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Positive;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/uploads")
public class UploadController {

    private final JdbcTemplate jdbc;

    public UploadController(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public record LocationPayload(Double latitude, Double longitude, Double accuracyMeters) {}

    public record CreateUploadRequest(
            @NotBlank String mediaType,
            @NotBlank String fileName,
            @NotBlank String contentType,
            @Positive long sizeBytes,
            @NotBlank String sha256,
            String capturedAt,
            LocationPayload location
    ) {}

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Map<String, Object> createUpload(
            @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey,
            @Valid @RequestBody CreateUploadRequest req
    ) {
        if (idempotencyKey != null && !idempotencyKey.isBlank()) {
            List<Map<String, Object>> existing = jdbc.queryForList(
                    "SELECT id, upload_status FROM media_assets WHERE idempotency_key = ?",
                    idempotencyKey
            );
            if (!existing.isEmpty()) {
                return Map.of(
                        "uploadId", existing.getFirst().get("id"),
                        "status", existing.getFirst().get("upload_status"),
                        "idempotentReplay", true
                );
            }
        }

        UUID uploadId = UUID.randomUUID();
        String storageKey = "uploads/" + uploadId + "/" + req.fileName().replaceAll("[^a-zA-Z0-9._-]", "_");
        Double lat = req.location() != null ? req.location().latitude() : null;
        Double lon = req.location() != null ? req.location().longitude() : null;
        Double acc = req.location() != null ? req.location().accuracyMeters() : null;

        if (lat != null && lon != null) {
            jdbc.update("""
                    INSERT INTO media_assets (
                        id, idempotency_key, storage_key, media_type, content_type,
                        size_bytes, sha256, latitude, longitude, location, gps_accuracy_m, upload_status
                    ) VALUES (
                        ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ST_SetSRID(ST_MakePoint(?, ?), 4326)::geography, ?, 'created'
                    )
                    """,
                    uploadId, idempotencyKey, storageKey, req.mediaType(), req.contentType(),
                    req.sizeBytes(), req.sha256(), lat, lon, lon, lat, acc
            );
        } else {
            jdbc.update("""
                    INSERT INTO media_assets (
                        id, idempotency_key, storage_key, media_type, content_type,
                        size_bytes, sha256, upload_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'created')
                    """,
                    uploadId, idempotencyKey, storageKey, req.mediaType(), req.contentType(),
                    req.sizeBytes(), req.sha256()
            );
        }

        return Map.of(
                "uploadId", uploadId,
                "storageKey", storageKey,
                "status", "created",
                "expiresAt", Instant.now().plus(15, ChronoUnit.MINUTES).toString()
        );
    }

    @PostMapping("/{uploadId}/complete")
    public Map<String, Object> completeUpload(@PathVariable UUID uploadId) {
        jdbc.update("UPDATE media_assets SET upload_status = 'queued' WHERE id = ?", uploadId);
        return Map.of("uploadId", uploadId, "status", "queued");
    }

    @GetMapping("/{uploadId}")
    public Map<String, Object> getUploadStatus(@PathVariable UUID uploadId) {
        return jdbc.queryForMap(
                "SELECT id, media_type, upload_status, privacy_status, latitude, longitude, gps_accuracy_m, uploaded_at FROM media_assets WHERE id = ?",
                uploadId
        );
    }
}
