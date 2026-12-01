struct Matrix {
  vertex: mat4x4<f32>,
}
@group(1) @binding(0) var<storage, read> matrix: array<Matrix>;

struct Global {
  projection: mat4x4<f32>,
  light_ambient: vec3<f32>,
  light_diffuse: vec3<f32>,
  light_specular: vec3<f32>,
  light_position: vec4<f32>,
  camera_position: vec4<f32>,
  blur_radius: f32,
}
@group(0) @binding(0) var<uniform> global: Global;

struct Material {
  base_color: vec3<f32>,
  opacity: f32,
  specular_color: vec3<f32>,
  shininess: f32,
}
@group(2) @binding(0) var<uniform> material: Material;

@group(3) @binding(0) var reflection_texture: texture_2d<f32>;
@group(3) @binding(1) var reflection_sampler: sampler;

struct VertexOutput {
  @builtin(position) position: vec4<f32>,
  @location(0) world: vec3<f32>,
}

@vertex
fn vs_main(
  @builtin(instance_index) instance_index: u32,
  @location(0) coord: vec2<f32>,
  @location(1) texcoord: vec2<f32>,
) -> VertexOutput {
  let world = matrix[instance_index].vertex * vec4<f32>(coord, 0.0, 1.0);
  var out: VertexOutput;
  out.position = global.projection * world;
  out.world = world.xyz;
  return out;
}

@fragment
fn fs_main(in: VertexOutput) -> @location(0) vec4<f32> {
  let n = vec3<f32>(0.0, 1.0, 0.0);
  let l = normalize(global.light_position.xyz - in.world);
  let v = normalize(global.camera_position.xyz - in.world);
  let diffuse = max(dot(n, l), 0.0);
  var color = material.base_color * (
    global.light_ambient + global.light_diffuse * diffuse
  );
  if (diffuse > 0.0) {
    let reflected = reflect(-l, n);
    let specular = pow(max(dot(normalize(reflected), v), 0.0), material.shininess);
    color += material.specular_color * global.light_specular * specular;
  }

  let size = vec2<f32>(textureDimensions(reflection_texture));
  let uv = in.position.xy / size;
  var mirror = vec3<f32>(0.0);
  if (global.blur_radius <= 0.0) {
    mirror = textureSampleLevel(reflection_texture, reflection_sampler, uv, 0.0).rgb;
  } else {
    for (var i = -2; i <= 2; i++) {
      for (var j = -2; j <= 2; j++) {
        let offset = vec2<f32>(f32(i), f32(j)) * global.blur_radius / 2.0 / size;
        mirror += textureSampleLevel(
          reflection_texture, reflection_sampler, uv + offset, 0.0
        ).rgb;
      }
    }
    mirror /= 25.0;
  }
  return vec4<f32>(mix(color, mirror, 1.0 - material.opacity), 1.0);
}
