#version 330 core

in vec2 v_uv;
out vec4 fragColor;

uniform sampler2D u_tex;
uniform vec4 u_rect; // (x, y, w, h) normalized image rect inside viewport

void main() {
    vec2 img_uv = (v_uv - u_rect.xy) / max(u_rect.zw, vec2(0.0001));
    if (img_uv.x < 0.0 || img_uv.x > 1.0 || img_uv.y < 0.0 || img_uv.y > 1.0) {
        // Subtle dark slate backdrop outside image bounds
        fragColor = vec4(0.055, 0.06, 0.075, 1.0);
        return;
    }
    fragColor = vec4(texture(u_tex, img_uv).rgb, 1.0);
}
