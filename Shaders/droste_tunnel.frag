#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_zoom_speed;   // Continuous zoom speed (-2.0..2.0)
uniform float u_spiral_twist; // Log-polar spiral twist (-2.0..2.0)
uniform float u_repeat_scale; // Ring repetition scale (0.5..3.0)

const float PI = 3.14159265359;
const float TAU = 6.28318530718;

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    vec2 p = v_uv - 0.5;
    vec2 pa = vec2(p.x * aspect, p.y);

    // Log-polar coordinates
    float r = max(length(pa), 0.0005);
    float theta = atan(pa.y, pa.x);
    float log_r = log(r);

    // Complex Droste conformal transformation (Escher spiral / tunnel)
    float scale = max(u_repeat_scale, 0.25);
    float period = log(1.0 + scale * 1.45);
    float twist_slope = u_spiral_twist * (period / TAU);

    // Twist couples angle into log-radius so rings spiral seamlessly into the center
    float z_log = log_r + theta * twist_slope - u_time * u_zoom_speed * 0.65;
    float wrapped_log = mod(z_log, period) - period * 0.5;
    float wrapped_r = exp(wrapped_log) * 0.48;

    // Slowly rotate angle with depth for hypnotic tunnel feel
    float out_theta = theta + u_spiral_twist * 0.12 * wrapped_log;
    vec2 mapped = vec2(cos(out_theta), sin(out_theta)) * wrapped_r;
    vec2 sample_uv = mirrorUV(vec2(mapped.x / aspect, mapped.y) + 0.5);

    vec4 tunnel_col = texture(u_tex, sample_uv);
    vec4 orig_col = texture(u_tex, v_uv);

    // Subtle soft blend near the extreme center singularity to avoid pixel aliasing
    float center_fade = smoothstep(0.004, 0.035, r);
    vec3 out_rgb = mix(orig_col.rgb, tunnel_col.rgb, 0.72 * center_fade + 0.15);

    fragColor = vec4(clamp(out_rgb, 0.0, 4.0), 1.0);
}
