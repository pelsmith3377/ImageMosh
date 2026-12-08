#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_scale;       // Cell density (6..90)
uniform float u_jitter;      // 0.0 = clean hexagonal grid, 1.0 = organic Voronoi cells
uniform float u_flow_warp;   // Flow field warp amount (0..1)
uniform float u_edge_glow;   // Cell border accent (0..1)
uniform float u_mix;         // Effect blend (0..1)

vec2 hash22(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.xx + p3.yz) * p3.zy);
}

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

// Smooth animated flow field for warping the cellular coordinates
vec2 flowField(vec2 p, float t) {
    float a = sin(p.x * 2.1 + t * 0.7) + cos(p.y * 2.3 - t * 0.6);
    float b = cos(p.x * 1.9 - t * 0.5) - sin(p.y * 2.5 + t * 0.8);
    return vec2(a, b) * 0.5;
}

void main() {
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    vec2 p = vec2(v_uv.x * aspect, v_uv.y);

    // Apply animated flow warp before cellular lookup
    vec2 warp = flowField(p * 2.2, u_time) * u_flow_warp * 0.075;
    vec2 wp = (p + warp) * u_scale;

    // Skewed lattice basis so jitter=0 forms regular hexagons, jitter=1 forms Voronoi
    vec2 n = floor(wp);
    vec2 f = fract(wp);

    float md1 = 8.0;
    float md2 = 8.0;
    vec2 best_site = wp;

    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j));
            vec2 cell_id = n + g;

            // Hexagonal row offset when jitter is low
            float hex_off = 0.5 * mod(cell_id.y, 2.0);
            vec2 rand_pt = hash22(cell_id);
            vec2 anim_pt = 0.5 + 0.42 * sin(u_time * 0.9 + 6.2831 * rand_pt);
            vec2 hex_pt = vec2(0.5 + hex_off * 0.5, 0.5);

            vec2 site_local = mix(hex_pt, anim_pt, clamp(u_jitter, 0.0, 1.0));
            vec2 r = g + site_local - f;
            float d = dot(r, r);

            if (d < md1) {
                md2 = md1;
                md1 = d;
                best_site = cell_id + site_local;
            } else if (d < md2) {
                md2 = d;
            }
        }
    }

    // Map cell center back to UV space
    vec2 cell_p = best_site / max(u_scale, 1.0) - warp * 0.65;
    vec2 cell_uv = mirrorUV(vec2(cell_p.x / aspect, cell_p.y));

    vec4 orig_col = texture(u_tex, v_uv);
    vec4 cell_col = texture(u_tex, cell_uv);

    // Distance to Voronoi / Hex cell border
    float edge_dist = sqrt(md2) - sqrt(md1);
    float edge_line = 1.0 - smoothstep(0.02, 0.11, edge_dist);

    vec3 out_rgb = mix(orig_col.rgb, cell_col.rgb, clamp(u_mix, 0.0, 1.0));
    out_rgb += cell_col.rgb * edge_line * u_edge_glow * 0.55;

    fragColor = vec4(out_rgb, 1.0);
}
