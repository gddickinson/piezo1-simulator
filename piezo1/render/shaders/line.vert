#version 410 core
// Flat-shaded line segments: the lines/wireframe representation, and the
// wireframe finish of a molecular surface. Two vertices per segment, each
// carrying its own colour, so a bond is split-coloured exactly as the
// cylinder impostor splits it.

layout(location = 0) in vec3 in_position;
layout(location = 1) in vec3 in_color;

uniform mat4 u_view;
uniform mat4 u_proj;

out vec3 v_color;
out vec3 v_position_view;

void main()
{
    vec4 pos_view = u_view * vec4(in_position, 1.0);
    v_position_view = pos_view.xyz;
    v_color = in_color;
    gl_Position = u_proj * pos_view;
}
