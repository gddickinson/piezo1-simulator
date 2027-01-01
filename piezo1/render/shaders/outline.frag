#version 410 core
// Illustrative outlines: dark where the scene steps away behind a pixel.
//
// Window depth is linear across the screen on any flat face, however steeply
// it is tilted, so the second difference of depth is zero there and large
// where one thing ends in front of another. A test on the surface normal
// cannot tell those apart: a flat ribbon face seen edge-on failed it
// everywhere at once and was painted solid black.

uniform sampler2D u_depth;
uniform vec2 u_origin;       // viewport corner, pixels
uniform int u_width;         // line width, pixels
uniform float u_step_low;    // step, in Angstrom, where a line starts to show
uniform float u_step_high;   // and where it is fully dark
uniform float u_darkness;
uniform mat4 u_proj;
uniform float u_fog_near;
uniform float u_fog_far;
uniform float u_fog_strength;

out vec4 f_color;

float window_depth(ivec2 p)
{
    return texelFetch(u_depth, clamp(p, ivec2(0),
                                     textureSize(u_depth, 0) - 1), 0).r;
}

// Distance in front of the eye. u_proj[2][3] is -1 for a perspective camera
// and 0 for an orthographic one.
float eye_depth(float window)
{
    float ndc = 2.0 * window - 1.0;
    return u_proj[2][3] < -0.5 ? u_proj[3][2] / (ndc + u_proj[2][2])
                               : (u_proj[3][2] - ndc) / u_proj[2][2];
}

void main()
{
    ivec2 p = ivec2(gl_FragCoord.xy - u_origin);
    float here = window_depth(p);
    if (here >= 1.0) discard;                       // background

    float rise = 0.0;
    for (int k = 0; k < 4; k++) {
        ivec2 d = u_width * ivec2[4](ivec2(1, 0), ivec2(0, 1),
                                     ivec2(1, 1), ivec2(1, -1))[k];
        rise = max(rise, window_depth(p + d) + window_depth(p - d)
                         - 2.0 * here);
    }
    float eye = eye_depth(here);
    float behind = eye_depth(min(here + max(rise, 0.0), 1.0)) - eye;
    float edge = smoothstep(u_step_low, u_step_high, behind);

    float fog = clamp((eye - u_fog_near) / max(u_fog_far - u_fog_near, 1e-3),
                      0.0, 1.0) * u_fog_strength;
    float alpha = edge * u_darkness * (1.0 - fog);
    if (alpha <= 0.0) discard;
    f_color = vec4(0.0, 0.0, 0.0, alpha);
}
