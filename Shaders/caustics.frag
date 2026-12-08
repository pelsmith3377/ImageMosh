#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_intensity; // Caustic brightness & refraction strength (0..1.5)
uniform float u_scale;     // Water ripple spatial scale (1..12)
uniform float u_speed;     // Shimmer animation speed (0..3.0)

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

// Iterative trigonometric water caustic interference pattern
float causticPattern(vec2 uv, float t) {
    vec2 p = mod(uv * 6.2831853, 6.2831853) - 250.0;
    vec2 i = p;
    float c = 1.0;
    float inten = 0.0055;

    for (int n = 0; n < 4; n++) {
        float tn = t * (1.0 - (3.2 / float(n + 1)));
        i = p + vec2(
            cos(tn - i.x) + sin(tn + i.y),
            sin(tn - i.y) + cos(tn + i.x)
        );
        c += 1.0 / max(length(vec2(
            p.x / (sin(i.x + tn) / inten),
            p.y / (cos(i.y + tn) / inten)
        )), 0.001);
    }
    c /= 4.0;
    c = 1.17 - pow(max(c, 0.0), 1.4);
    return clamp(pow(abs(c), 7.0), 0.0, 1.5);
}

void main() {
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    float t = u_time * u_speed * 0.75;
    vec2 p = vec2(v_uv.x * aspect, v_uv.y) * (u_scale * 0.22);

    float c0 = causticPattern(p, t);
    float eps = 0.015;
    float cx = causticPattern(p + vec2(eps, 0.0), t);
    float cy = causticPattern(p + vec2(0.0, eps), t);

    // Subtle underwater refraction driven by caustic gradient
    vec2 refract_off = vec2(cx - c0, cy - c0) * (u_intensity * 0.012);
    vec2 refr_uv = mirrorUV(v_uv + refract_off);
    vec3 col = texture(u_tex, refr_uv).rgb;

    // Shimmering aqua-prism light ribbons (energy-damped for feedback stability)
    vec3 tint = vec3(0.60, 0.90, 1.02);
    float boost = c0 * (u_intensity * 0.16);
    vec3 out_rgb = col * (1.0 - min(boost * 0.45, 0.25)) + tint * boost;
    out_rgb = out_rgb / (1.0 + max(out_rgb - 0.92, 0.0) * 0.85);

    fragColor = vec4(clamp(out_rgb, 0.0, 1.10), 1.0);
}
