struct Matrix {
  vertex: mat4x4<f32>,
  normal: mat4x4<f32>,
}
@group(1) @binding(0) var<storage, read> matrix: array<Matrix>;

struct Global {
  projection: mat4x4<f32>,
  light_ambient: vec3<f32>,
  light_diffuse: vec3<f32>,
  light_specular: vec3<f32>,
  light_position: vec4<f32>,
  camera_position: vec4<f32>,
  clip_plane: vec4<f32>,
}
@group(0) @binding(0) var<uniform> global: Global;

struct Material {
  base_color: vec3<f32>,
  opacity: f32,
  specular_color: vec3<f32>,
  shininess: f32,
}
@group(2) @binding(0) var<uniform> material: Material;

struct VertexOutput {
  @builtin(position) position: vec4<f32>,
  @location(0) normal: vec3<f32>,
  @location(1) light: vec3<f32>,
  @location(2) view: vec3<f32>,
  @location(3) clip_distance: f32,
}

@vertex
fn vs_main(
  @builtin(instance_index) instance_index: u32,
  @location(0) coord: vec3<f32>,
  @location(1) normal: vec3<f32>,
) -> VertexOutput {
  let m = matrix[instance_index];
  let world = m.vertex * vec4<f32>(coord, 1.0);
  var out: VertexOutput;
  out.position = global.projection * world;
  out.normal = (m.normal * vec4<f32>(normal, 0.0)).xyz;
  out.light = global.light_position.xyz - world.xyz;
  out.view = global.camera_position.xyz - world.xyz;
  out.clip_distance = dot(global.clip_plane, world);
  return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
  if (in.clip_distance < 0.0) {
    discard;
  }
  let n = normalize(in.normal);
  let l = normalize(in.light);
  let v = normalize(in.view);
  var color = material.base_color * global.light_ambient;
  let diffuse = max(dot(n, l), 0.0);
  color += material.base_color * global.light_diffuse * diffuse;
  if (diffuse > 0.0) {
    let reflected = reflect(-l, n);
    let specular = pow(max(dot(normalize(reflected), v), 0.0), material.shininess);
    color += material.specular_color * global.light_specular * specular;
  }
  return vec4<f32>(color, 1.0);
}
