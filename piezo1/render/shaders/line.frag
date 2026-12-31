#version 410 core
// A line has no normal, so there is nothing to light: the colour is the
// datum. Depth cue still applies, or a wireframe of 400,000 segments reads
// as a flat grey wall with no front or back.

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
    float depth = -v_position_view.z;
    float fog = clamp((depth - u_fog_near) / max(u_fog_far - u_fog_near, 1e-3),
                      0.0, 1.0) * u_fog_strength;
    f_color = vec4(mix(v_color, u_fog_color, fog), u_alpha);
}
