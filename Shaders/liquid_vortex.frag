#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_swirl;       // Polar swirl strength (-2.0..2.0)
uniform float u_flow_amp;    // Simplex noise flow displacement (0..1)
uniform float u_noise_scale; // Simplex noise spatial scale (1..12)
uniform float u_speed;       // Animation speed (0..4)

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

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    float t = u_time * u_speed;

    // 1. Polar vortex swirl around a gently orbiting center
    vec2 center = vec2(0.5 + 0.06 * sin(t * 0.4), 0.5 + 0.06 * cos(t * 0.33));
    vec2 p = v_uv - center;
    vec2 pa = vec2(p.x * aspect, p.y);
    float r = length(pa);
    float angle = u_swirl * 0.045 * exp(-r * 2.2);
    float cs = cos(angle);
    float sn = sin(angle);
    vec2 pr = vec2(pa.x * cs - pa.y * sn, pa.x * sn + pa.y * cs);
    vec2 uv = center + vec2(pr.x / aspect, pr.y);

    // 2. Curl-like animated simplex noise flow
    vec2 np = vec2(v_uv.x * aspect, v_uv.y) * u_noise_scale;
    float eps = 0.02;
    float n1 = snoise(np + vec2(t * 0.25, t * 0.17));
    float nx = snoise(np + vec2(eps, 0.0) + vec2(t * 0.25, t * 0.17));
    float ny = snoise(np + vec2(0.0, eps) + vec2(t * 0.25, t * 0.17));

    vec2 curl = vec2(ny - n1, -(nx - n1)) / eps;
    vec2 flow = vec2(curl.x / aspect, curl.y) * (u_flow_amp * 0.008);

    vec2 final_uv = mirrorUV(uv + flow);
    fragColor = texture(u_tex, final_uv);
}
