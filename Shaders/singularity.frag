#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_gravity;      // Gravitational lensing / pull (0..1.5)
uniform float u_swirl;        // Accretion-disk orbital swirl (-2.5..2.5)
uniform float u_wander_speed; // Orbit speed of the wandering singularity (0..3.0)

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    float t = u_time * u_wander_speed;

    // Lissajous wandering black hole center
    vec2 center = vec2(
        0.5 + 0.24 * sin(t * 0.73 + 0.4) * cos(t * 0.29),
        0.5 + 0.22 * cos(t * 0.57 + 1.1)
    );

    vec2 d = v_uv - center;
    vec2 da = vec2(d.x * aspect, d.y);
    float r = length(da);

    float horizon_r = 0.035 + 0.045 * clamp(u_gravity, 0.0, 1.5);
    float safe_r = max(r, 0.0005);

    // Gravitational pull bends light outward in sampling space (pulls pixels inward visually)
    float pull = (u_gravity * 0.018) / (safe_r + 0.09);
    float falloff = exp(-safe_r * 2.2);
    vec2 pulled = da * (1.0 + pull * falloff);

    // Accretion-ring rotational swirl strongest near the photon sphere
    float angle = (u_swirl * 0.085) * exp(-safe_r * 3.8) / (safe_r + 0.14);
    float cs = cos(angle);
    float sn = sin(angle);
    vec2 swirled = vec2(
        pulled.x * cs - pulled.y * sn,
        pulled.x * sn + pulled.y * cs
    );

    vec2 sample_uv = mirrorUV(center + vec2(swirled.x / aspect, swirled.y));
    vec3 col = texture(u_tex, sample_uv).rgb;

    // Glowing photon ring right outside the event horizon
    float ring_dist = abs(r - horizon_r * 1.18);
    float photon_ring = exp(-ring_dist * 42.0) * clamp(u_gravity, 0.0, 1.5) * 0.55;
    vec3 ring_tint = 0.55 + 0.45 * cos(vec3(0.0, 2.1, 4.2) + atan(da.y, da.x) * 2.0 + t * 2.0);
    col += ring_tint * photon_ring;

    // Dark event horizon core
    float horizon_mask = smoothstep(horizon_r * 0.72, horizon_r * 1.15, r);
    col *= mix(0.06, 1.0, horizon_mask);

    fragColor = vec4(clamp(col, 0.0, 4.0), 1.0);
}
