#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_segments;  // Radial mirror segments (3..16)
uniform float u_rot_speed; // Smooth drifting rotation speed (-2.0..2.0)
uniform float u_zoom;      // Radial zoom factor (0.4..2.2)

const float TAU = 6.28318530718;

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    vec2 p = v_uv - 0.5;
    vec2 pa = vec2(p.x * aspect, p.y);

    float r = length(pa);
    float a = atan(pa.y, pa.x);

    // Drifting global rotation
    float rot = u_time * u_rot_speed * 0.35;
    a += rot;

    // Fold angle into radial kaleidoscope wedge with mirror symmetry
    float segs = max(floor(u_segments + 0.5), 3.0);
    float wedge = TAU / segs;
    a = mod(a, wedge);
    a = abs(a - wedge * 0.5);

    // Gentle secondary counter-drift inside the wedge
    a -= rot * 0.35;

    float zoomed_r = r / max(u_zoom, 0.2);
    vec2 folded = vec2(cos(a), sin(a)) * zoomed_r;
    vec2 sample_uv = mirrorUV(vec2(folded.x / aspect, folded.y) + 0.5);

    vec3 k_col = texture(u_tex, sample_uv).rgb;
    vec3 orig_col = texture(u_tex, v_uv).rgb;

    // Blend slightly with current frame for smooth feedback evolution
    vec3 out_rgb = mix(orig_col, k_col, 0.82);
    fragColor = vec4(clamp(out_rgb, 0.0, 4.0), 1.0);
}
