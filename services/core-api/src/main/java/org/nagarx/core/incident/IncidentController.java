package org.nagarx.core.incident;

import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.*;

@RestController
@RequestMapping("/api/v1")
public class IncidentController {

    private static final Map<String, Set<String>> ALLOWED_TRANSITIONS = Map.of(
            "reported", Set.of("verified", "rejected"),
            "verified", Set.of("assigned", "rejected"),
            "assigned", Set.of("in_progress", "rejected"),
            "in_progress", Set.of("repaired_pending_verification"),
            "repaired_pending_verification", Set.of("resolved", "reopened"),
            "resolved", Set.of("reopened"),
            "reopened", Set.of("assigned", "in_progress")
    );

    private final JdbcTemplate jdbc;

    public IncidentController(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public record CreateIncidentRequest(
            @NotBlank String className,
            @NotBlank String title,
            String description,
            @NotNull @DecimalMin("-90.0") @DecimalMax("90.0") Double latitude,
            @NotNull @DecimalMin("-180.0") @DecimalMax("180.0") Double longitude,
            Double locationAccuracyM,
            String severity
    ) {}

    public record TransitionRequest(
            @NotBlank String toStatus,
            @NotBlank String reason
    ) {}

    @GetMapping("/incidents")
    public Map<String, Object> listIncidents(
            @RequestParam(required = false) String status,
            @RequestParam(required = false, name = "class") String className,
            @RequestParam(required = false) Double nearLat,
            @RequestParam(required = false) Double nearLon,
            @RequestParam(defaultValue = "500") double radiusMeters,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "25") int size
    ) {
        int safeSize = Math.min(Math.max(size, 1), 100);
        int offset = Math.max(page, 0) * safeSize;

        StringBuilder sql = new StringBuilder("""
                SELECT id, incident_code, class_name, title, description,
                       latitude, longitude, location_accuracy_m, severity, status,
                       created_at, updated_at, resolved_at
                FROM incidents
                WHERE 1=1
                """);
        List<Object> params = new ArrayList<>();

        if (status != null && !status.isBlank()) {
            sql.append(" AND status = ?");
            params.add(status);
        }
        if (className != null && !className.isBlank()) {
            sql.append(" AND class_name = ?");
            params.add(className);
        }
        if (nearLat != null && nearLon != null) {
            sql.append(" AND ST_DWithin(location, ST_SetSRID(ST_MakePoint(?, ?), 4326)::geography, ?)");
            params.add(nearLon);
            params.add(nearLat);
            params.add(radiusMeters);
        }

        sql.append(" ORDER BY created_at DESC LIMIT ? OFFSET ?");
        params.add(safeSize);
        params.add(offset);

        List<Map<String, Object>> items = jdbc.queryForList(sql.toString(), params.toArray());
        return Map.of(
                "items", items,
                "page", page,
                "size", safeSize,
                "totalItems", items.size()
        );
    }

    @PostMapping("/incidents")
    @ResponseStatus(HttpStatus.CREATED)
    @Transactional
    public Map<String, Object> createIncident(@Valid @RequestBody CreateIncidentRequest req) {
        UUID id = UUID.randomUUID();
        String code = "NGX-" + id.toString().substring(0, 8).toUpperCase();

        jdbc.update("""
                INSERT INTO incidents (
                    id, incident_code, class_name, title, description,
                    latitude, longitude, location, location_accuracy_m, severity, status
                ) VALUES (
                    ?, ?, ?, ?, ?,
                    ?, ?, ST_SetSRID(ST_MakePoint(?, ?), 4326)::geography, ?, ?, 'reported'
                )
                """,
                id, code, req.className(), req.title(), req.description(),
                req.latitude(), req.longitude(), req.longitude(), req.latitude(),
                req.locationAccuracyM(), req.severity()
        );

        jdbc.update("""
                INSERT INTO incident_events (incident_id, event_type, new_value, reason)
                VALUES (?, 'created', ?::jsonb, 'Incident created via API')
                """,
                id, "{\"status\":\"reported\"}"
        );

        return Map.of(
                "id", id,
                "incidentCode", code,
                "status", "reported",
                "createdAt", Instant.now().toString()
        );
    }

    @PostMapping("/incidents/{id}/transitions")
    @Transactional
    public Map<String, Object> transitionIncident(
            @PathVariable UUID id,
            @Valid @RequestBody TransitionRequest req
    ) {
        String currentStatus = jdbc.queryForObject(
                "SELECT status FROM incidents WHERE id = ?", String.class, id
        );
        Set<String> allowed = ALLOWED_TRANSITIONS.getOrDefault(currentStatus, Set.of());
        if (!allowed.contains(req.toStatus())) {
            throw new IllegalStateException(
                    "Transition from '" + currentStatus + "' to '" + req.toStatus() + "' is not allowed."
            );
        }

        jdbc.update("""
                UPDATE incidents
                SET status = ?,
                    updated_at = NOW(),
                    resolved_at = CASE WHEN ? = 'resolved' THEN NOW() ELSE resolved_at END
                WHERE id = ?
                """,
                req.toStatus(), req.toStatus(), id
        );

        jdbc.update("""
                INSERT INTO incident_events (incident_id, event_type, old_value, new_value, reason)
                VALUES (?, 'status_changed', ?::jsonb, ?::jsonb, ?)
                """,
                id,
                "{\"status\":\"" + currentStatus + "\"}",
                "{\"status\":\"" + req.toStatus() + "\"}",
                req.reason()
        );

        return Map.of("id", id, "fromStatus", currentStatus, "toStatus", req.toStatus());
    }

    @GetMapping("/incidents/{id}/events")
    public List<Map<String, Object>> getEvents(@PathVariable UUID id) {
        return jdbc.queryForList("""
                SELECT id, incident_id, actor_user_id, event_type, old_value, new_value, reason, created_at
                FROM incident_events
                WHERE incident_id = ?
                ORDER BY created_at ASC
                """, id);
    }

    @GetMapping("/map/incidents")
    public Map<String, Object> mapIncidents(@RequestParam(required = false) String status) {
        String sql = status == null || status.isBlank()
                ? "SELECT id, incident_code, class_name, title, latitude, longitude, location_accuracy_m, status, created_at FROM incidents ORDER BY created_at DESC LIMIT 500"
                : "SELECT id, incident_code, class_name, title, latitude, longitude, location_accuracy_m, status, created_at FROM incidents WHERE status = ? ORDER BY created_at DESC LIMIT 500";
        List<Map<String, Object>> rows = (status == null || status.isBlank())
                ? jdbc.queryForList(sql)
                : jdbc.queryForList(sql, status);

        List<Map<String, Object>> features = rows.stream().map(r -> Map.<String, Object>of(
                "type", "Feature",
                "geometry", Map.of(
                        "type", "Point",
                        "coordinates", List.of(r.get("longitude"), r.get("latitude"))
                ),
                "properties", Map.of(
                        "id", r.get("id"),
                        "incident_code", r.get("incident_code"),
                        "class_name", r.get("class_name"),
                        "title", r.get("title"),
                        "accuracy_meters", r.get("location_accuracy_m") == null ? 0 : r.get("location_accuracy_m"),
                        "status", r.get("status"),
                        "created_at", r.get("created_at").toString()
                )
        )).toList();

        return Map.of("type", "FeatureCollection", "features", features);
    }
}
