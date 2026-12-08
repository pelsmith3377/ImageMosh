#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_strength;  // Melt smear speed / distance (0..1)
uniform float u_angle;     // Melt direction in degrees (0..360, 270 = downward)
uniform float u_threshold; // Luminance threshold for melting (0..1)
uniform float u_streak;    // Directional streak persistence (0..1)

float luma(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    float rad = radians(u_angle);
    vec2 dir = vec2(cos(rad), sin(rad));
    // Perpendicular coordinate for organic drip columns
    vec2 perp = vec2(-dir.y, dir.x);
    float col_coord = dot(v_uv * u_resolution, perp);
    float drip_var = 0.55 + 0.9 * hash12(vec2(floor(col_coord * 0.35), 11.7 + floor(u_time * 1.5) * 0.03));

    vec4 curr = texture(u_tex, v_uv);
    float l_curr = luma(curr.rgb);

    // Sample upstream along melt direction (pulling bright pixels into current pixel)
    float step_len = (0.0025 + u_strength * 0.016) * drip_var;
    vec2 upstream_uv = mirrorUV(v_uv - dir * step_len);
    vec4 upstream = texture(u_tex, upstream_uv);
    float l_up = luma(upstream.rgb);

    // Second wider tap for silky viscous streaks
    vec2 upstream2_uv = mirrorUV(v_uv - dir * (step_len * 2.1));
    vec4 upstream2 = texture(u_tex, upstream2_uv);
    float l_up2 = luma(upstream2.rgb);

    // Luminance-driven smear gate
    float melt_mask = smoothstep(u_threshold * 0.85, min(u_threshold + 0.25, 1.0), max(l_up, l_curr));
    float sort_pull = smoothstep(-0.08, 0.18, l_up - l_curr * 0.88);
    float factor = clamp(u_strength * (0.45 + 0.55 * melt_mask) * (0.4 + 0.6 * sort_pull), 0.0, 0.95);

    vec3 smeared = mix(curr.rgb, upstream.rgb, factor);
    // Optional bright-streak trail reinforcement
    float streak_mask = smoothstep(u_threshold, min(u_threshold + 0.35, 1.0), l_up2);
    smeared = mix(smeared, max(smeared, upstream2.rgb), u_streak * streak_mask * 0.45);

    fragColor = vec4(smeared, 1.0);
}
