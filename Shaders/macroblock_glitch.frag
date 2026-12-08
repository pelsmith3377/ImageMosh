#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_intensity;   // Overall effect mix / displacement strength (0..1)
uniform float u_block_size;  // Base block grid density (4..64)
uniform float u_repeat_prob; // Tile repeat / freeze probability (0..1)
uniform float u_color_glitch; // Per-block hue shift & invert amount (0..1)
uniform float u_speed;       // Glitch stepping rate (0..20)

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

vec2 hash22(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.xx + p3.yz) * p3.zy);
}

vec3 rgb2hsv(vec3 c) {
    vec4 K = vec4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
    vec4 p = mix(vec4(c.bg, K.wz), vec4(c.gb, K.xy), step(c.b, c.g));
    vec4 q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r));
    float d = q.x - min(q.w, q.y);
    float e = 1.0e-10;
    return vec3(abs(q.z + (q.w - q.y) / (6.0 * d + e)), d / (q.x + e), q.x);
}

vec3 hsv2rgb(vec3 c) {
    vec4 K = vec4(1.0, 2.0 / 3.0, 1.0 / 3.0, 3.0);
    vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
    return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
}

vec2 mirrorUV(vec2 uv) {
    vec2 m = mod(uv, 2.0);
    return mix(m, 2.0 - m, step(1.0, m));
}

void main() {
    float aspect = u_resolution.x / max(u_resolution.y, 1.0);
    float t_step = floor(u_time * max(u_speed, 0.1));

    // Multi-scale macroblock grids (coarse + medium + fine)
    vec2 grid_coarse = vec2(max(u_block_size * 0.5 * aspect, 2.0), max(u_block_size * 0.5, 2.0));
    vec2 grid_med    = vec2(max(u_block_size * aspect, 4.0), max(u_block_size, 4.0));
    vec2 grid_fine   = vec2(max(u_block_size * 2.2 * aspect, 8.0), max(u_block_size * 2.2, 8.0));

    vec2 cell_c = floor(v_uv * grid_coarse);
    vec2 cell_m = floor(v_uv * grid_med);
    vec2 cell_f = floor(v_uv * grid_fine);

    float r_c = hash12(cell_c + t_step * 0.37);
    float r_m = hash12(cell_m + t_step * 0.73 + 17.1);
    float r_f = hash12(cell_f + t_step * 1.19 + 41.7);

    // Choose active scale per pixel using probability gates
    float thresh = 1.0 - clamp(u_intensity * 0.65, 0.0, 0.92);
    vec2 uv = v_uv;
    vec2 active_cell = cell_m;
    float active_rand = r_m;
    bool glitched = false;

    if (r_c > mix(0.98, 0.72, u_intensity)) {
        vec2 off = (hash22(cell_c + t_step * 1.3) - 0.5) * 0.16 * u_intensity;
        uv += off;
        active_cell = cell_c;
        active_rand = r_c;
        glitched = true;
    } else if (r_m > thresh) {
        vec2 off = (hash22(cell_m + t_step * 2.1) - 0.5) * 0.09 * u_intensity;
        uv += off;
        active_cell = cell_m;
        active_rand = r_m;
        glitched = true;
    } else if (r_f > mix(0.96, 0.60, u_intensity)) {
        vec2 off = (hash22(cell_f + t_step * 3.7) - 0.5) * 0.045 * u_intensity;
        uv += off;
        active_cell = cell_f;
        active_rand = r_f;
        glitched = true;
    }

    // Tile repeats inside macroblocks
    float rep_roll = hash12(active_cell + t_step * 4.9 + 99.0);
    if (glitched && rep_roll < u_repeat_prob * 0.75) {
        vec2 local_uv = fract(v_uv * grid_med);
        float tile_factor = (rep_roll < u_repeat_prob * 0.35) ? 2.0 : 3.0;
        vec2 anchor = (active_cell + fract(local_uv * tile_factor)) / grid_med;
        uv = mix(uv, anchor, 0.85);
    }

    vec4 col = texture(u_tex, mirrorUV(uv));

    // Per-block hue shift or invert
    if (glitched && u_color_glitch > 0.001) {
        float c_roll = hash12(active_cell + t_step * 6.3 + 13.7);
        if (c_roll < u_color_glitch * 0.55) {
            vec3 hsv = rgb2hsv(clamp(col.rgb, 0.0, 1.0));
            hsv.x = fract(hsv.x + hash12(active_cell + 5.1) * 0.65);
            hsv.y = clamp(hsv.y * 1.25, 0.0, 1.0);
            col.rgb = mix(col.rgb, hsv2rgb(hsv), u_color_glitch);
        } else if (c_roll > 1.0 - u_color_glitch * 0.28) {
            col.rgb = mix(col.rgb, 1.0 - clamp(col.rgb, 0.0, 1.0), u_color_glitch * 0.85);
        }
    }

    fragColor = vec4(col.rgb, 1.0);
}
