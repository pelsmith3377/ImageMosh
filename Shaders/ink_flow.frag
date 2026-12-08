#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_flow_strength; // Advection strength (0..1.5)
uniform float u_curl_scale;    // Curl noise spatial frequency (1..12)
uniform float u_speed;         // Fluid evolution speed (0..3)

// Ashima 2D Simplex Noise
vec3 mod289(vec3 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
vec2 mod289(vec2 x) { return x - floor(x * (1.0 / 289.0)) * 289.0; }
vec3 permute(vec3 x) { return mod289(((x * 34.0) + 1.0) * x); }

float snoise(vec2 v) {
    const vec4 C = vec4(0.211324865405187,
                        0.366025403784439,
                       -0.577350269189626,
                        0.024390243902439);
    vec2 i  = floor(v + dot(v, C.yy));
    vec2 x0 = v - i + dot(i, C.xx);
    vec2 i1 = (x0.x > x0.y) ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
    vec4 x12 = x0.xyxy + C.xxzz;
    x12.xy -= i1;
    i = mod289(i);
    vec3 p = permute(permute(i.y + vec3(0.0, i1.y, 1.0)) + i.x + vec3(0.0, i1.x, 1.0));
    vec3 m = max(0.5 - vec3(dot(x0, x0), dot(x12.xy, x12.xy), dot(x12.zw, x12.zw)), 0.0);
    m = m * m;
    m = m * m;
    vec3 x = 2.0 * fract(p * C.www) - 1.0;
    vec3 h = abs(x) - 0.5;
    vec3 ox = floor(x + 0.5);
    vec3 a0 = x - ox;
    m *= 1.79284291400159 - 0.85373472095314 * (a0 * a0 + h * h);
    vec3 g;
    g.x = a0.x * x0.x + h.x * x0.y;
    g.yz = a0.yz * x12.xz + h.yz * x12.yw;
    return 130.0 * dot(m, g);
}

// 2-octave FBM potential field for rich ink-in-water eddies
float potential(vec2 p, float t) {
    float n1 = snoise(p + vec2(t * 0.18, -t * 0.13));
    float n2 = snoise(p * 2.15 + vec2(-t * 0.27, t * 0.22) + n1 * 0.65);
    return n1 * 0.65 + n2 * 0.35;
}

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    float t = u_time * u_speed;

    vec2 p = vec2(v_uv.x * aspect, v_uv.y) * u_curl_scale;
    float eps = 0.015;
    float px1 = potential(p + vec2(eps, 0.0), t);
    float px0 = potential(p - vec2(eps, 0.0), t);
    float py1 = potential(p + vec2(0.0, eps), t);
    float py0 = potential(p - vec2(0.0, eps), t);

    // Divergence-free curl velocity (dP/dy, -dP/dx)
    vec2 curl = vec2(py1 - py0, -(px1 - px0)) / (2.0 * eps);
    vec2 vel = vec2(curl.x / aspect, curl.y) * (u_flow_strength * 0.0055);

    // 2-step RK2-style advection for silky fluid ink ribbons
    vec2 mid_uv = mirrorUV(v_uv - vel * 0.5);
    vec2 adv_uv = mirrorUV(v_uv - vel);

    vec3 col_adv = texture(u_tex, adv_uv).rgb;
    vec3 col_mid = texture(u_tex, mid_uv).rgb;
    vec3 out_rgb = mix(col_adv, col_mid, 0.25);

    fragColor = vec4(clamp(out_rgb, 0.0, 4.0), 1.0);
}
