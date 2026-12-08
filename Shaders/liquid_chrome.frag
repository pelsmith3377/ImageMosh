#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_metallic_mix; // Chrome reskin mix (0..1)
uniform float u_relief;       // Heightmap normal strength (0.2..5.0)
uniform float u_shininess;    // Specular sharpness / gloss (0.2..2.5)

float luma(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722));
}

// Balanced studio chrome environment reflection (no runaway HDR gain)
vec3 chromeEnv(vec3 refl, float t) {
    float horizon = refl.y * 0.5 + 0.5;
    float bands = sin(refl.x * 5.0 + t * 0.5) * cos(refl.y * 4.5 - t * 0.35);
    vec3 sky = mix(vec3(0.06, 0.08, 0.12), vec3(0.72, 0.78, 0.86), smoothstep(0.18, 0.85, horizon));
    vec3 studio_strip = vec3(0.32, 0.34, 0.38) * smoothstep(0.72, 0.97, abs(sin(refl.y * 5.5 + refl.x * 2.0)));
    vec3 irid = (0.5 + 0.5 * cos(vec3(0.0, 2.0, 4.0) + bands * 2.2 + t * 0.45)) * 0.10;
    return sky + studio_strip + irid;
}

void main() {
    vec2 px = 1.0 / max(u_resolution, vec2(1.0));
    vec3 col = clamp(texture(u_tex, v_uv).rgb, 0.0, 1.2);

    // 3x3 Sobel luminance gradient -> smooth 3D surface normal
    float tl = luma(texture(u_tex, clamp(v_uv + vec2(-px.x,  px.y), 0.0, 1.0)).rgb);
    float tc = luma(texture(u_tex, clamp(v_uv + vec2( 0.0,   px.y), 0.0, 1.0)).rgb);
    float tr = luma(texture(u_tex, clamp(v_uv + vec2( px.x,  px.y), 0.0, 1.0)).rgb);
    float ml = luma(texture(u_tex, clamp(v_uv + vec2(-px.x,  0.0 ), 0.0, 1.0)).rgb);
    float mr = luma(texture(u_tex, clamp(v_uv + vec2( px.x,  0.0 ), 0.0, 1.0)).rgb);
    float bl = luma(texture(u_tex, clamp(v_uv + vec2(-px.x, -px.y), 0.0, 1.0)).rgb);
    float bc = luma(texture(u_tex, clamp(v_uv + vec2( 0.0,  -px.y), 0.0, 1.0)).rgb);
    float br = luma(texture(u_tex, clamp(v_uv + vec2( px.x, -px.y), 0.0, 1.0)).rgb);

    float gx = (tr + 2.0 * mr + br) - (tl + 2.0 * ml + bl);
    float gy = (tl + 2.0 * tc + tr) - (bl + 2.0 * bc + br);

    vec3 N = normalize(vec3(-gx * u_relief * 1.8, -gy * u_relief * 1.8, 1.0));
    vec3 V = vec3(0.0, 0.0, 1.0);
    vec3 R = reflect(-V, N);

    // Two orbiting studio key lights
    vec3 L1 = normalize(vec3(cos(u_time * 0.55) * 0.8, sin(u_time * 0.42) * 0.8, 0.9));
    vec3 L2 = normalize(vec3(-sin(u_time * 0.37) * 0.7, cos(u_time * 0.61) * 0.7, 0.75));
    vec3 H1 = normalize(L1 + V);
    vec3 H2 = normalize(L2 + V);

    float spec_exp = mix(12.0, 96.0, clamp(u_shininess / 2.5, 0.0, 1.0));
    float spec1 = pow(max(dot(N, H1), 0.0), spec_exp);
    float spec2 = pow(max(dot(N, H2), 0.0), spec_exp * 0.75);
    float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.2);

    vec3 env_col = chromeEnv(R, u_time);
    float base_l = clamp(luma(col), 0.0, 1.0);
    vec3 chrome = env_col * (0.30 + 0.58 * base_l)
                + vec3(0.85, 0.90, 0.96) * spec1 * (0.28 + 0.22 * u_shininess)
                + vec3(0.65, 0.78, 0.92) * spec2 * 0.18
                + vec3(0.75, 0.82, 0.92) * fresnel * 0.22;

    // Soft tone-mapping shoulder so mercury stays lustrous instead of blowing out to white
    chrome = chrome / (1.0 + max(chrome - 0.82, 0.0) * 1.15);

    vec3 out_rgb = mix(col, chrome, clamp(u_metallic_mix * 0.22, 0.0, 0.48));
    fragColor = vec4(clamp(out_rgb, 0.0, 1.10), 1.0);
}
