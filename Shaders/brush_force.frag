#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform vec2 u_brush_pos;    // Normalized UV [0, 1]
uniform vec2 u_brush_delta;  // Frame-to-frame UV drag delta
uniform float u_brush_active; // 0.0..1.0 (supports smooth release decay)
uniform float u_brush_radius; // Normalized radius (e.g. 0.05..0.45)
uniform float u_brush_strength; // 0.0..2.0
uniform float u_brush_swirl;  // Swirl twist amount

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    if (u_brush_active <= 0.001) {
        fragColor = texture(u_tex, v_uv);
        return;
    }

    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    vec2 diff = v_uv - u_brush_pos;
    vec2 aspect_diff = vec2(diff.x * aspect, diff.y);
    float dist = length(aspect_diff);

    float radius = max(u_brush_radius, 0.01);
    float falloff = smoothstep(radius, 0.0, dist);
    float weight = falloff * falloff * u_brush_active * u_brush_strength;

    // Directional smudge (pull pixels along drag vector)
    vec2 smudge_offset = -u_brush_delta * weight * 1.35;

    // Live polar vortex swirl around cursor
    float angle = weight * u_brush_swirl * 0.45;
    float s = sin(angle);
    float c = cos(angle);
    vec2 rotated = vec2(
        aspect_diff.x * c - aspect_diff.y * s,
        aspect_diff.x * s + aspect_diff.y * c
    );
    vec2 swirl_uv = u_brush_pos + vec2(rotated.x / aspect, rotated.y);

    vec2 sample_uv = mirrorUV(swirl_uv + smudge_offset);
    fragColor = texture(u_tex, sample_uv);
}
