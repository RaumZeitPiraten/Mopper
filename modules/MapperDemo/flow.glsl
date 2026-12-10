// GLSL 1.20. MAPPER stellt uTime, uResolution und vUV bereit.
uniform float uSpeed;
uniform float uDensity;
void main() {
    vec2 p=vUV;
    float t=uTime*uSpeed;
    float scale=0.65 + uDensity*1.35;
    float b=0.0;
    for(int i=0; i<12; ++i){
        float k=float(i);
        float y=0.07+(k/13.0)*0.86;
        float wave=0.055*sin((p.x*9.0 + k*0.30)*scale+t*1.2)
                 + 0.023*sin(p.x*26.0-t*0.65+k*1.3);
        float d=abs(p.y-y-wave);
        b=max(b, 1.0-smoothstep(0.0010,0.0040,d));
    }
    vec3 cyan=vec3(0.11,0.82,0.88);
    vec3 white=vec3(0.90,0.97,1.00);
    vec3 c=mix(cyan,white,smoothstep(0.15,1.0,p.x));
    gl_FragColor=vec4(c,b*0.83); // transparent hinter den bewegten Linien
}
