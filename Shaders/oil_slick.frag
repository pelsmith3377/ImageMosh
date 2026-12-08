#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_intensity;   // Iridescent blend intensity (0..1)
uniform float u_thickness;   // Thin-film optical thickness / frequency (0.5..6.0)
uniform float u_color_speed; // Phase shift speed (0..3.0)

float luma(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

// Physically inspired cosine thin-film interference spectrum
vec3 thinFilmPalette(float phase) {
    return 0.5 + 0.5 * cos(6.28318 * (phase + vec3(0.00, 0.33, 0.67)));
}

void main() {
    vec2 px = 1.0 / max(u_resolution, vec2(1.0));
    vec3 col = clamp(texture(u_tex, v_uv).rgb, 0.0, 1.5);

    float l_c = clamp(luma(col), 0.0, 1.0);
    float l_r = luma(texture(u_tex, clamp(v_uv + vec2(px.x * 2.0, 0.0), 0.0, 1.0)).rgb);
    float l_l = luma(texture(u_tex, clamp(v_uv - vec2(px.x * 2.0, 0.0), 0.0, 1.0)).rgb);
    float l_u = luma(texture(u_tex, clamp(v_uv + vec2(0.0, px.y * 2.0), 0.0, 1.0)).rgb);
    float l_d = luma(texture(u_tex, clamp(v_uv - vec2(0.0, px.y * 2.0), 0.0, 1.0)).rgb);

    // Local gradient acts as viewing-angle tilt on the oil film
    vec2 grad = vec2(l_r - l_l, l_u - l_d);
    float slope = clamp(length(grad) * 1.8, 0.0, 1.0);
    float angle_term = 0.5 + 0.5 * sin(atan(grad.y, grad.x + 1e-4) + v_uv.x * 3.0 - v_uv.y * 2.0);

    float phase = (l_c * 1.1 + slope * 0.75 + angle_term * 0.25) * u_thickness + u_time * u_color_speed * 0.22;
    vec3 irid = thinFilmPalette(phase);

    // Energy-conserving thin-film tint (preserves image luminance so feedback never blows out)
    vec3 tinted = irid * (0.18 + 0.78 * l_c);
    vec3 sheen = mix(col * (0.55 + 0.55 * irid), tinted, 0.55);
    vec3 out_rgb = mix(col, sheen, clamp(u_intensity * 0.22, 0.0, 0.45));

    // Gentle highlight rolloff for feedback stability
    out_rgb = out_rgb / (1.0 + max(out_rgb - 0.92, 0.0) * 0.65);
    fragColor = vec4(clamp(out_rgb, 0.0, 1.15), 1.0);
}
