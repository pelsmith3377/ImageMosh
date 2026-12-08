#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_bands;        // Elevation band count (4..32)
uniform float u_line_width;   // Contour line thickness (0.05..0.5)
uniform float u_scroll_speed; // Elevation scroll speed (-3.0..3.0)

float luma(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

vec3 rainbow(float t) {
    return 0.48 + 0.44 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67)));
}

void main() {
    vec2 px = 1.0 / max(u_resolution, vec2(1.0));
    vec3 col = clamp(texture(u_tex, v_uv).rgb, 0.0, 1.2);

    // Slightly smoothed luminance for clean continuous elevation contours
    float l = luma(col) * 0.5
            + luma(texture(u_tex, clamp(v_uv + vec2(px.x, 0.0), 0.0, 1.0)).rgb) * 0.125
            + luma(texture(u_tex, clamp(v_uv - vec2(px.x, 0.0), 0.0, 1.0)).rgb) * 0.125
            + luma(texture(u_tex, clamp(v_uv + vec2(0.0, px.y), 0.0, 1.0)).rgb) * 0.125
            + luma(texture(u_tex, clamp(v_uv - vec2(0.0, px.y), 0.0, 1.0)).rgb) * 0.125;

    float phase = clamp(l, 0.0, 1.0) * u_bands + u_time * u_scroll_speed * 0.45;
    float frac_band = fract(phase);
    float dist_edge = min(frac_band, 1.0 - frac_band);
    float width = clamp(u_line_width * 0.32, 0.012, 0.18);
    float line = 1.0 - smoothstep(width * 0.35, width, dist_edge);

    // Energy-safe rainbow contour lines (no unbounded additive gain in feedback)
    float band_id = floor(phase) / max(u_bands, 1.0);
    vec3 contour_col = rainbow(band_id + u_time * 0.08);

    vec3 out_rgb = mix(col * 0.96, contour_col, line * 0.34);
    out_rgb = out_rgb / (1.0 + max(out_rgb - 0.90, 0.0) * 0.8);

    fragColor = vec4(clamp(out_rgb, 0.0, 1.05), 1.0);
}
