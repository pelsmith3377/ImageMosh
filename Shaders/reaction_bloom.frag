#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_growth_rate;   // Reaction-diffusion creep rate (0..1.0)
uniform float u_threshold;     // Brightness seed threshold (0.1..0.95)
uniform float u_organic_scale; // Kernel radius / organic coral scale (0.5..3.5)

float luma(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

void main() {
    vec2 px = (1.0 / max(u_resolution, vec2(1.0))) * max(u_organic_scale, 0.4);
    vec3 c = texture(u_tex, v_uv).rgb;

    // 9-point isotropic Laplacian (Gray-Scott style diffusion kernel)
    vec3 n  = texture(u_tex, clamp(v_uv + vec2( 0.0,   px.y), 0.0, 1.0)).rgb;
    vec3 s  = texture(u_tex, clamp(v_uv + vec2( 0.0,  -px.y), 0.0, 1.0)).rgb;
    vec3 e  = texture(u_tex, clamp(v_uv + vec2( px.x,  0.0 ), 0.0, 1.0)).rgb;
    vec3 w  = texture(u_tex, clamp(v_uv + vec2(-px.x,  0.0 ), 0.0, 1.0)).rgb;
    vec3 ne = texture(u_tex, clamp(v_uv + vec2( px.x,  px.y), 0.0, 1.0)).rgb;
    vec3 nw = texture(u_tex, clamp(v_uv + vec2(-px.x,  px.y), 0.0, 1.0)).rgb;
    vec3 se = texture(u_tex, clamp(v_uv + vec2( px.x, -px.y), 0.0, 1.0)).rgb;
    vec3 sw = texture(u_tex, clamp(v_uv + vec2(-px.x, -px.y), 0.0, 1.0)).rgb;

    vec3 avg = (n + s + e + w) * 0.2 + (ne + nw + se + sw) * 0.05;
    vec3 lap = avg - c;

    // Wide outer inhibitor ring for organic Turing / coral ridges
    vec2 px2 = px * 2.6;
    vec3 outer = 0.25 * (
        texture(u_tex, clamp(v_uv + vec2( px2.x, 0.0), 0.0, 1.0)).rgb +
        texture(u_tex, clamp(v_uv + vec2(-px2.x, 0.0), 0.0, 1.0)).rgb +
        texture(u_tex, clamp(v_uv + vec2(0.0,  px2.y), 0.0, 1.0)).rgb +
        texture(u_tex, clamp(v_uv + vec2(0.0, -px2.y), 0.0, 1.0)).rgb
    );

    float l_avg = luma(avg);
    float l_out = luma(outer);
    float seed_mask = smoothstep(u_threshold * 0.75, min(u_threshold + 0.22, 1.0), l_avg);

    // Difference-of-Gaussians style activator - inhibitor growth
    vec3 ridge = (avg - outer) * 1.45;
    float micro = (hash12(floor(v_uv * u_resolution * 0.5) + floor(u_time * 8.0)) - 0.5) * 0.03;

    vec3 grown = c + (lap * 0.55 + ridge * 0.42 + micro) * (u_growth_rate * 0.42) * (0.25 + 0.75 * seed_mask);
    // Gentle self-regulation so highlights bloom organically without blowing out to solid white
    float over = smoothstep(1.05, 1.6, l_out);
    grown = mix(grown, grown * 0.94, over * u_growth_rate * 0.35);

    fragColor = vec4(clamp(grown, 0.0, 4.0), 1.0);
}
