#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_tear;       // Horizontal slice tearing amplitude (0..1)
uniform float u_echo;       // Ghosted multi-tap trail mix (0..1)
uniform float u_slices;     // Slice frequency / density (8..180)
uniform float u_speed;      // Scanline motion speed (0..10)

float hash11(float p) {
    p = fract(p * 0.1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    float t = u_time * u_speed;

    // Horizontal slice tearing (band-quantized + fine jitter)
    float band = floor(v_uv.y * u_slices + sin(t * 0.5) * 2.0);
    float band_rand = hash11(band + floor(t * 4.0) * 19.3);
    float tear_gate = smoothstep(0.62, 0.98, band_rand);
    float tear_dir = (hash11(band * 3.1 + floor(t * 2.0)) - 0.5) * 2.0;
    float tear_x = tear_gate * tear_dir * u_tear * 0.095;

    // Subtle sinusoidal VHS wave
    float wave_x = sin(v_uv.y * u_slices * 0.5 + t * 3.0) * u_tear * 0.004;

    vec2 base_uv = mirrorUV(vec2(v_uv.x + tear_x + wave_x, v_uv.y));
    vec4 base_col = texture(u_tex, base_uv);

    // Ghosted multi-tap horizontal echo trails
    vec3 echo_accum = vec3(0.0);
    float weight_sum = 0.0;
    float tap_step = (0.006 + u_echo * 0.018) * (1.0 + 0.5 * tear_gate);

    for (int i = 1; i <= 5; i++) {
        float fi = float(i);
        float w = exp(-fi * 0.45);
        vec2 tap_uv = mirrorUV(base_uv - vec2(tap_step * fi, 0.0));
        vec3 tap_col = texture(u_tex, tap_uv).rgb;
        // Slight chromatic tinting on ghost taps
        vec3 tint = vec3(
            1.0 + 0.12 * sin(fi * 1.1 + t),
            1.0,
            1.0 + 0.12 * cos(fi * 1.3 - t)
        );
        echo_accum += tap_col * tint * w;
        weight_sum += w;
    }
    echo_accum /= max(weight_sum, 0.001);

    // Subtle scanline modulation
    float scan = 1.0 - 0.06 * u_tear * (0.5 + 0.5 * sin(v_uv.y * u_resolution.y * 1.5));
    vec3 out_col = mix(base_col.rgb, max(base_col.rgb, echo_accum * 1.06), u_echo * 0.72) * scan;

    fragColor = vec4(out_col, 1.0);
}
