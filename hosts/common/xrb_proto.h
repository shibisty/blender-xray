// XRB protocol: shared constants and shared-memory frame layout (see doc/protocol.md).
// C++98, no dependencies: must compile with VS2005 (SoC), VS2008 (CoP, LA), VS2013 (CS) and VS2022 (x17).
#pragma once

#define XRB_PROTO_VERSION		0
#define XRB_FRAME_MAGIC			0x46425258u		// 'XRBF'
#define XRB_FRAME_FORMAT_RGBA32F	1u

#pragma pack(push, 4)
struct xrb_frame_header
{
	unsigned int	magic;
	unsigned int	version;
	unsigned int	header_size;
	unsigned int	capacity;		// bytes per buffer
	unsigned int	front;			// 0|1
	unsigned int	seq[2];
	unsigned int	w[2];
	unsigned int	h[2];
	unsigned int	format;
	float			ms[2];
	unsigned int	reserved[2];
};
#pragma pack(pop)

typedef char xrb_static_assert_header_size[(sizeof(xrb_frame_header) == 64) ? 1 : -1];
