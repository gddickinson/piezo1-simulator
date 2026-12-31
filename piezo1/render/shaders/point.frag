#version 410 core
// Discard the corners of the point sprite so a dot is round, not square.

in vec3 v_color;
in vec3 v_position_view;

uniform vec3 u_fog_color;
uniform float u_fog_near;
uniform float u_fog_far;
uniform float u_fog_strength;
uniform float u_alpha;

out vec4 f_color;

void main()
{
    vec2 d = gl_PointCoord - vec2(0.5);
    if (dot(d, d) > 0.25) discard;

    float depth = -v_position_view.z;
    float fog = clamp((depth - u_fog_near) / max(u_fog_far - u_fog_near, 1e-3),
                      0.0, 1.0) * u_fog_strength;
    f_color = vec4(mix(v_color, u_fog_color, fog), u_alpha);
}
