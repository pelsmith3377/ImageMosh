#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec2 u_direction; // (1/w, 0) or (0, 1/h)

void main() {
    const float weights[5] = float[](0.227027, 0.1945946, 0.1216216, 0.054054, 0.016216);
    vec3 result = texture(u_tex, v_uv).rgb * weights[0];

    for (int i = 1; i < 5; i++) {
        vec2 off = u_direction * float(i) * 1.5;
        result += texture(u_tex, clamp(v_uv + off, 0.001, 0.999)).rgb * weights[i];
        result += texture(u_tex, clamp(v_uv - off, 0.001, 0.999)).rgb * weights[i];
    }

    fragColor = vec4(result, 1.0);
}
