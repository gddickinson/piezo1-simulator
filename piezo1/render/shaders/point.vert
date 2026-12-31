#version 410 core
// Round dots: the dot-surface finish, and the dotted representations.
// gl_PointSize is set here rather than by glPointSize so a batch can carry
// its own size without touching global GL state.

layout(location = 0) in vec3 in_position;
layout(location = 1) in vec3 in_color;

uniform mat4 u_view;
uniform mat4 u_proj;
uniform float u_point_size;

out vec3 v_color;
out vec3 v_position_view;

void main()
{
    vec4 pos_view = u_view * vec4(in_position, 1.0);
    v_position_view = pos_view.xyz;
    v_color = in_color;
    gl_PointSize = u_point_size;
    gl_Position = u_proj * pos_view;
}
