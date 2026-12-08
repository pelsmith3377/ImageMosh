#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_sensitivity; // Sobel edge sensitivity (0.5..5.0)
uniform float u_glow;        // Neon tube glow intensity (0..2.0)
uniform float u_hue_speed;   // Hue cycling speed (0..3.0)

float luma(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

vec3 neonPalette(float t) {
    return 0.50 + 0.48 * cos(6.28318 * (t + vec3(0.0, 0.33, 0.67)));
}

void main() {
    vec2 px = 1.0 / max(u_resolution, vec2(1.0));
    vec3 col = clamp(texture(u_tex, v_uv).rgb, 0.0, 1.2);

    // 3x3 Sobel operator on luminance
    float tl = luma(texture(u_tex, clamp(v_uv + vec2(-px.x,  px.y), 0.0, 1.0)).rgb);
    float tc = luma(texture(u_tex, clamp(v_uv + vec2( 0.0,   px.y), 0.0, 1.0)).rgb);
    float tr = luma(texture(u_tex, clamp(v_uv + vec2( px.x,  px.y), 0.0, 1.0)).rgb);
    float ml = luma(texture(u_tex, clamp(v_uv + vec2(-px.x,  0.0 ), 0.0, 1.0)).rgb);
    float mr = luma(texture(u_tex, clamp(v_uv + vec2( px.x,  0.0 ), 0.0, 1.0)).rgb);
    float bl = luma(texture(u_tex, clamp(v_uv + vec2(-px.x, -px.y), 0.0, 1.0)).rgb);
    float bc = luma(texture(u_tex, clamp(v_uv + vec2( 0.0,  -px.y), 0.0, 1.0)).rgb);
    float br = luma(texture(u_tex, clamp(v_uv + vec2( px.x, -px.y), 0.0, 1.0)).rgb);

    float gx = (tr + 2.0 * mr + br) - (tl + 2.0 * ml + bl);
    float gy = (tl + 2.0 * tc + tr) - (bl + 2.0 * bc + br);
    float edge = sqrt(gx * gx + gy * gy) * (u_sensitivity * 0.75);

    float tube = smoothstep(0.20, 0.85, edge);
    float angle_hue = atan(gy, gx + 1e-4) / 6.28318;
    vec3 neon_col = neonPalette(angle_hue + u_time * u_hue_speed * 0.22 + (v_uv.x + v_uv.y) * 0.25);

    // Gently damp non-edge background and blend neon tubing without runaway feedback accumulation
    vec3 base = col * mix(1.0, 0.84, clamp(u_glow * 0.25, 0.0, 0.35));
    float mix_amt = clamp(tube * u_glow * 0.26, 0.0, 0.65);
    vec3 out_rgb = mix(base, max(base, neon_col * 1.05), mix_amt);
    out_rgb = out_rgb / (1.0 + max(out_rgb - 0.90, 0.0) * 1.1);

    fragColor = vec4(clamp(out_rgb, 0.0, 1.08), 1.0);
}
