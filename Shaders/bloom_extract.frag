#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform float u_threshold;

void main() {
    vec3 col = texture(u_tex, v_uv).rgb;
    float brightness = max(col.r, max(col.g, col.b));
    float soft = clamp((brightness - u_threshold + 0.15) / 0.3, 0.0, 1.0);
    float contrib = max(brightness - u_threshold, 0.0) + soft * soft * 0.12;
    vec3 out_col = col * (contrib / max(brightness, 0.0001));
    fragColor = vec4(clamp(out_col, 0.0, 4.0), 1.0);
}
