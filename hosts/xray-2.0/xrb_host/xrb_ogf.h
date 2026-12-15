// OGF (X-Ray 1 static or rigid model, as the addon sends it in object.put) -> X-Ray 2.0 static model folder.
//
// The X-Ray 2.0 model folder is what the Maya exporter wrote (see resources/exported/models/**.model of the
// 2011 build; render_model_cooker.cpp and model_converter.cpp read it):
//   <name>.model/settings                      lod_hierrarchy + material_settings{ <surface> = { material_name } }
//   <name>.model/render/export_properties      bounding_box, bounding_sphere, type = 1, version = 0
//   <name>.model/render/<surface>/vertices     u32 count + vert_static { float3 P, N, T, B; float2 uv } (56 bytes)
//   <name>.model/render/<surface>/indices      u32 count + u16 indices
//   <name>.model/render/<surface>/export_properties   bounding_box, bounding_sphere, source{...}, type = 0, version = 0
// Both engines are left-handed, Y up, clockwise front faces and v going down, so vertices and indices are copied
// as they are; tangent and binormal (dP/du, dP/dv) are computed for parts that come without them.
#pragma once
#include <string>
#include <vector>

struct xrb_ogf_surface
{
	std::string		texture;		// OGF texture name (X-Ray 1 path, without extension)
	std::string		shader;			// OGF shader name
	std::string		material;		// filled by the caller: X-Ray 2.0 material name for settings
};

// parses OGF and returns its surfaces (one per OGF part); false + error on bad data
bool xrb_ogf_surfaces	( void const* data, unsigned size, std::vector<xrb_ogf_surface>& surfaces, std::string& error );

// writes the model folder; surfaces[i].material is used for material_settings
bool xrb_ogf_to_model	( void const* data, unsigned size, std::vector<xrb_ogf_surface> const& surfaces,
						  std::string const& model_dir, std::string& error );

// recursive delete (for the host's own scratch folders)
void xrb_remove_tree	( std::string const& path );
bool xrb_make_dirs		( std::string const& path );
bool xrb_write_file		( std::string const& path, void const* data, size_t size );
