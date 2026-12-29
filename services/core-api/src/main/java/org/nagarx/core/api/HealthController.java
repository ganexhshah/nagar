package org.nagarx.core.api;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.time.Instant;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/health")
public class HealthController {
    private final JdbcTemplate jdbc;

    public HealthController(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    @GetMapping("/live")
    public Map<String, Object> live() {
        return Map.of("status", "UP", "service", "nagarx-core-api", "timestamp", Instant.now().toString());
    }

    @GetMapping("/ready")
    public Map<String, Object> ready() {
        String postgisVersion = jdbc.queryForObject("SELECT PostGIS_Version()", String.class);
        return Map.of("status", "READY", "postgis", postgisVersion, "timestamp", Instant.now().toString());
    }
}
