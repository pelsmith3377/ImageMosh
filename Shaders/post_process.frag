#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;       // Current moshed feedback frame
uniform sampler2D u_source;    // Original anchor image
uniform sampler2D u_bloom;     // Blurred bloom buffer
uniform float u_time;
uniform float u_bloom_amount;  // 0..2
uniform float u_chromatic;     // RGB Chromatic Aberration (0..1)
uniform float u_hue_shift;     // Static hue offset (0..1)
uniform float u_hue_cycle;     // Animated hue cycle speed (0..2)
uniform float u_saturation;    // Saturation multiplier (0..2.5)
uniform int u_blend_mode;      // 0=Normal, 1=Screen, 2=Difference, 3=Add
uniform float u_blend_opacity; // Blend strength for non-Normal modes (0..1)

vec3 rgb2hsv(vec3 c) {
    vec4 K = vec4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
    vec4 p = mix(vec4(c.bg, K.wz), vec4(c.gb, K.xy), step(c.b, c.g));
    vec4 q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r));
    float d = q.x - min(q.w, q.y);
    float e = 1.0e-10;
    return vec3(abs(q.z + (q.w - q.y) / (6.0 * d + e)), d / (q.x + e), q.x);
}

vec3 hsv2rgb(vec3 c) {
    vec4 K = vec4(1.0, 2.0 / 3.0, 1.0 / 3.0, 3.0);
    vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
    return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
}

void main() {
    // 1. Radial + horizontal RGB Chromatic Aberration
    vec2 centered = v_uv - 0.5;
    float radial = length(centered);
    vec2 ca_dir = normalize(centered + vec2(0.0001)) * (0.4 + radial * 1.4);
    vec2 ca_off = ca_dir * u_chromatic * 0.018;

    float r = texture(u_tex, clamp(v_uv + ca_off, 0.0, 1.0)).r;
    float g = texture(u_tex, v_uv).g;
    float b = texture(u_tex, clamp(v_uv - ca_off, 0.0, 1.0)).b;
    vec3 col = vec3(r, g, b);

    // 2. Bloom / Glow composite
    if (u_bloom_amount > 0.001) {
        vec3 bloom_col = texture(u_bloom, v_uv).rgb;
        col += bloom_col * u_bloom_amount;
    }

    // 3. Hue Cycle / Shift & Saturation Boost
    vec3 hsv = rgb2hsv(clamp(col, 0.0, 1.0));
    hsv.x = fract(hsv.x + u_hue_shift + u_time * u_hue_cycle * 0.15);
    hsv.y = clamp(hsv.y * u_saturation, 0.0, 1.0);
    // Preserve HDR highlights slightly when bloom is pushed
    vec3 hdr_excess = max(col - 1.0, 0.0);
    col = hsv2rgb(hsv) + hdr_excess * 0.45;

    // 4. Blend Mode against original source image
    vec3 src = texture(u_source, v_uv).rgb;
    vec3 blended = col;
    if (u_blend_mode == 1) {
        // Screen
        vec3 screen_c = 1.0 - (1.0 - clamp(src, 0.0, 1.0)) * (1.0 - clamp(col, 0.0, 1.0));
        blended = mix(col, screen_c, u_blend_opacity);
    } else if (u_blend_mode == 2) {
        // Difference
        vec3 diff_c = abs(col - src);
        blended = mix(col, diff_c, u_blend_opacity);
    } else if (u_blend_mode == 3) {
        // Add
        vec3 add_c = src + col;
        blended = mix(col, add_c, u_blend_opacity);
    }

    // Gentle filmic shoulder so extreme Add/Bloom stays rich rather than harsh clipping
    blended = blended / (1.0 + max(blended - 1.0, 0.0) * 0.35);
    fragColor = vec4(clamp(blended, 0.0, 1.0), 1.0);
}
