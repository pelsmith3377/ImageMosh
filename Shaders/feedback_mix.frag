#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_prev;
uniform sampler2D u_source;
uniform float u_feedback_mix; // 0.0 = anchored to original, 1.0 = full feedback persistence

void main() {
    vec4 prev_col = texture(u_prev, v_uv);
    vec4 src_col = texture(u_source, v_uv);
    vec4 blended = mix(src_col, prev_col, clamp(u_feedback_mix, 0.0, 1.0));
    fragColor = vec4(clamp(blended.rgb, 0.0, 4.0), 1.0);
}
